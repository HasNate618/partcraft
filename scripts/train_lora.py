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
import os
import types
from pathlib import Path

from partcraft.offload import offload_activations, offload_checkpoints
from partcraft.training import (
    build_examples,
    load_rows,
    packing_summary,
    retention_table,
)

# What --dry-run reports unless told otherwise: the two budgets the box can actually reach, and the
# ones on either side of them, so retention is measured rather than assumed.
DRY_RUN_LENGTHS = "8192,12288,16384,20480,24576"


def load_tokenizer(base: str):
    """The tokenizer for ``base``. A seam, so the dry run can be tested without the weights."""
    from transformers import AutoTokenizer  # noqa: PLC0415 - only needed off the pure paths

    return AutoTokenizer.from_pretrained(base, trust_remote_code=True)


def _device_index() -> int:
    """This process's card. Under ``torchrun`` that is ``LOCAL_RANK``, and not always zero."""
    return int(os.environ.get("LOCAL_RANK", "0"))


def _placement(arguments) -> dict | str:
    """Where the weights go: this process's own card, unless sharding was asked for."""
    if arguments.device_map != "single":
        return "auto"
    return {"": _device_index()}


def merge_class(base: str, *, multimodal: bool = False):
    """The architecture class the adapter was trained against.

    Training loads ``AutoModelForCausalLM``, which for this checkpoint is the text-only class: its
    decoder layers live at ``model.layers.*`` and there is no ``visual.*`` at all.
    ``Qwen3_5ForConditionalGeneration`` keeps the same layers at
    ``model.language_model.layers.*``, so an adapter trained on one and merged into the other
    matches no keys. peft does not raise: it merges nothing and writes a checkpoint that is the
    base model wearing the adapter's name.

    Text-only is therefore the default, which also matches what ships: the corpus has no image
    rows and the working GGUF is text weights plus the stock ``mmproj``.
    """
    import importlib  # noqa: PLC0415 - only the merge path needs it

    import transformers  # noqa: PLC0415

    if not multimodal:
        return transformers.AutoModelForCausalLM

    from transformers import AutoConfig  # noqa: PLC0415

    config = AutoConfig.from_pretrained(base, trust_remote_code=True)
    wanted = list(getattr(config, "architectures", None) or [])
    if not wanted:
        raise SystemExit(f"{base} declares no architectures; cannot choose a merge class")
    for name in wanted:
        found = getattr(transformers, name, None)
        if found is not None:
            return found
    try:
        module = importlib.import_module(f"transformers.models.{config.model_type}")
    except ImportError:
        module = None
    for name in wanted:
        found = getattr(module, name, None) if module is not None else None
        if found is not None:
            return found
    raise SystemExit(
        f"transformers exposes no class for {wanted}; cannot merge into the declared architecture"
    )


def canonical_base_id(base: str) -> str:
    """The hub id a saved adapter should name as its base.

    ``--base`` is often a local directory (``models/Qwen3.5-4B`` on the rented box), and peft copies
    whatever it was handed into ``base_model_name_or_path``. A published adapter then names a path
    nobody else has, and ``PeftModel.from_pretrained`` fails unless the caller overrides it. The
    base's own ``config.json`` records the hub id it came from (``_name_or_path``), so prefer that
    when it looks like ``org/name``; otherwise keep the argument as given.
    """
    try:
        recorded = json.loads((Path(base) / "config.json").read_text())
    except (OSError, ValueError):
        return base
    name = str(recorded.get("_name_or_path") or "")
    looks_like_id = name.count("/") == 1 and " " not in name and ".." not in name
    return name if looks_like_id else base


def stamp_base_id(out, base: str) -> None:
    """Rewrite ``base_model_name_or_path`` in a just-saved adapter to the hub id.

    A silent no-op when no config was written, so this cannot be the reason a run fails after the
    expensive part is finished.
    """
    path = Path(out) / "adapter_config.json"
    if not path.is_file():
        return
    payload = json.loads(path.read_text())
    payload["base_model_name_or_path"] = canonical_base_id(base)
    path.write_text(json.dumps(payload, indent=2) + "\n")


def adapter_device(placement: str) -> str:
    """Where peft should load the adapter tensors.

    ``--merge-device cpu`` only moves the *base*; peft's ``load_peft_weights`` defaults to
    ``infer_device()``, which is cuda whenever a GPU is visible. On a box that is mid-training the
    card has no room for even the adapter, and the merge dies with an OOM on device 0 -- which is
    what happened on a run whose whole point was to merge without touching the GPUs.
    """
    return "cpu" if str(placement).startswith("cpu") else str(placement)


def modules_in_adapter(keys: list[str]) -> int:
    """How many modules the adapter file actually adapts.

    Each adapted module contributes a ``lora_A`` and a ``lora_B`` tensor, and merging it changes
    exactly one weight in the base. Counting modules is therefore the number of changed tensors a
    complete merge must produce -- which is how a partial merge, where peft silently matched only
    some of the keys, is caught.
    """
    return len({key.split(".lora_")[0] for key in keys if ".lora_" in key})


def adapter_keys(adapter_dir) -> list[str]:
    """Tensor names in a saved adapter, or an empty list when the format is not readable here."""
    path = adapter_dir / "adapter_model.safetensors"
    if not path.is_file():
        return []
    try:
        from safetensors import safe_open  # noqa: PLC0415 - only the merge path needs it
    except ImportError:
        return []
    with safe_open(str(path), framework="pt") as handle:
        return list(handle.keys())


def merge_shortfall(changed: int, expected: int) -> str | None:
    """Why this merge is incomplete, or None when every adapted module was merged.

    ``expected`` is 0 when the adapter file could not be read here, in which case there is nothing
    to compare against and the zero-changed check below still applies.
    """
    if expected and changed < expected:
        return (
            f"the merge changed {changed} tensors but the adapter adapts {expected} modules: peft "
            "matched only part of the adapter, so this checkpoint is the base model plus a "
            "fragment."
        )
    return None


def merge_changed_weights(before: dict, after: dict) -> int:
    """How many tensors the merge actually moved.

    A silent zero-merge is the failure that costs a run: the checkpoint loads, the adapter file
    exists, and the weights are the base model. Counting the tensors that differ turns that into a
    number the caller can refuse on.
    """
    changed = 0
    for name, tensor in after.items():
        original = before.get(name)
        if original is not None and not original.equal(tensor):
            changed += 1
    return changed


def head_needs_bf16(dtype_name: str) -> bool:
    """Whether a vocabulary head's dtype is one the chunked loss would have to upcast to.

    Separate from the cast so the decision can be tested without a device: torch is a training
    extra, and a test that skips locally is a test that never runs.
    """
    return not dtype_name.endswith("bfloat16")


def keep_head_in_bf16(model, *, load_4bit: bool) -> bool:
    """Leave the vocabulary head in bf16 after a 4-bit load, and say what it did.

    ``prepare_model_for_kbit_training`` upcasts the output layer to fp32 so a quantised model can be
    sampled without precision loss. For training it is the wrong trade: the head is
    ``248320 x 2560``, so fp32 costs 2.54 GiB instead of 1.27, and the chunked loss casts its rows
    to the weight's dtype, which turns the vocabulary projection into a slow SIMT matmul instead of
    an Ampere bf16 Tensor Core one.

    Returns whether the dtype was changed, so the caller can print it rather than assume it.
    """
    if not load_4bit:
        return False
    head = model.get_output_embeddings() if hasattr(model, "get_output_embeddings") else None
    if head is None or not hasattr(head, "weight"):
        return False
    if not head_needs_bf16(str(head.weight.dtype)):
        return False
    import torch  # noqa: PLC0415 - the decision above is testable without a device

    head.to(torch.bfloat16)
    return True


def _unwrap(model):
    """The model inside its DistributedDataParallel wrapper, if there is one.

    DDP proxies ``forward()`` and nothing else: no ``get_base_model``, no ``.model``, no
    ``.lm_head``. The chunked loss needs the backbone and the head themselves, so the wrapper has to
    come off first -- which single-process runs never revealed, because there is no wrapper.
    """
    return model.module if hasattr(model, "module") else model


def _backbone_and_head(model):
    """Split a (possibly PEFT-wrapped, possibly 4-bit) causal LM into backbone and vocabulary head.

    LoRA adapters are injected inside the backbone, whose weights are quantised under QLoRA. The
    head is projected directly: ``all-linear`` deliberately leaves the output layer alone, so the
    head holds no adapter and needs no unwrapping.
    """
    core = _unwrap(model)
    target = core.get_base_model() if hasattr(core, "get_base_model") else core
    backbone = getattr(target, "model", None)
    head = getattr(target, "lm_head", None)
    if backbone is None or head is None:
        raise TypeError(
            f"{type(target).__name__} exposes no .model/.lm_head; the chunked loss needs both "
            "(the full-logits path is what does not fit in memory)"
        )
    return backbone, head


DROP_TOLERANCE = 0.10


def check_drops(kept: int, dropped: dict[str, int], *, allow: bool) -> None:
    """Refuse to train on a fraction of the corpus that nobody chose.

    ``--max-length`` too small for the corpus does not fail: it quietly drops rows and reports a
    smaller number of examples, so a run costs the same and trains on less. Run 1's default of 4096
    keeps 443 of the v2 corpus's 2,578 rows, and the only symptom is a summary line nobody reads.
    """
    lost = sum(dropped.values())
    total = kept + lost
    if not total or allow or lost / total <= DROP_TOLERANCE:
        return
    share = 100 * lost / total
    # Only the rows that really are too long can be rescued by raising --max-length, and suggesting
    # that for a row with nothing to train on sends the reader after the wrong fix.
    reasons = {
        reason: count
        for reason, count in (dropped or {}).items()
        if count
    }
    detail = ", ".join(f"{count} {reason}" for reason, count in sorted(reasons.items()))
    raise SystemExit(
        f"{lost} of {total} rows ({share:.0f}%) would be dropped, not truncated ({detail}); the run"
        f" would train on {kept}. Raise --max-length for rows longer than the context, check the"
        " mask for rows with nothing to train on, or pass --allow-drops if that subset is what you"
        " meant."
    )


def world_size() -> int:
    """How many ranks torchrun launched, so step counts match what each rank actually runs."""
    try:
        return max(1, int(os.environ.get("WORLD_SIZE", "1")))
    except ValueError:
        return 1


def build_parser() -> argparse.ArgumentParser:
    """The command line, separately from running it, so the defaults can be tested."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=Path, required=True, help="SFT JSONL from build_sft.py")
    parser.add_argument("--base", default="Qwen/Qwen3.5-4B", help="base model id or local path")
    parser.add_argument("--out", type=Path, required=True, help="adapter output directory")
    parser.add_argument("--merged", type=Path, default=None, help="also write merged bf16 weights")
    parser.add_argument(
        "--merge-only",
        action="store_true",
        help="merge the adapter in --out into --merged and stop; run this on one card, once",
    )
    parser.add_argument("--rank", type=int, default=32)
    parser.add_argument("--alpha", type=int, default=64)
    parser.add_argument("--dropout", type=float, default=0.05)
    parser.add_argument("--epochs", type=float, default=3.0)
    parser.add_argument("--learning-rate", type=float, default=1e-4)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument(
        "--max-length",
        type=int,
        default=32768,
        help="rows longer than this are dropped, not truncated; the default fits 99.3%% of the v2"
        " corpus and costs nothing when rows are shorter",
    )
    parser.add_argument(
        "--allow-drops",
        action="store_true",
        help="train even though more than 10%% of rows do not fit --max-length",
    )
    parser.add_argument(
        "--dry-run-lengths",
        default=DRY_RUN_LENGTHS,
        help="budgets --dry-run reports retention at, so a length is chosen from data",
    )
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
        default=256,
        help="trained positions per vocabulary projection; bounds the fp32 logits allocation",
    )
    parser.add_argument(
        "--merge-device",
        default="cpu",
        help="where to merge; cpu avoids holding two bf16 copies on a 15 GiB card",
    )
    parser.add_argument(
        "--multimodal",
        action="store_true",
        help="merge into the vision-bearing class instead of the one training used",
    )
    parser.add_argument(
        "--offload-activations",
        action="store_true",
        help="park saved tensors in host memory; reaches almost nothing while checkpointing is on",
    )
    parser.add_argument(
        "--offload-checkpoints",
        action="store_true",
        help="park each checkpointed layer's input in host memory: ~5 GiB at 32768",
    )
    parser.add_argument(
        "--offload-min-mb",
        type=int,
        default=8,
        help="only offload saved tensors at least this large, in MiB",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="tokenise, mask and count, without a device"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    arguments = parser.parse_args(argv)

    if arguments.merge_only:
        return merge_adapter(arguments)

    if arguments.offload_activations and arguments.stock_loss:
        raise SystemExit(
            "--offload-activations is wired into the chunked loss only; --stock-loss projects the "
            "whole sequence through the vocabulary, which is the allocation offload exists to avoid"
        )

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

    from partcraft.loss import chunked_lm_loss

    set_seed(arguments.seed)
    tokenizer = AutoTokenizer.from_pretrained(arguments.base, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    examples, dropped = build_examples(
        tokenizer, rows, max_length=arguments.max_length, enable_thinking=True
    )
    summary = packing_summary(examples, batch_size=arguments.batch_size)
    print("examples:", summary, "dropped:", dropped)
    check_drops(len(examples), dropped, allow=arguments.allow_drops)

    class ChunkedLossTrainer(Trainer):
        """Cross-entropy without full-length logits, normalised over the accumulation window.

        Qwen3.5-4B's vocabulary is 248,320 tokens, so a `[1, 4096, 248320]` fp32 logits tensor is
        about 12 GB -- the entire reason a 4-bit 4B model ran out of memory at 4096 positions on a
        15 GB card. This forwards the backbone once and projects only the trained positions through
        the vocabulary head, a slice at a time. The arithmetic is a token-weighted mean either way.

        It divides by ``num_items_in_batch`` when the Trainer passes one. Modern transformers stops
        dividing by ``gradient_accumulation_steps`` once the loss accepts that argument, and a loss
        that ignores it is silently 8x too large -- which is what produced a constant 8.383 on a
        1.05 loss. A wrong loss that is uniformly wrong looks converged.
        """

        def __init__(
            self, *args, chunk: int = 256, offload: bool = False, min_bytes: int = 0, **kwargs
        ):
            super().__init__(*args, **kwargs)
            self.chunk = chunk
            self.offload = offload
            self.min_bytes = min_bytes
            self._logged_peak = False
            self._logged_offload = False

        def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None, **kw):
            labels = inputs.pop("labels")
            backbone, head = _backbone_and_head(model)
            # The context wraps the forward only: the hooks put tensors back as the backward pass
            # asks for them, and closing before backward() is what lets the pool be reclaimed.
            with offload_activations(enabled=self.offload, min_bytes=self.min_bytes) as stats:
                hidden = backbone(**inputs, use_cache=False).last_hidden_state
            loss = chunked_lm_loss(
                hidden,
                head,
                labels,
                chunk=self.chunk,
                num_items_in_batch=num_items_in_batch,
            )
            if not self._logged_peak and torch.cuda.is_available():
                self._logged_peak = True
                peak = torch.cuda.max_memory_allocated(_device_index()) / 1024**3
                print(f"peak vram after step 1: {peak:.2f} GiB", flush=True)
            if not self._logged_offload and self.offload:
                self._logged_offload = True
                print(str(stats), flush=True)
            if return_outputs:
                return loss, types.SimpleNamespace(loss=loss)
            return loss

    class MaskedRows(torch.utils.data.Dataset):
        """Hands the trainer only the ids and the labels the mask produced."""

        def __len__(self) -> int:
            return len(examples)

        def __getitem__(self, index: int) -> dict:
            example = examples[index]
            return {"input_ids": example.input_ids, "labels": example.labels}

    # One card by default. Sharding looks like it helps, but the loss and the hidden states still
    # land on one device, so the peak is unchanged while every layer boundary costs a host copy.
    #
    # Under `torchrun --nproc_per_node=2` each rank feeds a different batch through its own replica,
    # so the index has to come from LOCAL_RANK. Hardcoding 0 puts both 4-bit models on cuda:0, and
    # Trainer cannot move a quantised model afterwards -- the second rank just runs out of memory.
    placement = _placement(arguments)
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
    if keep_head_in_bf16(model, load_4bit=arguments.load_4bit):
        head = model.get_output_embeddings()
        print(
            f"vocabulary head kept in bf16 ({head.weight.numel() * 2 / 2**30:.2f} GiB instead of"
            f" {head.weight.numel() * 4 / 2**30:.2f} GiB, and a Tensor Core matmul)",
            flush=True,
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
    if arguments.offload_checkpoints:
        # Checkpointing stores every layer's input and that is where the memory goes: 32 layers x
        # length x 2560 x 2 bytes is 5.0 GiB at 32768. Rewiring the checkpoint function moves those
        # to the host, which is what makes 32768 fit on a 14.6 GiB card.
        rewired = offload_checkpoints(model, min_bytes=arguments.offload_min_mb * 1024**2)
        print(f"checkpoint offload: rewired {rewired} layers")
    model.print_trainable_parameters()
    index = _device_index()
    used = torch.cuda.memory_allocated(index) / 2**30
    total = torch.cuda.get_device_properties(index).total_memory / 2**30
    print(f"gpu allocated after load: {used:.1f} GiB of {total:.1f} GiB")

    # transformers 5 removed `warmup_ratio`; a step count means the same thing on every version.
    # The dataloader is split across ranks, so each rank sees 1/world_size of the rows and the
    # optimizer takes that many fewer steps. Counting globally made warmup twice as long on the
    # two-card run as the printed number claimed.
    steps_per_epoch = max(
        1, summary["optimizer_steps_per_epoch"] // (arguments.grad_accum * world_size())
    )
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
        # Rows of similar length share a batch, so a batch pads to its own longest row instead of
        # the corpus's. transformers 5 renamed the old `group_by_length` boolean to this strategy
        # name; its LengthGroupedSampler infers lengths from the `input_ids` the dataset already
        # returns, and handles the distributed case.
        train_sampling_strategy="group_by_length",
        # Left at the default on purpose. `target_modules="all-linear"` adapts the vision tower too,
        # and a text-only batch never touches those parameters, so telling DDP not to look for
        # unused ones makes the second rank's all-reduce fail rather than save time. Turning this
        # off is only safe once the adapter stops targeting `visual.*`.
        ddp_find_unused_parameters=True,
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
        else ChunkedLossTrainer(
            **shared,
            chunk=arguments.loss_chunk,
            offload=arguments.offload_activations,
            min_bytes=arguments.offload_min_mb * 1024**2,
        )
    )
    trainer.train()
    arguments.out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(arguments.out)
    tokenizer.save_pretrained(arguments.out)
    stamp_base_id(arguments.out, arguments.base)
    print(f"adapter written to {arguments.out}")

    if arguments.merged is not None:
        merge_adapter(arguments)
    return 0


def merge_adapter(arguments) -> int:
    """Fold the adapter in ``--out`` into a bf16 base and write it to ``--merged``.

    Its own command, because under ``torchrun --nproc_per_node=2`` both ranks would otherwise merge
    the same adapter into the same directory at once, and each would need the whole ~8 GiB bf16 base
    on its card to do it. On one card it costs a few minutes and cannot race itself.
    """
    if arguments.merged is None:
        raise SystemExit("--merge-only needs --merged, or there is nowhere to write the result")

    import torch  # noqa: PLC0415 - only the merge path needs a device
    from peft import PeftModel  # noqa: PLC0415
    from transformers import AutoTokenizer  # noqa: PLC0415

    # On the CPU by default. Merging needs two copies of a bf16 base at once -- the model and the
    # snapshot it is compared against -- which is 16 GiB on a card with 15, and this runs *after*
    # the training money is spent. The box has 120 GB of RAM and merging there takes seconds.
    placement = arguments.merge_device
    base_class = merge_class(arguments.base, multimodal=arguments.multimodal)
    base = base_class.from_pretrained(
        arguments.base,
        dtype=torch.bfloat16,
        device_map=placement,
        trust_remote_code=True,
    )
    before = {name: tensor.detach().clone() for name, tensor in base.state_dict().items()}
    merged = PeftModel.from_pretrained(
        base, str(arguments.out), torch_device=adapter_device(placement)
    ).merge_and_unload()

    changed = merge_changed_weights(before, merged.state_dict())
    shortfall = merge_shortfall(changed, modules_in_adapter(adapter_keys(arguments.out)))
    if shortfall:
        raise SystemExit(
            f"{shortfall} Check that {arguments.out} was trained on {base_class.__name__}."
        )
    if changed == 0:
        raise SystemExit(
            f"the merge changed no weights, so {arguments.out} does not match "
            f"{base_class.__name__}. Training uses AutoModelForCausalLM, whose layers are at "
            "model.layers.*; merging into Qwen3_5ForConditionalGeneration "
            "(model.language_model.*) matches no keys. Drop --multimodal."
        )
    visual = [name for name, _ in merged.named_parameters() if "visual." in name]
    if arguments.multimodal and not visual:
        raise SystemExit(
            f"the merged checkpoint carries no visual.* tensors ({base_class.__name__}); the "
            "stock mmproj would not attach"
        )
    arguments.merged.mkdir(parents=True, exist_ok=True)
    merged.save_pretrained(arguments.merged, safe_serialization=True)
    AutoTokenizer.from_pretrained(arguments.base, trust_remote_code=True).save_pretrained(
        arguments.merged
    )
    print(
        f"merged bf16 weights written to {arguments.merged} "
        f"({changed} tensors changed, {base_class.__name__})"
    )
    return 0


def dry_run(arguments, rows: list[dict]) -> int:
    """Report what each candidate ``max_length`` costs, from a machine with no device.

    The length is the one decision a CPU can still make well. A row longer than the budget is
    dropped whole rather than truncated, so the cost of a budget is how many rows it loses -- and
    that is measured against this corpus, not inferred from a percentile of another one.
    """
    tokenizer = load_tokenizer(arguments.base)
    budgets = [int(part) for part in arguments.dry_run_lengths.split(",") if part.strip()]
    examples, dropped = build_examples(
        tokenizer, rows, max_length=arguments.max_length, enable_thinking=True
    )
    summary = packing_summary(examples, batch_size=arguments.batch_size)
    steps = summary["optimizer_steps_per_epoch"] * arguments.epochs / arguments.grad_accum
    print(
        json.dumps(
            {
                "rows": len(rows),
                "max_length": arguments.max_length,
                "enable_thinking": True,
                "retention": retention_table(tokenizer, rows, budgets, enable_thinking=True),
                "dropped": dropped,
                **summary,
                "optimizer_steps": int(round(steps)),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
