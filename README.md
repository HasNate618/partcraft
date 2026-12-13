# PartCraft

[![CI](https://github.com/HasNate618/partcraft/actions/workflows/ci.yml/badge.svg)](https://github.com/HasNate618/partcraft/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Model on Hugging Face](https://img.shields.io/badge/Hugging%20Face-Qwen3.5--4B--PartCraft%20(GGUF%20%2B%20LoRA)-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/hasnate/qwen3.5-4b-partcraft-cad)
[![Dataset on Hugging Face](https://img.shields.io/badge/Hugging%20Face-Dataset%20(PartCraft%20v2)-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/datasets/hasnate/partcraft-cad)

**A 4B model fine-tuned to write CadQuery in a build/edit agent loop:
2.7% → 53.3% executable CAD on 150 frozen held-out cases, judged by a
geometry kernel and a slicer, not by a model.**

![Three held-out prompts with their renders: a wall-mounted coat peg, an open desk box, and a round spacer for a 5 mm bolt](docs/assets/hero-v3.png)

CadQuery builds CAD models as Python code on the OpenCascade kernel. A
program either executes into a real, measurable solid or fails, and the
solid can be checked mechanically (dimensions, watertightness, wall
thickness, slicing to G-code). That judgeability is the design bet: training
data, eval verdicts and headline numbers all come from the same mechanical
funnel, not from a model grading another model.

I built all of it: the data pipeline that curated the corpus, the training
code (including the loss mask and a custom chunked cross-entropy), the
evaluation harness with its kernel and slicer judges, and the serving stack
behind the dashboard. The model is one output of that work; the harness is
the other, and it is what makes the number checkable.

## Results

Eval-v3 bank, 150 frozen held-out cases (79 casual / 71 dimensioned), Q8_0,
agent loop, thinking on, 4 tool calls max, one attempt:

| arm | executes | print-ready (e2e) | geometry (e2e, scored cases only) |
|---|---:|---:|---:|
| Base `Qwen3.5-4B` | 2.7% (4/150) | 2.7% (4/150) | 0.0% (0/146) |
| **PartCraft v2, epoch 2** | **53.3% (80/150)** | **48.3% (72/149)** | **10.1% (9/89)** |
| Teacher (DeepSeek V4.1 Flash) | 88.0% (132/150) | 85.1% (126/148) | 37.5% (18/48) |

Tuned vs base on execution: +50.7 points, 79 wins / 3 losses, McNemar
p = 3.8e-20.

![Stacked bars of the 150 held-out cases per arm: the base model executes 4 and mostly fails by
inventing or misusing the CadQuery API; epoch 2 executes 80 and its remaining failures are mostly
invalid solids](docs/assets/failures.png)

The failure profile moved too: base mostly invents CadQuery API (96 cases)
or misuses it; the tuned model mostly gets the API right and now fails on
solid validity (32 cases: zero, multiple or non-watertight solids).
Geometry is scored only on the 19 dimensioned cases that carry
checks, so execution and print-ready are the claims to quote. Details:
[`docs/reviews/partcraft-v2-full-record.md`](docs/reviews/partcraft-v2-full-record.md).

Weights: [`hasnate/qwen3.5-4b-partcraft-cad`](https://huggingface.co/hasnate/qwen3.5-4b-partcraft-cad),
including the epoch-2 LoRA adapter under `adapter/` for anyone who wants to
merge it back onto the base (the repo's `--merge-only` path does this).
Data: [`hasnate/partcraft-cad`](https://huggingface.co/datasets/hasnate/partcraft-cad).

## Design

The model works in a two-tool loop (`partcraft/agent_loop.py`): `build`
submits a complete program assigning one watertight solid to `result`;
`edit` replaces one exact passage of the harness-held program and rebuilds.
**The model decides what to try; the harness holds the program and owns
acceptance**, because the model cannot see a slice failure or a thin wall.
After each build it gets a verdict-first observation (PASS/FAIL, bbox,
volume, validity, watertightness, measured walls) and can repair. Training
uses the identical loop, so eval matches the training format. One
asymmetry: the live-loop verdict is kernel + DfAM only, while training rows
and final scoring also include the slicer.

Judging is mechanical: the program runs in a bounded subprocess, OpenCascade
measures the solid, checks are compared where a case carries them, and the
STL is sliced with a pinned PrusaSlicer profile (print-ready = slicer exit
0, G-code produced, DfAM pass, no hard warnings). Every run writes a
SHA-256 receipt tying render to measurement.

The bank is frozen and sha256-pinned, generated disjoint from the corpus,
and never curated. Each arm is one attempt per case with settings recorded
in `results/arms/<name>/arm.json`; sampling flags go in the request body
only when set, after an early bug where settings were recorded but never
sent. Comparisons are paired (McNemar, paired bootstrap), and
`compare_arms.py` prints e2e and conditional rates side by side: a rate on
11 cases is not a claim on 150.

## Dataset curation

No scraped CAD code. A teacher model works the same agent loop on sampled
requests; every trace is executed and funnel-judged, and only turns that
produced gate-accepted parts become training targets. Corpus quality
therefore does not depend on trusting the teacher. Auditing the records
caught two labelling bugs, both fixed before v2: failures recorded as
successes, and refusals recorded as successes.

The shipped corpus (`corpus-v2-clean`) is 2,578 rows / 6,641 targets,
sha256-pinned. Cleaning (`scripts/clean_corpus.py`) drops trailing
messages, strips reasoning from non-target turns, and removes most aborted
turn + nudge-retry pairs (they had reached ~63% of corpus bytes at 0%
supervision), keeping a deterministic 15% hash sample so post-truncation
recovery stays in context. A byte-identity gate refuses to write unless
every training target survives dict-identical: cleaning may change context
and indices, never a target. By character count the trained content is
about 86% teacher reasoning, 8% code, 5% prose.

## Training

```
request ──► teacher ──► curated transcript ──► QLoRA SFT ──► merged GGUF ──► eval arm
```

| | |
|---|---|
| Base | `Qwen/Qwen3.5-4B`, text-only merge |
| Corpus | `corpus-v2-clean`, 2,578 rows, 24,576 context (over-budget rows dropped whole, never truncated: 2,204 kept) |
| Method | LoRA r=32, alpha=64, all-linear, 4-bit backbone, 2 epochs, 276 steps |
| Hardware | Rented 2x A16 (16 GB), 28.3 h |
| Export | GGUF Q8_0 / Q4_K_M via llama.cpp `--no-mtp`, dump verified (32 blocks); LoRA adapter published alongside (`adapter/` on the Hub) |

Three silent-bug stories, because each shaped the code:

- **Mask.** Labels come from chat-template spans (`partcraft/training.py`).
  Qwen3.5's template collapses tool runs into one rendered turn; before the
  explicit message-to-turn map, 73 rows hit the bug and 4 silently trained
  on the user's next question. Now placement failures refuse, and spans are
  verified through the real tokenizer.
- **Loss.** The 248k vocabulary makes full logits ruinous at long context,
  so `partcraft/loss.py` projects only labelled positions and recomputes
  chunks in backward. Three bf16 bugs hid there, one invisible to fp32 CPU
  tests and one survived because CI never installed the `[train]` extra.
  A normalisation bug also logged a constant loss (8.383 on a true 1.05):
  uniformly wrong looks converged.
- **Merge.** Merging into the multimodal class matches no tensor keys and
  peft does not raise: the output is the base model under the adapter's
  name. The merge now defaults to text-only on CPU and refuses partial
  merges by counting changed tensors.

Activations are parked to pinned host memory when they exceed a size floor
(`partcraft/offload.py`); where a tensor lives changes, arithmetic does
not. That made 24,576 fit at 11.21 GiB peak. Epoch 3 was skipped: loss was
flat from epoch 1.23 to 1.96.

## Stage 2

On-policy rejection sampling: the epoch-2 model sampled 264 training
prompts ×4 (1,056 rollouts, 290 passes); best pass per prompt (155) plus
275 anchors re-cut at first PASS (430 rows) trained 2 further epochs,
chosen over DPO/GRPO because the existing DPO path is single-turn and GRPO
does not fit the budget. Result: 44.0% execution vs epoch 2's 53.3%
(p = 0.12, CI includes zero), run on the rental box while epoch 2 ran
locally with unrecorded server flags. Model and harness are confounded, so
epoch 2 stays the shipped artifact and stage 2 is recorded as
inconclusive, with possible mechanisms (narrow 430-row distribution,
winners adding no gradient on unsolved prompts) listed in the full record.

## Budget

Rented 2x A16 at $0.942/h: identified costs about $36.87 (residency lower
bound $40.03) inside a $60 frame. The 24,576 context was the 16 GB ceiling
(32,768 OOMs), costing 14.5% of rows. More compute would buy longer context
(49,152 retains 98.9%), a larger bank, and multi-seed arms; none of that is
claimed to change the headline.

## Honest limits

- Geometry covers 19/71 dimensioned cases for the tuned arm, no casual
  cases. Denominators are reported throughout.
- One pinned printer profile (250 x 210 x 210 mm bed); print-ready means
  it slices, not that anyone printed it.
- One connected solid per request; assemblies refused.
- Text-only checkpoint. The base model is vision-capable and its projector
  can be attached, but nothing here was trained or measured with images.
- One training run per arm, one attempt per case: run variance unmeasured.
- 24,576 tokens was a hardware ceiling, not a design choice.

Vision is an option rather than a rebuild: attaching the base `mmproj` next
to the GGUFs loads as a multimodal server with these text-only weights on
top. The untested idea that made it interesting is self-critique, since every
attempt already writes `part.png` and nothing consumes it. See the
[model card](MODEL_CARD.md#vision-is-available-but-unused) for what was and
was not measured there.

Builds on a v1 run (58.7% executable on 235 cases from a 6.0% base) that
shipped with a mask shift and head truncation, both found by re-deriving
trained spans through the real tokenizer:
[`docs/research/finetune-run-1.md`](docs/research/finetune-run-1.md).

## Run it

The checkpoint needs a client that runs `build`/`edit` and returns kernel
verdicts (the dashboard below; a bare chat client will not produce the
results above).

```bash
llama-server -m qwen3.5-4b-partcraft-cad-Q8_0.gguf \
  -ngl 99 -c 49152 --jinja --parallel 2 --host 127.0.0.1 --port 8080
```

Q8_0 (4.48 GB) is the measured quantisation; Q4_K_M (2.74 GB) ships
unscored on the 150-case bank.

```sh
nix develop && uv sync --python 3.12
make test        # fast lane
make test-all    # fast + slow (subprocess + slicer per slow test)
make lint
```

CadQuery's OCCT wheel needs OpenGL/X11 libraries; the repo shell provides
them (`flake.lock` pins Nixpkgs/PrusaSlicer, `uv.lock` pins Python). One
program through the whole funnel:

```sh
nix develop -c uv run python - <<'PY'
from pathlib import Path
from partcraft.pipeline import run_program

program = "```python\nimport cadquery as cq\nresult = cq.Workplane('XY').box(40, 25, 4)\n```\n"
result = run_program(program, prompt="make a plate", results_dir=Path("results"))
print(result["execution"].measurement["bbox_mm"], result["print_verdict"]["print_ready"])
PY
```

Dashboard (localhost only; keys stay in memory, never on disk):

```sh
nix develop -c uv run uvicorn partcraft.web.app:create_app --factory --host 127.0.0.1 --port 8000
```

## Reproduce

Checked in: frozen banks (`data/cases/eval-v3/`, 218 cases with frozen
150/50 subsets), the corpus sha256 manifest, and per-arm settings
(`results/arms/*/arm.json`). Hero image:
`uv run --with pillow python scripts/make_hero.py` given an arm's renders;
the failure chart above regenerates with `scripts/make_charts.py` from the
committed arm records.

```sh
python scripts/run_arm.py --cases data/cases/eval-v3/cases-150.jsonl \
  --name tuned-q8 --endpoint http://127.0.0.1:8080/v1 --model partcraft \
  --agent-loop --temperature 0.6 --top-p 0.95 --top-k 20 --presence-penalty 0.0
python scripts/compare_arms.py --baseline base-q8 tuned-q8
```

## Where things live

| path | what it is |
|---|---|
| `partcraft/` | executor, measurement, DfAM, slicing, receipts, agent loop, training mask/loss, curation |
| `data/cases/eval-v3/` | frozen v3 bank (218) and 150/50 scoring subsets |
| `data/sft/corpus-v2-clean.manifest.json` | corpus sha256 pin and counts |
| `docs/reviews/partcraft-v2-full-record.md` | full v2 record: data, training, evals, costs, incidents |
| `docs/runbooks/train-on-rental.md` | rented-GPU training runbook and memory ceiling |
| `docs/research/finetune-run-1.md` | first fine-tune, its defects and fixes |
| `scripts/export_gguf.py` / `scripts/make_hero.py` / `scripts/make_charts.py` | GGUF export with dump verification / hero regeneration / failure-chart regeneration |
| `results/arms/*/arm.json` | settings behind each checked-in arm |

## License

Code is [Apache-2.0](LICENSE). Corpus files under `data/` are
model-generated output collected through third-party teacher APIs, kept for
reproducibility and research; not relicensed by this repository. Hub
weights are Apache-2.0, derived from `Qwen/Qwen3.5-4B`.
