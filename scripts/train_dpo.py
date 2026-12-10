"""Preferred answers, taught on top of SFT.

SFT closed the gap between "cannot call CadQuery" and "builds the wrong solid". DPO is the stage for
that second gap: for one prompt, one program the kernel accepted and one it rejected, with the
complaint already measured by the same judges that produced the corpus.

Run it where the GPU is, on top of a merged SFT checkpoint rather than the base model -- the
preference is between two answers from the same distribution, and the base model's answers are not
in it:

    .venv/bin/python scripts/train_dpo.py \
        --base models/sft-v2-bf16 --out adapters/dpo-r16 --merged models/sft-dpo-bf16

The reference model is the same weights with the adapter switched off (`ref_model=None` on a PEFT
model), so DPO costs no extra VRAM for a second copy.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from partcraft.dpo import build_pairs, leakage, write_rows

HELD_OUT = (
    "data/cases/eval.jsonl",
    "data/cases/eval_open_ended.jsonl",
    "data/cases/eval_sampled.jsonl",
    "data/cases/dev.jsonl",
    "data/cases/dev_open_ended.jsonl",
    "data/cases/dev_hard.jsonl",
    "data/cases/dev_complex.jsonl",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=Path, default=Path("data/sft/corpus-pairs-rejudged.jsonl"))
    parser.add_argument(
        "--prompts",
        type=Path,
        nargs="+",
        default=[Path("data/sft/corpus-vault.jsonl"), Path("data/sft/pair-prompts.jsonl")],
        help="prompt sources, first wins; the prompt is read from data, never rebuilt",
    )
    parser.add_argument(
        "--base", default="Qwen/Qwen3.5-4B", help="merged SFT weights, not the base model"
    )
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--merged", type=Path, default=None)
    parser.add_argument("--rank", type=int, default=16)
    parser.add_argument("--alpha", type=int, default=32)
    parser.add_argument("--beta", type=float, default=0.1)
    parser.add_argument("--rpo-alpha", type=float, default=0.5)
    parser.add_argument("--learning-rate", type=float, default=5e-6)
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--max-length", type=int, default=4096)
    parser.add_argument("--max-prompt-length", type=int, default=1536)
    parser.add_argument("--load-4bit", action="store_true")
    parser.add_argument("--save-steps", type=int, default=0, help="0 saves once per epoch")
    parser.add_argument("--seed", type=int, default=20261206)
    parser.add_argument("--dry-run", action="store_true", help="build the pairs and report, no GPU")
    arguments = parser.parse_args(argv)

    pairs, dropped = build_pairs(arguments.pairs, arguments.prompts)
    leaked = leakage(pairs, [Path(path) for path in HELD_OUT])
    if leaked:
        parser.error(f"{len(leaked)} pairs come from the frozen banks, e.g. {leaked[:3]}")
    if not pairs:
        parser.error(f"no pairs could be built; dropped: {dropped}")
    kinds: dict[str, int] = {}
    for pair in pairs:
        for kind in pair.kinds:
            kinds[kind] = kinds.get(kind, 0) + 1
    print(f"pairs: {len(pairs)}  dropped: {dropped or 'none'}")
    print(f"kinds: {kinds}")
    print(f"second-turn pairs: {sum(1 for pair in pairs if pair.turn == 2)}")
    if arguments.dry_run:
        return 0

    import torch
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from trl import DPOConfig, DPOTrainer

    tokenizer = AutoTokenizer.from_pretrained(arguments.base, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    # transformers renamed torch_dtype to dtype in 5.x and still warns on the old name.
    import inspect

    from transformers import PreTrainedModel

    dtype_key = (
        "dtype"
        if "dtype" in inspect.signature(PreTrainedModel.from_pretrained).parameters
        else "torch_dtype"
    )
    load = {dtype_key: torch.bfloat16, "trust_remote_code": True}
    if arguments.load_4bit:
        from transformers import BitsAndBytesConfig

        load["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )
        load["device_map"] = "cuda:0"
    model = AutoModelForCausalLM.from_pretrained(arguments.base, **load)
    if arguments.load_4bit:
        # peft renamed and reshaped this between releases: use_reentrant became
        # gradient_checkpointing_kwargs, and 4-bit models now enable checkpointing themselves.
        kbit = inspect.signature(prepare_model_for_kbit_training).parameters
        if "use_reentrant" in kbit:
            model = prepare_model_for_kbit_training(model, use_reentrant=True)
        elif "gradient_checkpointing_kwargs" in kbit:
            model = prepare_model_for_kbit_training(
                model,
                use_gradient_checkpointing=True,
                gradient_checkpointing_kwargs={"use_reentrant": True},
            )
        else:
            model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    model = get_peft_model(
        model,
        LoraConfig(
            r=arguments.rank,
            lora_alpha=arguments.alpha,
            lora_dropout=0.05,
            target_modules="all-linear",
            task_type="CAUSAL_LM",
        ),
    )
    # After get_peft_model: peft re-wraps the model and discards a flag set before it.
    enable = model.gradient_checkpointing_enable
    if "gradient_checkpointing_kwargs" in inspect.signature(enable).parameters:
        enable(gradient_checkpointing_kwargs={"use_reentrant": True})
    else:
        enable()
    model.config.use_cache = False

    rows = [pair.to_row() for pair in pairs]
    data_path = write_rows(pairs, arguments.out.parent / "dpo-pairs.jsonl")
    from datasets import load_dataset

    dataset = load_dataset("json", data_files=str(data_path), split="train")

    # TRL renames and removes DPO knobs between minor versions (1.x dropped max_prompt_length and
    # rpo_alpha). Pass only what this installation defines, and say so rather than pretending the
    # objective is what the flags claim.
    wanted = {
        "output_dir": str(Path(arguments.out).with_name("dpo-run")),
        "beta": arguments.beta,
        "learning_rate": arguments.learning_rate,
        "num_train_epochs": arguments.epochs,
        "per_device_train_batch_size": arguments.batch_size,
        "gradient_accumulation_steps": arguments.grad_accum,
        "max_length": arguments.max_length,
        "max_prompt_length": arguments.max_prompt_length,
        "rpo_alpha": arguments.rpo_alpha,
        "bf16": not arguments.load_4bit,
        "gradient_checkpointing": True,
        "logging_steps": 1,
        "save_strategy": "epoch" if not arguments.save_steps else "steps",
        "save_steps": arguments.save_steps or 500,
        "save_total_limit": 3,
        "report_to": [],
        "seed": arguments.seed,
        "remove_unused_columns": False,
    }
    supported = set(DPOConfig.__dataclass_fields__)
    config_kwargs = {key: value for key, value in wanted.items() if key in supported}
    for key in ("max_prompt_length", "rpo_alpha"):
        if key not in supported:
            print(f"note: trl {__import__('trl').__version__} has no {key}; the run is plain DPO")
    config = DPOConfig(**config_kwargs)

    trainer = DPOTrainer(
        model=model,
        ref_model=None,
        args=config,
        train_dataset=dataset,
        processing_class=tokenizer,
    )
    trainer.train()
    trainer.save_model(str(arguments.out))
    tokenizer.save_pretrained(str(arguments.out))

    if arguments.merged:
        merged = trainer.model.merge_and_unload()
        merged.save_pretrained(str(arguments.merged), safe_serialization=True)
        tokenizer.save_pretrained(str(arguments.merged))
        print(f"merged weights written to {arguments.merged}")
    print(json.dumps({"pairs": len(rows), "kinds": kinds}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
