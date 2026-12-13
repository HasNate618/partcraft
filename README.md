# PartCraft

[![CI](https://github.com/HasNate618/partcraft/actions/workflows/ci.yml/badge.svg)](https://github.com/HasNate618/partcraft/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
[![Model on Hugging Face](https://img.shields.io/badge/Hugging%20Face-Qwen3.5--4B--PartCraft%20(GGUF)-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/hasnate/qwen3.5-4b-partcraft-cad)
[![Dataset on Hugging Face](https://img.shields.io/badge/Hugging%20Face-Dataset%20(PartCraft%20v2)-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/datasets/hasnate/partcraft-cad)

**A 4B model that writes editable, 3D-printable CAD, judged by a geometry kernel and a slicer.**

![Three held-out prompts with their renders: a wall-mounted coat peg, an open desk box, and a round spacer for a 5 mm bolt](docs/assets/hero-v3.png)

PartCraft is an end-to-end fine-tuning project. I built the data pipeline, the
training code, the evaluation harness and the serving stack myself, then
measured the result on a frozen held-out bank. The repo covers QLoRA
fine-tuning, loss-mask debugging, a custom chunked loss, deterministic
evaluation with paired statistics, and GGUF deployment.

## Result (v2)

Fine-tuning `Qwen/Qwen3.5-4B` on curated agent-loop transcripts takes executable
CAD programs from 2.7% to 53.3% on 150 frozen held-out cases:

| arm | executes | print-ready (e2e) | geometry (e2e, scored cases only) |
|---|---:|---:|---:|
| Base `Qwen3.5-4B` (Q8_0) | 2.7% (4/150) | 2.7% (4/150) | 0.0% (0/146) |
| **PartCraft v2, epoch 2 (Q8_0)** | **53.3% (80/150)** | **48.3% (72/149)** | **10.1% (9/89)** |
| Teacher reference (DeepSeek V4.1 Flash) | 88.0% (132/150) | 85.1% (126/148) | 37.5% (18/48) |

Settings for the student arms: agent loop with `build`/`edit` tools, thinking
on, temperature 0.6, top_p 0.95, top_k 20, presence_penalty 0.0, at most 4 tool
calls, one attempt. Tuned vs base on execution: +50.7 points, 79 wins / 3
losses, exact McNemar p = 3.8e-20, paired-bootstrap 95% CI [+42.0, +59.3]
points. Weights are on the Hub as GGUF:
[`hasnate/qwen3.5-4b-partcraft-cad`](https://huggingface.co/hasnate/qwen3.5-4b-partcraft-cad).
Training and eval data are on the Hub as a dataset:
[`hasnate/partcraft-cad`](https://huggingface.co/datasets/hasnate/partcraft-cad).

The failure profile moved instead of just shrinking:

| failure (`code@stage`) | base | tuned |
|---|---:|---:|
| `api_hallucination@execute` (invented CadQuery API) | 85 | 5 |
| `contract_violation@execute` (called CadQuery wrongly) | 36 | 11 |
| `invalid_solid@measure` (ran, but zero/multi/non-watertight solid) | 5 | 32 |
| `kernel_exception@execute` | 4 | 20 |

Base fails before the geometry starts, mostly by passing a `Workplane` object
where a work-plane name belongs. The tuned model gets the API right and fails
later, on solid validity. Fixing invalid solids is the open problem this result
points at.

Two caveats on reading the table. Geometry is scored only where a case carries
dimensional checks: 19 of 71 dimensioned cases for the tuned arm, none of the
casual ones, so that column rests on small denominators by construction.
Execution and print-ready cover the full bank and are the claims to quote. Full
numbers, per-style rates and token usage are in
[`docs/reviews/partcraft-v2-full-record.md`](docs/reviews/partcraft-v2-full-record.md).

## How judging works

A language model describing a bracket is not a bracket, so the verdict is
mechanical at every step:

1. The model submits a CadQuery program through the `build` tool. Programs are
   one fenced Python block assigning a single solid to `result`.
2. The program runs in a fresh subprocess with a scrubbed environment, a
   temporary working directory and resource limits. The subprocess boundary is
   an accident guard, not a hardened sandbox for adversarial code.
3. OpenCascade measures the solid: bounding box, volume, watertightness, hole
   inventory, wall checks.
4. The STL is sliced with a pinned PrusaSlicer profile. A part whose thin wall
   vanishes in G-code fails here.
5. Every run writes a receipt tying the render to its measurement JSON by
   SHA-256, which is what the hero image above is showing.

Inside the loop the model sees the kernel verdict after each `build` and can
repair with `edit`. Training data uses the same loop, so evaluation matches the
training format exactly.

## How the model was trained

```
request ──► teacher or spec ──► curated transcript ──► QLoRA SFT ──► merged GGUF ──► eval arm
                                      │
                                      ▼
          CadQuery program ─► subprocess executor ─► OCCT measure ─► slice ─► receipt
```

Each accepted training program passed the same funnel that scores the eval.
There is no scraped CAD code in the corpus. Requests come from a deterministic
sampler and from teacher models, and every row carries provenance.

The v2 run:

| | |
|---|---|
| Base | `Qwen/Qwen3.5-4B`, text-only merge (vision tower excluded) |
| Corpus | `corpus-v2-clean`, 2,578 rows, 6,641 training targets, sha256-pinned manifest |
| Context | 24,576 tokens. Rows over budget are dropped whole, never truncated (2,204 kept, 17.17M trained tokens) |
| Method | LoRA r=32, alpha=64, all-linear, on a 4-bit backbone, 2 epochs, 276 steps |
| Hardware | Rented 2x A16 (16 GB), 28.3 h for the epoch-2 train |
| Export | Merged bf16 to GGUF (llama.cpp, `--no-mtp`, verified 32 blocks), Q8_0 and Q4_K_M |

Three pieces of the training code carried most of the risk, and each had a bug
that the loss curve did not reveal:

- The loss mask. `partcraft/training.py` builds labels from chat-template
  rendering, and on 73 rows it originally trained on the neighbouring turn (in
  4 cases, the user's next question) because tool-result runs collapse into one
  rendered turn. The fix maps messages to rendered turns explicitly and refuses
  to guess when placement fails.
- Corpus cleaning. Aborted assistant turns had accumulated roughly 63% of corpus
  bytes at 0% of supervision. The cleaner drops trailing messages and most
  aborted pairs, keeps a deterministic 15% sample so recovery behaviour stays
  in context, and gates on every training target surviving byte-identical.
- Chunked loss. The 248,320-token vocabulary makes a full fp32 logits tensor
  ruinous at long context, so `partcraft/loss.py` recomputes one chunk at a
  time in backward. Three bf16 dtype bugs lived in that code path, including
  one that only CI could not see because torch sits behind an extra.

A stage-2 run (on-policy rejection sampling from the epoch-2 model, 430 rows)
was also trained and evaluated. It scored 44.0% execution on the same bank with
a different serving setup on the rental box, so the delta is confounded with
the harness and I do not claim it as a regression or a gain. Details in the
full record linked above.

This builds on a v1 run (647 transcripts, 4,096-token context, single-shot
format) that reached 58.7% executable on 235 cases from a 6.0% base. That run
shipped with a mask shift and head truncation; both were found by re-deriving
the trained spans through the real tokenizer, then fixed. Write-up:
[`docs/research/finetune-run-1.md`](docs/research/finetune-run-1.md).

## Serve the model

The GGUF files are on the Hub ([link above](https://huggingface.co/hasnate/qwen3.5-4b-partcraft-cad)).
The checkpoint is trained for the `build`/`edit` loop with thinking on, so it
needs a client that executes tool calls and returns kernel verdicts. The
dashboard below is that client.

```bash
llama-server -m qwen3.5-4b-partcraft-cad-Q8_0.gguf \
  -ngl 99 -c 49152 --jinja --parallel 2 \
  --host 127.0.0.1 --port 8080
```

Q8_0 (4.48 GB) is the quantisation behind the results table. Q4_K_M (2.74 GB)
ships alongside it and was not scored on the 150-case bank.

## Quickstart

The harness runs on CPU. Training dependencies sit behind an extra so the
pinned CAD environment does not install torch on every test run.

```sh
nix develop
uv sync --python 3.12
make test        # fast lane
make test-all    # fast + slow (each slow test pays a subprocess and slicer toll)
make lint
```

CadQuery's OpenCascade wheel needs OpenGL/X11 libraries that `nix-ld` alone
does not supply. The repository shell provides them. `flake.lock` pins Nixpkgs
and PrusaSlicer, `uv.lock` pins Python.

Run one program through the whole funnel:

```sh
nix develop -c uv run python - <<'PY'
from pathlib import Path
from partcraft.pipeline import run_program

program = "```python\nimport cadquery as cq\nresult = cq.Workplane('XY').box(40, 25, 4)\n```\n"
result = run_program(program, prompt="make a plate", results_dir=Path("results"))
print(result["execution"].measurement["bbox_mm"])
print(result["print_verdict"]["print_ready"])
print(result["path"])
PY
```

## Reproduce the benchmark

What is checked in is the evidence that does not need a GPU to verify: the
frozen banks under `data/cases/` (v3 bank: 218 cases, frozen 150 and 50 subsets,
generated disjoint from the corpus by prompt text and token similarity), the
corpus manifest pinning the training data by sha256, and each arm's settings in
`results/arms/*/arm.json`.

With a served model:

```sh
# generate an arm on the frozen 150-case bank, agent loop on
python scripts/run_arm.py --cases data/cases/eval-v3/cases-150.jsonl \
  --name tuned-q8 --endpoint http://127.0.0.1:8080/v1 --model partcraft \
  --agent-loop --temperature 0.6 --top-p 0.95 --top-k 20 --presence-penalty 0.0

# compare arms, with n and intervals on every row
python scripts/compare_arms.py --baseline base-q8 tuned-q8
```

`compare_arms.py` prints end-to-end and conditional rates side by side on
purpose. A rate measured on 11 cases is not the same claim as one measured on
150, and printing them identically is how a benchmark misleads without lying.

## Local dashboard

A local web surface around the harness: type a request, watch the agent loop,
see the measured render and print verdict. It drives the model through the same
`agent_loop` contract used in training and eval. API keys stay in memory and
are never written to disk. Keep it on localhost; generated CadQuery runs
through the bounded subprocess executor described above.

```sh
nix develop -c uv run uvicorn partcraft.web.app:create_app --factory --host 127.0.0.1 --port 8000
```

## Where things live

| path | what it is |
|---|---|
| `partcraft/` | executor, measurement, DfAM checks, slicing, receipts, agent loop, training mask/loss, curation |
| `data/cases/eval-v3/` | frozen v3 bank (218 cases) and the 150/50 subsets used for scoring |
| `data/sft/corpus-v2-clean.manifest.json` | sha256 pin and counts for the v2 training corpus |
| `docs/reviews/partcraft-v2-full-record.md` | compiled v2 record: data, training path, evals, costs, incidents |
| `docs/runbooks/train-on-rental.md` | how to run the fine-tune on rented GPUs, with the measured memory ceiling |
| `docs/research/finetune-run-1.md` | the first measured fine-tune, its defects, and its fixes |
| `scripts/export_gguf.py` | bf16 to GGUF plus quants, verifying the dump instead of trusting the converter |
| `results/arms/*/arm.json` | endpoint, model and decoding settings behind each checked-in arm |

## Honest limits

- Execution is the headline result. Geometry grading on the v3 bank covers a
  minority of dimensioned cases only, and I report denominators everywhere
  rather than a single clean percentage.
- One printer profile. Print-ready means it slices under a pinned PrusaSlicer
  profile on a 250 x 210 x 210 mm bed, not that anyone printed the part.
- One connected solid per request. Assemblies get refused.
- 24,576 tokens was a hardware ceiling on a 16 GB card, not a design choice.
  The base model accepts 262,144, but quality beyond the fine-tuned length is
  unmeasured.
- Text-only checkpoint. There are no vision weights in this release and image
  inputs are not evaluated.
- Training used rented hardware and teacher APIs. Identified rental cost for
  the v2 runs was about $37, and the corpus cost is tracked in the full record.

## License

Code is [Apache-2.0](LICENSE). Corpus files under `data/` are model-generated
output collected through third-party teacher APIs and are kept for
reproducibility and research use; they are not relicensed by this repository.
Weights on the Hub are Apache-2.0, derived from `Qwen/Qwen3.5-4B`.
