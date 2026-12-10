"""Decide whether a rented GPU box is worth paying to train on, before the meter matters.

Every failure this gate looks for is silent. A wrong Gated Delta Net gradient raises nothing and
the loss curve still descends; a wrong ``max_length`` shows up as a dropped-row count nobody reads;
a card that is not the one you rented looks like a slow epoch. So the gate does not ask "did it
run", it measures the four things that decide the run:

1. the card, and whether it is the A16-class sm_86 part the memory budget was computed for;
2. the pinned ``fla`` version, and whether its Gated Delta Net kernel agrees with the PyTorch
   reference in bf16 on *this* die (fla-org/flash-linear-attention#1598: on sm_80 with 0.5.2 the
   layer-0 gradient cosine is about -0.07 while the reference is 0.995);
3. a 20-step QLoRA smoke at each candidate ``max_length``, recording peak VRAM and tokens/second;
4. what those numbers project to for a real corpus, in rented hours.

It exits nonzero when the environment is unusable and says what to do instead. A gate that goes
green on a stub is worse than no gate, so every measurement here either comes from the device or is
reported as ``unverified`` -- never as ``ok``.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import importlib.metadata
import json
import os
import sys
import time
import traceback
from pathlib import Path
from typing import Any

from partcraft.training import load_rows, retention_table

# The card the memory budget was computed against. A different part means a different ceiling.
A16_CAPABILITY = (8, 6)

# 0.5.2 is the release with the bf16 Ampere gradient bug; 0.6.0 is the fixed line.
FLA_MINIMUM = (0, 6, 0)
FLA_KNOWN_BAD = {(0, 5, 2)}

DEFAULT_LENGTHS_TEXT = "8192,16384,24576,32768,65536"

# fla's chunked kernel is ~2.9x faster than transformers' PyTorch reference in the #1598 benchmark.
REFERENCE_SLOWDOWN = 2.9

# cosine(fla bf16, reference bf16): the reference itself sits ~0.995 against fp32 truth, so two
# honest implementations land near 0.99 and a broken one lands near zero.
PARITY_FLOOR = 0.95
# Two runs of one input: the broken kernel was non-deterministic, a correct one is not.
REPEAT_FLOOR = 0.99

TARGET_ROWS = 2500
TARGET_EPOCHS = 2

EXIT_OK = 0
EXIT_UNUSABLE = 1
EXIT_DEGRADED = 2

# The two weights #1598 measured: an early Gated Delta Net layer, then a late full-attention one.
PROBE_SUFFIXES = (
    "layers.0.linear_attn.in_proj_qkv.weight",
    "layers.31.self_attn.q_proj.weight",
)


def parse_version(text: str) -> tuple[int, ...]:
    """``"0.6.0"`` -> ``(0, 6, 0)``; anything unparseable -> ``()``."""
    parts: list[int] = []
    for chunk in str(text).split("."):
        digits = ""
        for character in chunk:
            if not character.isdigit():
                break
            digits += character
        if not digits:
            break
        parts.append(int(digits))
    return tuple(parts)


def fla_verdict(version: str | None) -> tuple[str, str]:
    """What to make of an installed fla version, and what to do about it."""
    if version is None:
        return (
            "fail",
            "flash-linear-attention is absent: transformers falls through to its PyTorch "
            "reference, which is correct but ~2.9x slower",
        )
    parsed = parse_version(version)
    if not parsed:
        return "warn", f"unparseable fla version {version!r}"
    if tuple(parsed[:3]) in FLA_KNOWN_BAD:
        return (
            "fail",
            f"fla {version} is the buggy release: bf16 layer-0 gradient cosine about -0.07 on "
            "Ampere, non-deterministic, and it raises nothing. Install fla==0.6.0.",
        )
    if tuple(parsed[:3]) < FLA_MINIMUM:
        return "fail", f"fla {version} predates {'.'.join(str(part) for part in FLA_MINIMUM)}"
    return "ok", f"fla {version}"


def installed_version(distribution: str) -> str | None:
    """The installed version of a distribution, or ``None`` when it is not there."""
    try:
        return importlib.metadata.version(distribution)
    except importlib.metadata.PackageNotFoundError:
        return None


def parse_lengths(text: str) -> list[int]:
    """``"8192,16384"`` -> ``[8192, 16384]``, in the order given, rejecting nonsense."""
    lengths = [int(part) for part in text.split(",") if part.strip()]
    if not lengths:
        raise ValueError("no max_length given")
    if any(length <= 0 for length in lengths):
        raise ValueError(f"max_length must be positive, got {lengths}")
    return lengths


def parse_sm(text: str) -> tuple[int, int] | None:
    """``"8.6"`` -> ``(8, 6)``; ``""`` -> ``None`` (accept whatever card is there)."""
    if not text.strip():
        return None
    major, _, minor = text.strip().partition(".")
    return (int(major), int(minor or 0))


def needs_offload_retry(
    run: dict[str, Any], *, offload: bool, retry: bool
) -> bool:
    """Whether a length that just failed is worth trying again with the activations on the host.

    The first run is the control: if the sequence fits without offload, offload off is faster and
    the run stays as it is. Only an out-of-memory run has a reason to pay PCIe.
    """
    return retry and not offload and run.get("status") == "oom"


def projected_hours(tokens: int, tokens_per_second: float) -> float | None:
    """Rented hours to push ``tokens`` at a measured rate, or ``None`` without a rate."""
    if tokens <= 0 or tokens_per_second <= 0:
        return None
    return round(tokens / tokens_per_second / 3600, 2)


def project(
    *,
    mean_tokens: float,
    tokens_per_second: float,
    rows: int = TARGET_ROWS,
    epochs: int = TARGET_EPOCHS,
    cards: int = 1,
    efficiency: float = 1.0,
) -> dict[str, Any]:
    """Turn a measured rate into the number that decides whether the run is affordable."""
    tokens = int(round(mean_tokens * rows * epochs))
    rate = tokens_per_second * cards * efficiency
    return {
        "rows": rows,
        "epochs": epochs,
        "mean_tokens": round(mean_tokens, 1),
        "tokens": tokens,
        "cards": cards,
        "tokens_per_second": round(rate, 1),
        "hours": projected_hours(tokens, rate),
    }


def decide(
    checks: list[dict[str, str]],
    runs: list[dict[str, Any]],
    *,
    fallback: str,
    safe_length: int,
) -> tuple[int, str]:
    """The exit code, and the one sentence an operator needs at 3 a.m."""
    failing = [check for check in checks if check["status"] == "fail"]
    hard = [check for check in failing if "fla" not in check["name"]]
    fla_failing = [check for check in failing if "fla" in check["name"]]

    if hard:
        return EXIT_UNUSABLE, "unusable: " + "; ".join(f"{c['name']}: {c['detail']}" for c in hard)
    if fla_failing:
        joined = "; ".join(c["detail"] for c in fla_failing)
        if fallback == "reference":
            return (
                EXIT_DEGRADED,
                "usable only without fla: run `pip uninstall -y flash-linear-attention` and expect "
                f"~{REFERENCE_SLOWDOWN:g}x wall clock; {joined}",
            )
        return (
            EXIT_UNUSABLE,
            f"the Gated Delta Net kernel is not trustworthy here: {joined}. "
            "Re-run with --fla-fallback reference to proceed on the slow correct path.",
        )

    ok_runs = [run for run in runs if run.get("status") == "ok"]
    if not ok_runs:
        return EXIT_UNUSABLE, "no max_length completed a smoke run; nothing can be trained here"
    if not any(run["max_length"] >= safe_length for run in ok_runs):
        largest = max(run["max_length"] for run in ok_runs)
        return (
            EXIT_UNUSABLE,
            f"no run reached max_length {safe_length}; the largest that fit was {largest}",
        )
    largest = max(run["max_length"] for run in ok_runs)
    return EXIT_OK, f"usable: smoke passed at up to max_length {largest}"


def render_table(checks: list[dict[str, str]], runs: list[dict[str, Any]], report: dict) -> str:
    """A human table over the same data the JSON carries."""
    width = max([len(check["name"]) for check in checks] + [6])
    lines = [f"{'CHECK'.ljust(width)}  STATUS  DETAIL", "-" * (width + 40)]
    for check in checks:
        name = check["name"].ljust(width)
        lines.append(f"{name}  {check['status'].upper():6}  {check['detail']}")

    if runs:
        lines += ["", f"{'MAX_LEN'.rjust(8)}  {'STATUS':6}  {'PEAK GiB':>9}  {'TOK/S':>8}  NOTE"]
        lines.append("-" * 58)
        for run in runs:
            peak = f"{run['peak_gib']:.2f}" if run.get("peak_gib") is not None else "-"
            rate = f"{run['tokens_per_second']:.1f}" if run.get("tokens_per_second") else "-"
            mark = "offload" if run.get("offload") else ""
            note = " ".join(part for part in (mark, run.get("note") or "") if part)
            lines.append(
                f"{run['max_length']:>8}  {run['status'].upper():6}  {peak:>9}  {rate:>8}  {note}"
            )

    projections = report.get("projections") or []
    if projections:
        lines += ["", "PROJECTED WALL CLOCK"]
        for item in projections:
            hours = item["hours"]
            hours_text = f"{hours:.1f} h" if hours is not None else "no rate"
            lines.append(
                f"  {item['rows']:,} rows x {item['epochs']} epochs "
                f"@ {item['mean_tokens']:,.0f} mean tokens = {item['tokens']:,} tokens"
            )
            lines.append(
                f"    {item['cards']} card(s) at {item['tokens_per_second']:,.1f} tok/s -> "
                f"{hours_text}"
            )

    retention = report.get("retention") or []
    if retention:
        header = f"{'MAX_LEN'.rjust(8)}  {'KEPT':>6}  {'DROPPED':>7}  {'TOKENS':>10}  RETAINED"
        lines += ["", header]
        lines.append("-" * 54)
        for row in retention:
            lines.append(
                f"{row['max_length']:>8}  {row['kept']:>6}  {row['dropped']:>7}  "
                f"{row['tokens']:>10}  {row['retained_fraction']:.2%}"
            )
    return "\n".join(lines)


def _torch():
    import torch  # noqa: PLC0415 - the CPU paths must run without it

    return torch


def require_cuda():
    """Torch, or a refusal. No measurement in this gate has a CPU substitute."""
    torch = _torch()
    if not torch.cuda.is_available():
        raise RuntimeError(
            "torch reports no CUDA device, so there is nothing to measure; "
            "this gate has no CPU mode"
        )
    return torch


def check_environment(
    *, expect_sm: tuple[int, int] | None = A16_CAPABILITY
) -> list[dict[str, str]]:
    """Torch, CUDA, the specific die, and bf16."""
    torch = _torch()
    checks: list[dict[str, str]] = [
        {
            "name": "torch",
            "status": "ok",
            "detail": f"{torch.__version__} (CUDA build {torch.version.cuda})",
        }
    ]
    if not torch.cuda.is_available():
        checks.append(
            {"name": "cuda", "status": "fail", "detail": "torch.cuda.is_available() is False"}
        )
        return checks

    count = torch.cuda.device_count()
    names, capabilities, sizes = [], [], []
    for index in range(count):
        properties = torch.cuda.get_device_properties(index)
        names.append(properties.name)
        capabilities.append((properties.major, properties.minor))
        sizes.append(round(properties.total_memory / 1024**3, 1))
    checks.append(
        {
            "name": "cuda",
            "status": "ok" if count else "fail",
            "detail": f"{count} device(s): "
            + ", ".join(
                f"{name} sm_{major}{minor} {size} GiB"
                for name, (major, minor), size in zip(names, capabilities, sizes, strict=True)
            ),
        }
    )
    if expect_sm is not None:
        wrong = [
            f"{name} is sm_{major}{minor}"
            for name, (major, minor) in zip(names, capabilities, strict=True)
            if (major, minor) != expect_sm
        ]
        checks.append(
            {
                "name": "sm",
                "status": "fail" if wrong else "ok",
                "detail": "; ".join(wrong)
                if wrong
                else f"every card is sm_{expect_sm[0]}{expect_sm[1]}, the part the budget assumes",
            }
        )
    bf16 = bool(torch.cuda.is_bf16_supported())
    checks.append(
        {
            "name": "bf16",
            "status": "ok" if bf16 else "fail",
            "detail": "bf16 supported" if bf16 else "no bf16; the model card requires it",
        }
    )
    return checks


def reference_gdn():
    """transformers' pure-PyTorch gated delta rule: the thing fla is checked against."""
    candidates = (
        "transformers.models.qwen3_5.modeling_qwen3_5",
        "transformers.models.qwen3_next.modeling_qwen3_next",
    )
    tried = []
    for path in candidates:
        try:
            module = importlib.import_module(path)
        except ImportError:
            tried.append(path)
            continue
        function = getattr(module, "torch_chunk_gated_delta_rule", None)
        if function is not None:
            return function, module
        tried.append(path)
    raise RuntimeError(
        "no torch_chunk_gated_delta_rule found in " + ", ".join(tried) + "; cannot verify fla"
    )


def gdn_bindings(module) -> list[str]:
    """Module-level names the model resolves when it calls the gated delta rule.

    ``torch_``-prefixed names are included deliberately. transformers 5.x no longer imports ``fla``
    at module level; it decorates its own ``torch_chunk_gated_delta_rule`` with
    ``use_kernel_func_from_hub_with_fallback``, which picks the kernel at call time. The model calls
    the decorated global by name, so swapping that name is still how you get the reference
    implementation -- but skipping ``torch_`` (as this did) skipped the only binding there is and
    left the check reporting "no binding to swap" on every current release.
    """
    return [
        name
        for name, value in vars(module).items()
        if callable(value) and "gated_delta_rule" in name
    ]


@contextlib.contextmanager
def swapped(module, names: list[str], target):
    """Install ``target`` under every bindings name, and put them back afterwards."""
    originals = {name: getattr(module, name) for name in names}
    for name in names:
        setattr(module, name, target)
    try:
        yield
    finally:
        for name, original in originals.items():
            setattr(module, name, original)


def _cosine(left, right) -> float:
    torch = _torch()
    left = left.detach().flatten().float()
    right = right.detach().flatten().float()
    denominator = float(left.norm()) * float(right.norm())
    if denominator == 0.0:
        return 0.0
    return round(float(torch.dot(left, right)) / denominator, 4)


def check_gdn_ops(*, seq: int = 2048, tf32: bool = False, seed: int = 20261205) -> dict:
    """Op level: fla's kernel against the reference, in fp32, forward and backward.

    Cheap enough to run both ways. The suspected trigger in #1598 is TF32 in the fused triangular
    solve, so the caller tries TF32 on and off; if only one of those is wrong, that is a workaround
    worth more than the verdict.
    """
    torch = require_cuda()
    device = torch.device("cuda:0")
    previous_tf32 = torch.backends.cuda.matmul.allow_tf32
    torch.backends.cuda.matmul.allow_tf32 = tf32

    try:
        from fla.ops.gated_delta_rule import (  # noqa: PLC0415
            chunk_gated_delta_rule as fla_rule,
        )

        reference, module = reference_gdn()

        generator = torch.Generator(device=device).manual_seed(seed)
        # Qwen3.5-4B's own shape: 16 key heads against 32 value heads, 128-wide keys and values.
        shapes = {
            "q": (1, seq, 16, 128),
            "k": (1, seq, 16, 128),
            "v": (1, seq, 32, 128),
            "g": (1, seq, 32),
            "beta": (1, seq, 32),
        }
        base = {
            name: torch.randn(shape, generator=generator, device=device, dtype=torch.float32)
            for name, shape in shapes.items()
        }
        base["g"] = torch.nn.functional.logsigmoid(base["g"])

        def run(function) -> dict[str, Any]:
            inputs = {name: tensor.clone().requires_grad_(True) for name, tensor in base.items()}
            out = function(
                q=inputs["q"],
                k=inputs["k"],
                v=inputs["v"],
                g=inputs["g"],
                beta=inputs["beta"],
                scale=0.08838834764831845,
                head_first=False,
            )
            output = out[0] if isinstance(out, tuple) else out
            weights = torch.linspace(-1.0, 1.0, output.numel(), device=device)
            (output.float().reshape(-1) * weights).sum().backward()
            return {
                "output": output.detach().clone(),
                "grads": {name: tensor.grad.detach().clone() for name, tensor in inputs.items()},
            }

        names = gdn_bindings(module)
        if not names:
            raise RuntimeError(f"{module.__name__} exposes no gated-delta-rule binding to swap")
        fla_result = run(fla_rule)
        fla_again = run(fla_rule)
        with swapped(module, names, reference):
            reference_result = run(reference)
        return {
            "reference_module": module.__name__,
            "bindings": names,
            "tf32": bool(tf32),
            "seq": seq,
            "output_cosine": _cosine(fla_result["output"], reference_result["output"]),
            "grad_cosine": {
                name: _cosine(fla_result["grads"][name], reference_result["grads"][name])
                for name in shapes
            },
            "repeat_cosine": {
                name: _cosine(fla_result["grads"][name], fla_again["grads"][name])
                for name in shapes
            },
        }
    finally:
        torch.backends.cuda.matmul.allow_tf32 = previous_tf32


def check_gdn_gradients(
    *,
    base: str,
    rows_path: Path,
    max_length: int = 4096,
    scored: int = 512,
) -> dict:
    """Model level: does a real 4B model's layer-0 gradient survive a bf16 Gated Delta Net?

    4B in fp32 is 16 GB, so the fp32 anchor #1598 used cannot be loaded on a 16 GB card. The anchor
    here is transformers' own PyTorch path in bf16, which #1598 measured at 0.995 against fp32
    truth: good enough to convict a kernel that sits at zero, and reported as such.
    """
    torch = require_cuda()
    from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: PLC0415

    from partcraft.training import build_examples  # noqa: PLC0415

    # Cheap checks first. Tokenising the corpus takes minutes and this raised only afterwards, so
    # every invocation paid it before discovering the same thing.
    reference, module = reference_gdn()
    names = gdn_bindings(module)
    if not names:
        raise RuntimeError(f"{module.__name__} exposes no gated-delta-rule binding to swap")

    tokenizer = AutoTokenizer.from_pretrained(base, trust_remote_code=True)
    rows = load_rows(rows_path)
    examples, _dropped = build_examples(
        tokenizer, rows, max_length=max_length, enable_thinking=True
    )
    if not examples:
        raise RuntimeError(f"{rows_path} has no row that fits {max_length} tokens")
    example = max(examples, key=lambda item: item.tokens)
    from fla.ops.gated_delta_rule import (  # noqa: PLC0415
        chunk_gated_delta_rule as fla_rule,
    )

    model = AutoModelForCausalLM.from_pretrained(
        base, dtype=torch.bfloat16, device_map={"": 0}, trust_remote_code=True
    )
    model.eval()
    probes = _probe_weights(model)
    if not probes:
        raise RuntimeError("no probe weight matched; the layer names differ from #1598's")
    for _suffix, (_name, parameter) in probes.items():
        parameter.requires_grad_(True)

    ids = torch.tensor([example.input_ids[-max_length:]], dtype=torch.long, device="cuda:0")
    tail = min(scored, ids.shape[1] - 1)

    # The vocabulary is 248,320, so a full [1, 4096, vocab] logits tensor is 2.0 GiB in bf16 and
    # 4.0 GiB once cast to fp32 -- on top of 8 GiB of weights, on a card with 15. Only the scored
    # tail is needed, so the head is applied to the last few positions instead of all of them.
    backbone = getattr(model, "model", None)
    head = getattr(model, "lm_head", None)
    if backbone is None or head is None:
        raise TypeError(f"{type(model).__name__} exposes no .model/.lm_head to score the tail")

    def graded() -> tuple[dict[str, Any], float]:
        model.zero_grad(set_to_none=True)
        hidden = backbone(input_ids=ids).last_hidden_state[:, -tail - 1 :]
        logits = head(hidden).float()
        logprob = torch.nn.functional.log_softmax(logits[0, -tail - 1 : -1], dim=-1)
        chosen = logprob.gather(-1, ids[0, -tail:].unsqueeze(-1)).sum()
        chosen.backward()
        del logits
        return (
            {suffix: parameter.grad.detach().clone() for suffix, (_n, parameter) in probes.items()},
            round(float(chosen), 3),
        )

    with swapped(module, names, fla_rule):
        fla_first, fla_logprob = graded()
        fla_second, _ = graded()
    with swapped(module, names, reference):
        reference_grads, reference_logprob = graded()
    # The caller drops the reference to the model on return; freeing the block is enough here.
    torch.cuda.empty_cache()

    return {
        "bindings": names,
        "swap_effective": fla_logprob != reference_logprob,
        "tokens": example.tokens,
        "scored": tail,
        "logprob": {"fla": fla_logprob, "reference": reference_logprob},
        "scores": {
            suffix: {
                "cosine_vs_reference": _cosine(fla_first[suffix], reference_grads[suffix]),
                "repeat_cosine": _cosine(fla_first[suffix], fla_second[suffix]),
            }
            for suffix in probes
        },
    }


def _probe_weights(model) -> dict[str, Any]:
    found: dict[str, Any] = {}
    for name, parameter in model.named_parameters():
        for suffix in PROBE_SUFFIXES:
            if name.endswith(suffix):
                found[suffix] = (name, parameter)
    return found


def _padded_batch(example, length: int, pad_id: int, device) -> dict[str, Any]:
    """One row stretched to exactly ``length`` so the peak VRAM is the worst case, not the median.

    The corpus median is 1,856 tokens; a smoke run on that reports a figure for a budget nobody
    trains at. Padding to the budget is the only way the VRAM number answers "does max_length fit".
    """
    torch = _torch()
    ids = list(example.input_ids[:length])
    labels = list(example.labels[:length])
    missing = length - len(ids)
    if missing > 0:
        ids += [pad_id] * missing
        labels += [-100] * missing
    return {
        "input_ids": torch.tensor([ids], dtype=torch.long, device=device),
        "labels": torch.tensor([labels], dtype=torch.long, device=device),
    }


def smoke_run(
    *,
    base: str,
    rows_path: Path,
    max_length: int,
    steps: int,
    loss_chunk: int,
    rank: int,
    device_index: int,
    offload: bool = False,
    park_checkpoints: bool = False,
    offload_min_mb: int = 8,
) -> dict[str, Any]:
    """A real 20-step QLoRA update at ``max_length``, shaped like training.

    4-bit NF4 base, ``all-linear`` LoRA, reentrant gradient checkpointing, chunked loss, and a real
    AdamW with its fp32 moments allocated. Drop any one of those and the peak VRAM is a fiction.
    """
    torch = require_cuda()
    from peft import LoraConfig, get_peft_model  # noqa: PLC0415
    from transformers import (  # noqa: PLC0415
        AutoModelForCausalLM,
        AutoTokenizer,
        BitsAndBytesConfig,
    )

    from partcraft.loss import chunked_lm_loss  # noqa: PLC0415
    from partcraft.offload import offload_activations, offload_checkpoints  # noqa: PLC0415
    from partcraft.training import build_examples  # noqa: PLC0415

    device = f"cuda:{device_index}"
    tokenizer = AutoTokenizer.from_pretrained(base, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    rows = load_rows(rows_path)
    examples, _dropped = build_examples(
        tokenizer, rows, max_length=max_length, enable_thinking=True
    )
    if not examples:
        return {
            "max_length": max_length,
            "status": "skip",
            "note": f"no row fits {max_length} tokens",
        }
    longest = max(examples, key=lambda item: item.tokens)

    quantisation = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats(device_index)
    model = AutoModelForCausalLM.from_pretrained(
        base,
        quantization_config=quantisation,
        device_map={"": device_index},
        trust_remote_code=True,
    )
    model = get_peft_model(
        model,
        LoraConfig(
            r=32,
            lora_alpha=64,
            lora_dropout=0.0,
            bias="none",
            task_type="CAUSAL_LM",
            target_modules="all-linear",
        ),
    )
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": True})
    # Without this the frozen embedding makes layer 0's input a leaf that never needs a gradient,
    # and reentrant checkpointing then discards the graph: loss.backward() raises or silently
    # produces none. train_lora.py does the same thing for the same reason.
    model.enable_input_require_grads()
    if park_checkpoints:
        offload_checkpoints(model, min_bytes=offload_min_mb * 1024**2)
    model.train()

    base_model = model.get_base_model()
    backbone = getattr(base_model, "model", None)
    head = getattr(base_model, "lm_head", None)
    if backbone is None or head is None:
        raise TypeError(
            f"{type(base_model).__name__} exposes no .model/.lm_head for the chunked loss"
        )

    trainable = [parameter for parameter in model.parameters() if parameter.requires_grad]
    optimizer = torch.optim.AdamW(trainable, lr=1e-4)
    batch = _padded_batch(longest, max_length, tokenizer.pad_token_id, device)

    started = time.perf_counter()
    first_step_seconds = None
    try:
        for _step in range(steps):
            step_started = time.perf_counter()
            with offload_activations(
                enabled=offload, min_bytes=offload_min_mb * 1024**2
            ) as moved:
                hidden = backbone(
                    input_ids=batch["input_ids"], use_cache=False
                ).last_hidden_state
            loss = chunked_lm_loss(hidden, head, batch["labels"], chunk=loss_chunk)
            loss.backward()
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
            del hidden, loss
            if first_step_seconds is None:
                first_step_seconds = round(time.perf_counter() - step_started, 3)
    except torch.cuda.OutOfMemoryError:
        peak = torch.cuda.max_memory_allocated(device_index) / 1024**3
        del model, optimizer
        torch.cuda.empty_cache()
        return {
            "max_length": max_length,
            "status": "oom",
            "offload": offload,
            "peak_gib": round(peak, 2),
            "note": "out of memory; this budget does not fit"
            + (" even with offload" if offload else ""),
        }
    elapsed = time.perf_counter() - started
    peak = torch.cuda.max_memory_allocated(device_index) / 1024**3
    reserved = torch.cuda.max_memory_reserved(device_index) / 1024**3
    tokens = steps * max_length
    del model, optimizer
    torch.cuda.empty_cache()
    return {
        "max_length": max_length,
        "status": "ok",
        "rank": rank,
        "offload": offload,
        "offloaded_gib": moved.gib if offload else 0.0,
        "steps": steps,
        "peak_gib": round(peak, 2),
        "reserved_gib": round(reserved, 2),
        "seconds": round(elapsed, 2),
        "first_step_seconds": first_step_seconds,
        "tokens_per_second": round(tokens / elapsed, 1) if elapsed > 0 else None,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="Qwen/Qwen3.5-4B", help="model id or local directory")
    parser.add_argument("--rows", type=Path, default=Path("data/sft/corpus-v2-clean.jsonl"))
    parser.add_argument("--lengths", default=DEFAULT_LENGTHS_TEXT, help="candidate max_lengths")
    parser.add_argument("--steps", type=int, default=20)
    parser.add_argument("--loss-chunk", type=int, default=256)
    parser.add_argument("--safe-length", type=int, default=16384)
    parser.add_argument("--expect-sm", default="8.6", help="required sm, or '' to accept any card")
    parser.add_argument("--json", type=Path, default=None, help="also write the report here")
    parser.add_argument("--skip-smoke", action="store_true", help="environment and parity only")
    parser.add_argument(
        "--skip-model-parity",
        action="store_true",
        help="skip the layer-0 model check (loads the 4B twice); the op check still runs",
    )
    parser.add_argument(
        "--offload",
        action="store_true",
        help="run every smoke step with activations on the host, to see how far that reaches",
    )
    parser.add_argument(
        "--park-checkpoints",
        action="store_true",
        help="park each checkpointed layer's input in host memory; this is what makes 32768 fit",
    )
    parser.add_argument(
        "--no-offload-retry",
        action="store_true",
        help="do not retry an out-of-memory length with offload; the control runs are kept",
    )
    parser.add_argument("--cpu", action="store_true", help="retention table only, no device")
    parser.add_argument(
        "--fla-fallback",
        choices=("fail", "reference"),
        default="fail",
        help="what a failed GDN parity check means: stop, or proceed on the slow correct path",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    lengths = parse_lengths(arguments.lengths)
    expect_sm = parse_sm(arguments.expect_sm)

    report: dict[str, Any] = {
        "base": arguments.base,
        "rows": str(arguments.rows),
        "lengths": lengths,
        "steps": arguments.steps,
        "fla_fallback": arguments.fla_fallback,
        "checks": [],
        "runs": [],
        "projections": [],
        "retention": [],
    }

    fla_version = installed_version("flash-linear-attention")
    status, detail = fla_verdict(fla_version)
    report["checks"].append({"name": "fla", "status": status, "detail": detail})

    if arguments.cpu:
        rows = load_rows(arguments.rows)
        report["retention"] = retention_table(
            _cpu_tokenizer(arguments.base), rows, lengths
        )
        print(render_table(report["checks"], [], report))
        _emit(report, arguments.json)
        return EXIT_OK

    try:
        report["checks"].extend(check_environment(expect_sm=expect_sm))
    except Exception as error:  # noqa: BLE001 - the point is to report, not to raise
        report["checks"].append({"name": "torch", "status": "fail", "detail": repr(error)})
        print(render_table(report["checks"], [], report))
        _emit(report, arguments.json)
        return EXIT_UNUSABLE

    if fla_version is not None:
        report["checks"].extend(_parity_checks(arguments, report))

    if not arguments.skip_smoke:
        device_index = int(os.environ.get("LOCAL_RANK", "0"))
        rank = int(os.environ.get("RANK", "0"))
        for length in lengths:
            print(f"smoke: max_length {length} ...", file=sys.stderr, flush=True)
            try:
                run = smoke_run(
                    base=arguments.base,
                    rows_path=arguments.rows,
                    max_length=length,
                    steps=arguments.steps,
                    loss_chunk=arguments.loss_chunk,
                    rank=rank,
                    device_index=device_index,
                    offload=arguments.offload,
                    park_checkpoints=arguments.park_checkpoints,
                )
            except Exception as error:  # noqa: BLE001 - one length failing is data
                run = {
                    "max_length": length,
                    "status": "error",
                    "note": f"{type(error).__name__}: {error}",
                }
                traceback.print_exc(file=sys.stderr)
            report["runs"].append(run)
            if needs_offload_retry(
                run, offload=arguments.offload, retry=not arguments.no_offload_retry
            ):
                print(
                    f"smoke: {length} ran out of memory; retrying with offload ...",
                    file=sys.stderr,
                    flush=True,
                )
                if torch_available():
                    _torch().cuda.empty_cache()
                try:
                    retry = smoke_run(
                        base=arguments.base,
                        rows_path=arguments.rows,
                        max_length=length,
                        steps=arguments.steps,
                        loss_chunk=arguments.loss_chunk,
                        rank=rank,
                        device_index=device_index,
                        offload=True,
                    park_checkpoints=True,
                    )
                    retry["note"] = (
                        f"offload after the plain run OOMed at {run['peak_gib']:.2f} GiB"
                    )
                    report["runs"].append(retry)
                    run = retry
                except Exception as error:  # noqa: BLE001 - the retry is a bonus, not the gate
                    traceback.print_exc(file=sys.stderr)
                    report["runs"].append(
                        {
                            "max_length": length,
                            "status": "error",
                            "offload": True,
                            "note": f"offload retry failed: {type(error).__name__}: {error}",
                        }
                    )
            # After an OOM the allocator keeps the block; a flush keeps the next length honest.
            if run["status"] != "ok" and torch_available():
                _torch().cuda.empty_cache()

    report["projections"] = _projections(report, arguments)
    code, summary = decide(
        report["checks"],
        report["runs"],
        fallback=arguments.fla_fallback,
        safe_length=arguments.safe_length,
    )
    report["verdict"] = {"exit_code": code, "summary": summary}

    print(render_table(report["checks"], report["runs"], report))
    print(f"\nVERDICT ({code}): {summary}")
    _emit(report, arguments.json)
    return code


def _parity_checks(arguments, report: dict) -> list[dict[str, str]]:
    """The GDN checks, collapsed to the lines the table shows."""
    checks: list[dict[str, str]] = []
    try:
        with_tf32 = check_gdn_ops(tf32=True)
        without_tf32 = check_gdn_ops(tf32=False)
        report["op_parity"] = {"tf32_on": with_tf32, "tf32_off": without_tf32}
        worst = min(
            min(with_tf32["grad_cosine"].values()), min(without_tf32["grad_cosine"].values())
        )
        repeats = min(
            min(with_tf32["repeat_cosine"].values()), min(without_tf32["repeat_cosine"].values())
        )
        healthy = worst >= PARITY_FLOOR and repeats >= REPEAT_FLOOR
        checks.append(
            {
                "name": "fla op parity",
                "status": "ok" if healthy else "fail",
                "detail": f"fp32 grad cosine vs reference {worst:.4f} "
                f"(floor {PARITY_FLOOR}), repeat {repeats:.4f} (floor {REPEAT_FLOOR})",
            }
        )
    except Exception as error:  # noqa: BLE001
        checks.append(
            {
                "name": "fla op parity",
                "status": "unverified",
                "detail": f"{type(error).__name__}: {error}",
            }
        )

    if arguments.skip_model_parity:
        checks.append(
            {
                "name": "fla grad parity",
                "status": "unverified",
                "detail": "skipped by --skip-model-parity; the layer-0 check did not run",
            }
        )
        return checks
    try:
        graded = check_gdn_gradients(base=arguments.base, rows_path=arguments.rows)
        report["grad_parity"] = graded
        layer0 = graded["scores"][PROBE_SUFFIXES[0]]
        healthy = (
            layer0["cosine_vs_reference"] >= PARITY_FLOOR
            and layer0["repeat_cosine"] >= REPEAT_FLOOR
            and graded["swap_effective"]
        )
        if not graded["swap_effective"]:
            status, note = "unverified", "the swap changed nothing; the check measured one path"
        else:
            status, note = ("ok" if healthy else "fail"), ""
        checks.append(
            {
                "name": "fla grad parity",
                "status": status,
                "detail": f"layer-0 bf16 cosine {layer0['cosine_vs_reference']:.4f} "
                f"(floor {PARITY_FLOOR}), repeat {layer0['repeat_cosine']:.4f}, "
                f"{graded['scored']} scored tokens over {graded['tokens']} {note}".strip(),
            }
        )
    except Exception as error:  # noqa: BLE001
        checks.append(
            {
                "name": "fla grad parity",
                "status": "unverified",
                "detail": f"{type(error).__name__}: {error}",
            }
        )
    return checks


def torch_available() -> bool:
    try:
        return _torch().cuda.is_available()
    except Exception:  # noqa: BLE001
        return False


def _cpu_tokenizer(base: str):
    from transformers import AutoTokenizer  # noqa: PLC0415

    return AutoTokenizer.from_pretrained(base, trust_remote_code=True)


def _projections(report: dict, arguments) -> list[dict]:
    """The best measured rate among the budgets that fit, projected at 1 and 2 cards."""
    ok = [run for run in report["runs"] if run.get("status") == "ok"]
    if not ok:
        return []
    best = max(ok, key=lambda run: run["tokens_per_second"] or 0)
    mean_tokens = _mean_tokens(arguments)
    return [
        project(mean_tokens=mean_tokens, tokens_per_second=best["tokens_per_second"], cards=1),
        project(mean_tokens=mean_tokens, tokens_per_second=best["tokens_per_second"], cards=2),
    ]


def _mean_tokens(arguments) -> float:
    """Mean kept tokens of the corpus, so the projection uses the data and not a placeholder."""
    try:
        rows = load_rows(arguments.rows)
        table = retention_table(
            _cpu_tokenizer(arguments.base), rows, [arguments.safe_length]
        )
        if table and table[0]["kept"]:
            return table[0]["tokens"] / table[0]["kept"]
    except Exception:  # noqa: BLE001
        pass
    return 0.0


def _emit(report: dict, path: Path | None) -> None:
    text = json.dumps(report, indent=2, default=str)
    print(text)
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
