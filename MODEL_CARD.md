---
license: apache-2.0
base_model: Qwen/Qwen3.5-4B
tags:
  - cad
  - cadquery
  - gguf
  - lora
  - tool-calling
  - agent-loop
language:
  - en
---

# PartCraft v2: Qwen3.5-4B fine-tuned to write CadQuery

Canonical model card: <https://huggingface.co/hasnate/qwen3.5-4b-partcraft-cad>.
This file is the in-repo copy kept in sync with the Hub card; the GitHub
[README](README.md) is the long-form write-up and
[`docs/reviews/partcraft-v2-full-record.md`](docs/reviews/partcraft-v2-full-record.md)
is the full record (data, training, evals, incidents, costs).

## What it does

Turns a plain-English 3D-printing request into a runnable CadQuery program
through a two-tool agent loop: `build(program)` submits a complete program
assigning one watertight solid to `result`, `edit(old, new)` replaces one
exact passage and rebuilds. The harness holds the program and owns
acceptance; after each build the model receives the kernel verdict
(measured bbox, volume, validity, watertightness, walls) and can repair.
It must call `build` before answering, so a finished answer is a program
that already ran.

## Results (eval-v3-150, Q8_0, agent loop, one attempt)

| arm | executes | print-ready (e2e) | geometry (e2e, scored only) |
|---|---:|---:|---:|
| Base Qwen3.5-4B | 2.7% (4/150) | 2.7% (4/150) | 0.0% (0/146) |
| **PartCraft v2 epoch 2** | **53.3% (80/150)** | **48.3% (72/149)** | **10.1% (9/89)** |
| Teacher (DeepSeek V4.1 Flash) | 88.0% (132/150) | 85.1% (126/148) | 37.5% (18/48) |

Tuned vs base on execution: +50.7 points, 79 wins / 3 losses, McNemar
p = 3.8e-20. Geometry is scored only where cases carry dimensional checks
(19 of 71 dimensioned cases for the tuned arm), so execution and
print-ready are the headline claims. A stage-2 RFT run scored 44.0% under
a different serving setup and is recorded as inconclusive in the full
record; the shipped weights are epoch 2.

## Training

| | |
|---|---|
| Base | `Qwen/Qwen3.5-4B`, text-only merge (no vision tower) |
| Method | QLoRA: LoRA r=32, alpha=64, all-linear, 4-bit backbone |
| Corpus | `corpus-v2-clean`: 2,578 rows, 6,641 training targets, sha256-pinned |
| Context | 24,576 (rows over budget dropped whole, never truncated) |
| Epochs | 2 (276 steps); epoch 3 deferred, loss already flat |
| Export | GGUF Q8_0 / Q4_K_M via llama.cpp `--no-mtp`, dump verified (32 blocks) |

The epoch-2 LoRA adapter is published in `adapter/` in the Hub repo for
anyone who wants to merge it back onto the base model.

## Limitations

One connected solid per request (assemblies refused). One pinned printer
profile: print-ready means it slices, not that anyone printed it.
Geometry grading covers a minority of cases (see above). Text-only
checkpoint: no vision weights, image inputs not evaluated. One training
run per arm and one attempt per case, so run-to-run variance is
unmeasured.
