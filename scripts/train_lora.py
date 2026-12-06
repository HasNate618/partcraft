"""Train a LoRA adapter on the masked SFT rows, in bf16, and merge it into the base weights.

This script is deliberately thin. The mask -- which turns may carry loss -- is decided in
``partcraft.training`` and tested without a GPU, because a wrong mask trains silently and the loss
curve improves while the model gets worse. Everything here is the part that needs a device.

Run it where the GPU is. The pinned CAD environment does not carry torch, and putting 3 GB of it
behind `import partcraft` would make every test pay for a training dependency it never uses:

    uv venv .venv-train --python 3.12
    uv pip install --python .venv-train/bin/python -e '.[train]'
    .venv-train/bin/python scripts/train_lora.py \
        --rows data/sft/corpus.jsonl --out adapters/base-r32

Adapters merge into the bf16 base, never into a quantised one: merging into NF4 folds rounding error
from the dequantisation into every adapted weight.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from partcraft.training import build_examples, load_rows, packing_summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=Path, required=True, help="SFT JSONL from build_sft.py")
    parser.add_argument("--base", default="Qwen/Qwen3.5-4B", help="base model id or local path")
    parser.add_argument("--out", type=Path, required=True, help="adapter output directory")
    parser.add_argument("--merged", type=Path, default=None, help="also write merged bf16 weights")
    parser.add_argument("--rank", type=int, default=32)
    parser.add_argument("--alpha", type=int, default=64)
    parser.add_argument("--dropout", type=float, default=0.05)
    parser.add_argument("--epochs", type=float, default=3.0)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--max-length", type=int, default=4096)
    parser.add_argument("--warmup-ratio", type=float, default=0.03)
    parser.add_argument("--seed", type=int, default=20261205)
    parser.add_argument("--log-every", type=int, default=10)
    parser.add_argument(
        "--dry-run", action="store_true", help="tokenise, mask and count, without a device"
    )
    arguments = parser.parse_args(argv)

    rows = load_rows(arguments.rows)
    if arguments.dry_run:
        return dry_run(arguments, rows)

    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import (
        AutoModelForCausalLM,
        AutoTokenizer,
        DataCollatorForSeq2Seq,
        Trainer,
        TrainingArguments,
        set_seed,
    )

    set_seed(arguments.seed)
    tokenizer = AutoTokenizer.from_pretrained(arguments.base, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    examples, dropped = build_examples(
        tokenizer, rows, max_length=arguments.max_length
    )
    summary = packing_summary(examples, batch_size=arguments.batch_size)
    print("examples:", summary, "dropped:", dropped)

    class MaskedRows(torch.utils.data.Dataset):
        """Hands the trainer only the ids and the labels the mask produced."""

        def __len__(self) -> int:
            return len(examples)

        def __getitem__(self, index: int) -> dict:
            example = examples[index]
            return {"input_ids": example.input_ids, "labels": example.labels}

    model = AutoModelForCausalLM.from_pretrained(
        arguments.base, torch_dtype=torch.bfloat16, device_map={"": 0}
    )
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    model = get_peft_model(
        model,
        LoraConfig(
            r=arguments.rank,
            lora_alpha=arguments.alpha,
            lora_dropout=arguments.dropout,
            bias="none",
            task_type="CAUSAL_LM",
            target_modules="all-linear",
        ),
    )
    model.print_trainable_parameters()

    collator = DataCollatorForSeq2Seq(
        tokenizer=tokenizer, padding=True, label_pad_token_id=-100, return_tensors="pt"
    )
    training = TrainingArguments(
        output_dir=str(arguments.out / "checkpoints"),
        per_device_train_batch_size=arguments.batch_size,
        gradient_accumulation_steps=arguments.grad_accum,
        num_train_epochs=arguments.epochs,
        learning_rate=arguments.learning_rate,
        lr_scheduler_type="cosine",
        warmup_ratio=arguments.warmup_ratio,
        bf16=True,
        logging_steps=arguments.log_every,
        save_strategy="epoch",
        report_to=[],
        seed=arguments.seed,
        gradient_checkpointing=True,
    )
    trainer = Trainer(
        model=model, args=training, train_dataset=MaskedRows(), data_collator=collator
    )
    trainer.train()
    arguments.out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(arguments.out)
    tokenizer.save_pretrained(arguments.out)
    print(f"adapter written to {arguments.out}")

    if arguments.merged is not None:
        from peft import PeftModel

        merged = PeftModel.from_pretrained(
            AutoModelForCausalLM.from_pretrained(
                arguments.base, torch_dtype=torch.bfloat16, device_map={"": 0}
            ),
            str(arguments.out),
        ).merge_and_unload()
        arguments.merged.mkdir(parents=True, exist_ok=True)
        merged.save_pretrained(arguments.merged, safe_serialization=True)
        tokenizer.save_pretrained(arguments.merged)
        print(f"merged bf16 weights written to {arguments.merged}")
    return 0


def dry_run(arguments, rows: list[dict]) -> int:
    """Report the cost of the run without a device: token counts, targets, and what it drops."""
    from transformers import AutoTokenizer  # noqa: PLC0415 - only needed for a dry run

    tokenizer = AutoTokenizer.from_pretrained(arguments.base, trust_remote_code=True)
    examples, dropped = build_examples(tokenizer, rows, max_length=arguments.max_length)
    summary = packing_summary(examples, batch_size=arguments.batch_size)
    steps = summary["optimizer_steps_per_epoch"] * arguments.epochs / arguments.grad_accum
    print(json.dumps({"rows": len(rows), "dropped": dropped, **summary,
                      "optimizer_steps": int(round(steps))}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
