# The first fine-tune, measured

Run date: 2026-12-06. This is the run that answers the project's headline question for the first
time with evidence: does SFT on 647 curated transcripts change what a 4B model can do at CAD, and by
how much?

Short answer: **execution goes from 6.0% to 58.7% on 235 frozen cases, 125 wins to 1 loss,
McNemar p < 0.0001.** The model does not merely do the same thing slightly better; it stops failing
at the API and starts failing in geometry.

## The result

Judged on the deployment with the same kernel (CadQuery 2.8.0 / OCCT) and the same slicer
(PrusaSlicer 2.7.2, `partcraft-default.ini`) that judged the training corpus.

| metric | base `Qwen/Qwen3.5-4B` | tuned `sft-r32` | delta | 95% CI | wins | losses | McNemar p |
| --- | --- | --- | --- | --- | --- | --- | --- |
| executes | 6.0% (14/235) | 58.7% (138/235) | +52.8 pts | [+46.4, +59.1] | 125 | 1 | < 0.0001 |
| geometry pass | 72.7% (8/11) | 100% (11/11) | +27.3 pts | [0, +54.5] | 3 | 0 | 0.25 |
| print-ready | 83.3% (10/12) | 83.3% (10/12) | 0 | — | 0 | 0 | 1.0 |

### The lower two rows are conditional, and must be quoted that way

`geometry pass` and `print-ready` are only defined for a program that executed, so the paired
comparison keeps only the cases where *both* arms produced something scorable: 11 and 12 cases
respectively. The base arm's 72.7% is the survivor rate of a 6% filter — it does not mean the base
model is good at geometry, it means the handful of programs it got past the API happened to be fine.

Quote the execution row. It is the one with a tight interval and 126 discordant pairs. The honest
statement is: *a 4B model goes from almost never producing a runnable CAD program to more than half
the time.*

### The failure profile changed shape, not just size

| failure (code, stage) | base | tuned |
| --- | --- | --- |
| `contract_violation` at `execute` (called CadQuery wrongly) | 122 | 37 |
| `api_hallucination` (invented an argument) | 49 | 8 |
| `contract_violation` at `contract` (no code block) | 35 | 2 |
| `kernel_exception` | 11 | 23 |
| `invalid_solid` | 2 | 26 |
| `syntax_error` | 2 | 1 |

The base model fails before it gets started: `cq.Workplane([0, 0, 0])` is not a valid work plane, and
it writes that 122 times. The fine-tuned model gets the API right and fails later — 26 programs build
a solid that turns out invalid, 23 hit a kernel exception. That is a different problem, and it is the
one the next run should attack.

## What was trained

- Base: `Qwen/Qwen3.5-4B` (hybrid attention + Gated DeltaNet, 32 layers, real `vocab_size` 248,320).
- QLoRA: nf4 double-quant, bf16 compute, r=32, alpha=64, `all-linear`, dropout 0.05.
- Data: 647 curated rows (`data/sft/corpus-vault.jsonl`), tiers 194/264/189, 59 two-turn, 50 repairs.
- 2 epochs, `max_length` 2048, batch 1, grad-accum 8, lr 1e-4, stock transformers cross-entropy.
- 162 steps, 2 h 13 min on one A16, final train loss **0.6418**.
- Adapter: `adapters/sft-r32` (248 MB safetensors + config + the model's chat template).

Serving used the adapter **merged into bf16** (`merge_and_unload`), not vLLM's LoRA path, because
`all-linear` on this model includes the Gated DeltaNet projections and vLLM's LoRA runner has
partial support for fused hybrid linear-attention modules.

## How the arms were generated

Generation happens where the GPU is; judging happens where the harness is. Both arms were generated
under **byte-identical settings**:

```
temperature 0.0, top_p 1.0, repetition_penalty 1.05
max_tokens 16384, chat_template_kwargs {"enable_thinking": false}
system prompt = partcraft.teacher.SYSTEM (sha in the responses)
```

The repetition penalty is not cosmetic. With plain greedy decoding six requests sat at 96 tokens/s
with no queue — all of them looping, burning the whole 16k budget per case. The penalty is applied
identically to both arms, so it cannot favour either.

Answers were written verbatim to `base-eval.jsonl`, `tuned-eval.jsonl` (235 each) and to
`base-dev.jsonl`, `tuned-dev.jsonl` (72 each, generated and not needed for selection this run).

## Costs

| item | amount |
| --- | --- |
| 2×A16 training box ($0.94/h) | 2 h 13 min ≈ $2.10 |
| single A16 eval box ($0.471/h) | ≈ 2.6 h ≈ $1.22 |
| corpus (vault, billed earlier in the project) | $88.68 |

## Defects found and fixed during this run

1. **The mask was six tokens off on 59 rows.** Qwen3.5's template renders an assistant turn with a
   `<think` block only when a *later* user turn exists, so prefix rendering disagrees with the full
   rendering. `_turn_spans` now builds every span in the full rendering's coordinates, falls back to
   marker matching when prefixes are not prefixes, and raises rather than guessing. Test:
   `test_a_template_that_renders_earlier_turns_by_context_does_not_shift_the_mask`.
   This defect was present in the adapter evaluated here; it is the most likely cause of the 26
   invalid solids.
2. **Truncation amputated the system prompt.** Rows longer than the context are now dropped and
   counted, not cut.
3. **The denominator bug.** `compare.py` treated "not scoreable" as "failed", so spec-pass could
   never exceed 48/235. Unavailable is now distinct from failed, and sampled cases are scored by
   their own prompt checks.
4. **34 genuine format failures were hidden inside a code that also means "wrong API call".** The
   `stage` field separates them: `contract` (no code block) versus `execute` (called CadQuery
   wrongly). `compare.failure_breakdown` reports the pair so they cannot be flattened again.
5. **Orphaned vLLM engine held 11.98 GiB** after its parent was killed, so the next server start
   died with a CUDA OOM. `fuser -k /dev/nvidia*` now precedes every serve.

## Infrastructure facts worth not rediscovering

- **L40S cannot be deployed.** `POST /v2/instances` with `vcg-l40s-16c-180g-48vram` returns
  `"Cannot add instance plan is not available in the selected region"`, and `/v2/plans` reports
  `locations: []` for all three L40S variants. It is also $1122.91/mo, over our $1000 cap.
- Deployable under the cap: `vcg-a16-6c-60g-16vram` $344/mo ($0.471/h) and
  `vcg-a16-12c-120g-32vram` $688/mo ($0.942/h). A40 ($1250) and A100 ($1750) exist but are over it.
- **A rented A16 die is capped at 62.5 W** (measured 59.88 W draw, P0, 1627/1755 MHz under full
  load). A physical A16 is four 16 GB dies sharing ~250 W. This, not the model, is why generation
  runs at ~16 tokens/s per request.
- **`pkill -f "vllm serve"` kills the ssh session that runs it**, because the pattern matches its own
  command line. Use `pkill -f "vllm ser[v]e"`.

## Why the 4096 OOM was a loss problem, not a hardware problem

`Qwen/Qwen3.5-4B`'s real `vocab_size` is **248,320** (not 151,936, which is Qwen2.5's). Stock
Hugging Face cross-entropy materialises roughly `3 × batch × seq × vocab × 4 B`; at 4096 tokens that
is **≈ 12.2 GB**, which is why a 4-bit model with 4.3 GB of weights died at 12.9 GB allocated.

So 4096 never required two GPUs. It requires not materialising full-length fp32 logits. Published
Qwen3.5 measurements show 9.69 GB → **3.11 GB** with 8 loss chunks. This repo already contains a
chunked-loss trainer (`ChunkedLossTrainer`); it was bypassed after producing a suspicious constant
loss of 8.383, which further checking showed is a fault in that implementation, not in chunking —
the same chunked math matched the reference to six decimals in an isolated probe (9.912914 vs
9.912913). Fixing it is the gate to a 4096-context run.

## Artifacts

On the deployment (destroy pending): `/root/pc/{base,tuned}-{eval,dev}.jsonl`,
`/root/pc/results/arms/{base-qwen35-4b,sft-r32}/`, `/root/pc/results/arms/comparison.md`,
`/root/pc/models/sft-merged` (7.9 GB, recreatable from the adapter), `/root/{run_all,eval_all}.log`.

Local: `adapters/sft-r32/`, `results/train.log`, `scripts/replay_arm.py`,
`partcraft/compare.py`, `tests/test_compare.py`, `tests/test_training.py`.

## What would make the next number better

1. Retrain at 4096 with the corrected mask (the two known defects), one card, chunked loss.
2. Both arms must be regenerated if decoding changes at all; the settings block above is the
   contract.
3. Add `repair@3` as a separate arm — the harness already supports feedback loops, and the 26
   invalid solids are exactly what a repair turn is for.

## Retraction: the repair arm never ran at temperature 0 (2026-12-07)

The ladder published in `results/benchmark.md` compared a repair arm against single-shot arms and
reported that repair made print-readiness worse (34.0% → 30.2%). That comparison was not
controlled, and the finding is withdrawn.

`partcraft/arms.py::teacher_for` built a `TeacherConfig` without `temperature`, so it fell back to
the client default of **0.2** while every `arm.json` recorded `0.0`. Two consequences:

* The repair arms were sampled, not greedy. Their first-attempt success rate (135/235) differing
  from the single-shot arm it was compared against (146/235) is sampling, not an effect of
  repairing.
* Paired on the same 235 cases, `sft-v2` versus `tuned-repair3` on print-readiness is
  **80 vs 71, 29 wins / 38 losses, exact McNemar p = 0.328**. There is no effect to report at
  either direction, and the earlier "repair converts format failures into invalid solids"
  explanation was reading noise.

What survives the correction:

* The fine-tune is real: base 6.0% execution against 62.1%, 135 wins / 3 losses, p < 1e-35.
* The retry loop alone does nothing: 6.0% → 6.8%, 12 wins / 10 losses, p = 0.83.
* The repair loop, as it was written, could only repair a program that crashed. It stopped at
  `execution.ok`, so a part that ran but missed its dimensions, its shape checks or its print check
  was never retried. That is fixed; the next repair measurement has to be re-run, not re-read.

The lesson is the one the loss-path debugging already taught: a measured difference is not an
effect until the two arms differ in exactly one thing.
