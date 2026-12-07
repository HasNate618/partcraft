---
license: apache-2.0
base_model: Qwen/Qwen3.5-4B
tags:
  - cad
  - cadquery
  - code-generation
  - lora
  - dpo
language:
  - en
---

# PartCraft — Qwen3.5-4B, fine-tuned to write CadQuery

A 4B model that turns a short, plain-English 3D-printing request into one runnable
[CadQuery](https://cadquery.readthedocs.io/) program, or declines when the request cannot be built as
a single printable solid.

This is a portfolio project about *honest measurement* as much as about CAD: every number below comes
from a frozen evaluation bank, a deterministic kernel-and-slicer judge, and paired statistics. The
harness bugs found along the way are documented alongside the results, because the corrections are
part of the result.

## What it does

Input: one request, e.g.

> I need a bracket that holds a 30 mm copper pipe. It should be about 45 x 38 x 20 mm overall. It
> should use a press fit. Keep in mind: no supports. I'll print it in PETG.

Output: exactly one fenced Python block whose last expression is a CadQuery `Workplane`, or a
one-paragraph refusal naming the contradiction. Nothing else.

## Training

| | |
| --- | --- |
| base | `Qwen/Qwen3.5-4B` |
| method | QLoRA (nf4, double quant), LoRA r=32, alpha=64, all-linear |
| rows | 644 (of 647; three dropped as longer than the context) |
| tokens | 969,725 total, 467,237 trained (assistant turns only) |
| context | 4096 |
| epochs | 3 trained, epoch 2 selected on a 72-case dev split |
| loss | chunked cross-entropy via a custom autograd function (peak 5.27 GiB at 4096) |
| hardware | one rented A16 (16 GB), ~2.5 h, ~$1.2 |

The data is 647 curated transcripts: a request, a program, the OCCT execution, the measured solid,
geometry assertions and a PrusaSlicer verdict. Buckets: 518 `prompt_verified` (the build answers the
prompt), 101 `spec_correct_unprintable` (the build is right and does not print), 28
`refused_correctly` (the model declined an impossible request and the refusal was verified).

A DPO stage then trained on 166 preference pairs (chosen: an answer that satisfies the kernel and the
checks; rejected: the one that does not) with r=16, alpha=32, beta=0.1, lr 5e-6, 2 epochs. It moved
nothing measurable on the bank — see results.

## Evaluation

Judging is deterministic and cheap: CadQuery/OCCT executes the program, assertions derived from the
request are checked against the measured solid, and PrusaSlicer says whether it prints. No model
judges another model.

Two banks, because the first one had a provenance defect worth publishing:

* **v1 (235 cases)** — 48 parametric specs with hard assertions, 12 hand-authored open-ended
  requests, 175 generated prompts that were frozen without ever being curated. Five of those 175
  requested a part smaller than the thing it had to cover. v1 is kept as an archive.
* **v2 (388 cases)** — the same 60, plus 185 regenerated prompts from a corrected sampler, 132 of
  those reworded into a human voice (only where a gate proved every quantity, size, material,
  mechanism and constraint survived), plus 11 declared-impossible requests scored on refusal
  accuracy instead of execution.

End-to-end rates count a program that never ran as a failure, and report the number of cases that
could not be scored at all rather than folding them in as failures.

### Results on v1 (n=235, paired against the base model)

| arm | executes | e2e geometry | e2e print-ready |
| --- | --- | --- | --- |
| base Qwen3.5-4B | 6.0% | 3.9% | 4.7% |
| base + repair@3 | 6.8% | — | — |
| SFT (epoch 2) | 62.1% | 37.7% | 38.8% |
| SFT + DPO | 60.9% | 39.0% | 40.0% |

SFT against base: 135 wins / 3 losses, exact McNemar p < 1e-35, bootstrap 95% CI on execution
[+49.4, +63.0] points. The retry loop on the base model alone: 6.0% → 6.8%, 12 wins / 10 losses,
p = 0.83 — the loop does nothing without a model that can use it.

DPO against SFT is level: execution −1.2 points, end-to-end geometry +1.3, print-ready +1.2, all
inside the interval. On this data, preference tuning did not buy anything that SFT had not.

### Results on v2 (n=352 answerable + 11 refusal cases)

| arm | executes | e2e geometry | e2e print-ready |
| --- | --- | --- | --- |
| base Qwen3.5-4B | 4.5% | 1.7% | 3.7% |
| SFT | 54.0% | 28.6% | 36.5% |
| SFT + DPO | 53.1% | 26.2% | 37.4% |
| SFT + repair@3 | 61.4% | 36.5% | 46.2% |

The bank is 48 exact specifications, 12 hand-authored requests, 171 sampler prompts and 121 of those
reworded into a human voice. The model does **better** on the reworded prompts (52.9% versus 48.0%
execution), so it is not memorising the training template. On the 48 exact specifications it executes
77% of requests and satisfies every assertion on 30% — closer to the truth than any coarse rate.

Refusals: both tuned arms refuse 6 of 11 impossible requests and never refuse a feasible one; the
base model refuses none and answers 10.5% of feasible requests with prose.

### What the failures look like

Base failures are almost entirely contract and API: 122 cases pass something that is not a workplane
to `Workplane`, 49 call methods that do not exist, 35 emit no code block. The fine-tune moves the
failures to the kernel and the printer: invalid solids and kernel exceptions. That is progress — the
model learned the language and now has to learn the geometry.

## Limitations, stated plainly

* **One connected solid only.** Assemblies, separate lids and true print-in-place articulation are
  out of scope by contract, and requests that need them are refused.
* **Coarse geometry grading outside the 48 parametric cases.** Open-ended cases are checked against
  bounding-box tolerances and archetype shape heuristics. A part can pass and still be a poor design.
* **No thinking.** The model is trained and served with thinking disabled, for interactive latency
  (~35 s per part on a 60 W A16 die). The base model was measured the same way, so the comparison is
  fair, but neither model is at its ceiling.
* **Two-turn revisions are trained but not yet benchmarked end-to-end.**
* **One printer profile.** Printability is PLA/PETG/TPU on a 250 x 210 x 210 mm bed, judged by
  PrusaSlicer and DfAM heuristics — not by printing the part.
* **Prompt distribution.** Most training prompts come from one template. 132 of the v2 prompts are
  reworded into a human voice precisely to test whether that matters.

## Files

* SFT adapter: `sft-v2-r32/`
* DPO adapter: `dpo-r16/`
* Merged bf16 weights: `sft-v2-bf16/`, `sft-dpo-bf16/`
* GGUF quantisations: not published yet. The model is served as bf16 in vLLM for every number
  above; a quantised build would need its own measurement rather than an assumption.

## Citation

Portfolio project; no paper. If you use the data or the harness, link the repository.
