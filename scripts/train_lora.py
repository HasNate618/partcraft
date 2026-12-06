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
        "--load-4bit",
        action="store_true",
        help="nf4 quantised base weights (QLoRA); the only way a 4B model fits 15 GiB",
    )
    parser.add_argument(
        "--device-map",
        default="single",
        choices=("single", "auto"),
        help="'single' keeps the whole model on cuda:0; 'auto' shards it across visible GPUs",
    )
    parser.add_argument(
        "--stock-loss",
        action="store_true",
        help="use transformers' own loss; it matches the reference exactly",
    )
    parser.add_argument(
        "--loss-chunk",
        type=int,
        default=512,
        help="sequence positions per cross-entropy chunk; bounds the fp32 logits allocation",
    )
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

    class ChunkedLossTrainer(Trainer):
        """Cross-entropy in sequence chunks.

        Qwen's vocabulary is 151,936 tokens. Upcasting a 4,096-token logits tensor to fp32 for the
        loss is 2.5 GiB in one allocation -- on a 15 GiB card that is the difference between
        training and an out-of-memory error at step six. Summing over chunks keeps the peak bounded
        and changes nothing mathematically: the loss is still a token-weighted mean.
        """

        def __init__(self, *args, chunk: int = 512, **kwargs):
            super().__init__(*args, **kwargs)
            self.chunk = chunk

        def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
            labels = inputs.pop("labels")
            outputs = model(**inputs)
            logits = outputs.logits
            shift_logits = logits[:, :-1]
            shift_labels = labels[:, 1:]
            total = None
            counted = 0
            for start in range(0, shift_labels.size(1), self.chunk):
                stop = min(start + self.chunk, shift_labels.size(1))
                chunk_logits = shift_logits[:, start:stop]
                chunk_labels = shift_labels[:, start:stop]
                mask = chunk_labels.ne(-100)
                if not bool(mask.any()):
                    continue
                piece = torch.nn.functional.cross_entropy(
                    chunk_logits.reshape(-1, chunk_logits.size(-1)).float(),
                    chunk_labels.reshape(-1),
                    ignore_index=-100,
                    reduction="sum",
                )
                total = piece if total is None else total + piece
                counted += int(mask.sum())
            if total is None:
                total = logits.sum() * 0.0
            loss = total / max(counted, 1)
            return (loss, outputs) if return_outputs else loss

    class MaskedRows(torch.utils.data.Dataset):
        """Hands the trainer only the ids and the labels the mask produced."""

        def __len__(self) -> int:
            return len(examples)

        def __getitem__(self, index: int) -> dict:
            example = examples[index]
            return {"input_ids": example.input_ids, "labels": example.labels}

    # One card by default. Sharding looks like it helps, but the loss and the hidden states still
    # land on one device, so the peak is unchanged while every layer boundary costs a host copy.
    placement = {"": 0} if arguments.device_map == "single" else "auto"
    if arguments.load_4bit:
        from transformers import BitsAndBytesConfig

        # 8.1 GiB of bf16 weights leaves no room for a 4096-token backward pass on a 15 GiB card.
        # nf4 holds 4B parameters in ~2.5 GiB; compute stays bf16, so the adapter learns in bf16.
        quantisation = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )
        model = AutoModelForCausalLM.from_pretrained(
            arguments.base, quantization_config=quantisation, device_map=placement
        )
        from peft import prepare_model_for_kbit_training

        model = prepare_model_for_kbit_training(
            model,
            use_gradient_checkpointing=True,
            gradient_checkpointing_kwargs={"use_reentrant": True},
        )
    else:
        model = AutoModelForCausalLM.from_pretrained(
            arguments.base, torch_dtype=torch.bfloat16, device_map=placement
        )
    model.config.use_cache = False  # no generation here, and the KV cache is pure waste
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
    # Checkpointing is enabled *after* the adapter is applied: peft rewraps the module, and enabling
    # it first leaves the wrapped model recomputing nothing, which shows up as 12 GB of activations
    # on a 4B model and an out-of-memory error in the loss.
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": True})
    model.config.use_cache = False  # a batch of KV cache buys nothing during training
    model.enable_input_require_grads()
    model.print_trainable_parameters()
    used = torch.cuda.memory_allocated() / 2**30
    total = torch.cuda.get_device_properties(0).total_memory / 2**30
    print(f"gpu allocated after load: {used:.1f} GiB of {total:.1f} GiB")

    # transformers 5 removed `warmup_ratio`; a step count means the same thing on every version.
    steps_per_epoch = max(1, summary["optimizer_steps_per_epoch"] // arguments.grad_accum)
    total_steps = max(1, int(round(steps_per_epoch * arguments.epochs)))
    warmup_steps = max(1, int(round(total_steps * arguments.warmup_ratio)))
    print(f"optimizer steps: {total_steps}, warmup: {warmup_steps}")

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
        warmup_steps=warmup_steps,
        bf16=True,
        logging_steps=arguments.log_every,
        save_strategy="epoch",
        report_to=[],
        seed=arguments.seed,
        gradient_checkpointing=False,  # enabled on the model, where peft's rewrap cannot undo it
    )
    shared = {
        "model": model,
        "args": training,
        "train_dataset": MaskedRows(),
        "data_collator": collator,
    }
    trainer = (
        Trainer(**shared)
        if arguments.stock_loss
        else ChunkedLossTrainer(**shared, chunk=arguments.loss_chunk)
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
                arguments.base, torch_dtype=torch.bfloat16, device_map=placement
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
