# PartCraft

[![CI](https://github.com/HasNate618/partcraft/actions/workflows/ci.yml/badge.svg)](https://github.com/HasNate618/partcraft/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

**A 4B model that writes editable, 3D-printable CAD — judged by a geometry kernel and a slicer,
not by a human reading the code.**

![Four generated parts, each rendered from four views with kernel-measured dimensions and a
SHA-256 label tying the render to the measurement JSON it came from](docs/assets/hero.png)

Every render above is produced by `partcraft`: the CadQuery program was executed in OpenCascade,
measured, checked against design-for-additive-manufacturing rules, exported, and sliced with a
pinned PrusaSlicer profile. The numbers on the card are measured from the solid, not written by a
model.

## The result

Fine-tuning `Qwen/Qwen3.5-4B` on 647 curated transcripts takes it from **6.0% to 58.7% executable**
on 235 frozen evaluation cases, scored by the same kernel that judged the training data:

| metric | base `Qwen3.5-4B` | tuned `sft-r32` | delta | 95% CI | W / L | McNemar *p* |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| executes (all 235 cases) | 6.0% (14/235) | **58.7% (138/235)** | **+52.8 pts** | [+46.4, +59.1] | 125 / 1 | < 0.0001 |
| geometry pass (paired, *n*=11) | 72.7% (8/11) | 100% (11/11) | +27.3 pts | [0, +54.5] | 3 / 0 | 0.25 |
| print-ready (paired, *n*=12) | 83.3% (10/12) | 83.3% (10/12) | 0 | — | 0 / 0 | 1.0 |

Read the first row. The lower two are **conditional on execution** — the paired comparison can only
score cases where both arms produced something the kernel could judge, so they rest on 11 and 12
cases. The base model's 72.7% is the survivor rate of a 6% filter, not evidence that it is good at
geometry. The honest claim is the narrow one: *a 4B model goes from almost never producing a
runnable CAD program to doing it more than half the time.*

The failure profile changed shape, not just size:

| failure (code, stage) | base | tuned |
| --- | ---: | ---: |
| `contract_violation` at `execute` — called CadQuery wrongly | 122 | 37 |
| `api_hallucination` — invented an argument | 49 | 8 |
| `contract_violation` at `contract` — no code block at all | 35 | 2 |
| `kernel_exception` | 11 | 23 |
| `invalid_solid` | 2 | 26 |
| `syntax_error` | 2 | 1 |

The base model fails before it starts: `cq.Workplane([0, 0, 0])` is not a valid work plane, and it
writes that 122 times. The tuned model gets the API right and fails later, building solids that turn
out invalid. That is a different problem, and it is what the next training run attacks.

Full write-up, method and every caveat: [`docs/research/finetune-run-1.md`](docs/research/finetune-run-1.md).

> **Status:** the table above is **SFT v1** — 647 transcripts at a 2,048-token budget. Run 1
> shipped with two training defects, a six-token mask shift on the 59 multi-turn rows and head
> truncation that amputated the system prompt on ~82 of 647 rows. Both are fixed, along with
> three more found afterwards in the mask and the chunked loss. The v2 corpus is 2,578 rows and
> 37.6M tokens, and the v2 fine-tune is training now at the longest context that fits a 16 GB
> card — 24,576 tokens, which keeps 85.5% of rows and 17.2M supervised tokens. The table above
> will be regenerated, not hand-edited, when it lands — v1 numbers stay here until then because
> they are what has actually been measured.

## Why a kernel and a slicer

A language model describing a bracket is not a bracket. This project makes the verdict mechanical:

1. **The contract is executable.** The model emits exactly one fenced `python` block that assigns a
   single connected solid to `result`. Prose, multiple blocks, and `show_object` calls are rejected
   before anything runs.
2. **Execution is isolated.** The program runs in a fresh subprocess with a scrubbed environment, a
   temporary working directory, and wall-clock/CPU/memory limits, speaking a JSON-only protocol.
3. **Measurement comes from the solid.** Bounding box, volume, hole inventory, cavity probes and
   wall thickness come out of OpenCascade, not out of the model's description.
4. **Printability comes from a slicer.** The exported STL is sliced with a pinned profile and
   `partcraft-default.ini`; wall too thin, or a feature that vanishes in G-code, fails there.
5. **The receipt ties it together.** Every run writes a receipt whose label SHA-256 matches the
   measurement JSON, which is what makes the renders above evidence instead of decoration.

Isolation here prevents accidents. It is **not** a hardened sandbox for adversarial code; do not
run untrusted programs from strangers through it.

## How the data and the model fit in

```
request ──► teacher or spec ──► curated transcript ──► SFT (QLoRA) ──► arm
                                      │
                                      ▼
 CadQuery program ─► subprocess executor ─► OCCT measure ─► DfAM ─► STL ─► PrusaSlicer ─► receipt
```

Repairs also yield preference pairs — the program that failed, the program that fixed it, and the
verdict that separates them — which is what a DPO or verifier-driven stage would consume. That stage
is **not built**: [`partcraft/pairs.py`](partcraft/pairs.py) prepares the data and stops there.

The corpus is not scraped code. Run 1 used 647 transcripts where each assistant turn was accepted
only because the program it emitted passed the same funnel that scores the eval, across three tiers
(194 / 264 / 189), including 59 two-turn revisions and 50 repair transcripts where the model is
handed the kernel's traceback and has to fix its own part. Requests come from a deterministic
sampler and from teacher models, and every row carries its provenance.

The v2 corpus rebuilds that idea at 2,578 rows and 37.6M tokens in total, of which 17.2M are
supervised at the 24,576-token context this hardware allows. Two things changed.
Cleaning removed the bytes that were never trained on — aborted assistant turns whose reasoning ran
to 40-60k characters, 63% of the corpus by size and 0% by supervision — while keeping 15% of the
aborted-turn pairs so the "ran out of space, continue" recovery stays in the data as context.
And the loss mask was rebuilt: it had been training, on 73 rows, either the wrong turn or the user's
next question. The corpus is generated rather than tracked;
`data/sft/corpus-v2-clean.manifest.json` pins its sha256 and counts, which ties a run to its data
better than a file that has to be regenerated anyway. See [`docs/design.md`](docs/design.md) for the
full design and [`docs/revised-plan.md`](docs/revised-plan.md) for the curation plan.

## Quickstart

The harness runs on CPU. Training lives behind an extra so the pinned CAD environment does not pay
three gigabytes of torch on every test run.

```sh
nix develop
uv sync --python 3.12
make test       # ~1,096 fast tests; the 186 slow ones each pay a subprocess + slicer toll
make test-all   # everything, including the slow lane
make lint
```

CadQuery's PyPI OpenCascade wheel needs OpenGL/X11 libraries that `nix-ld` alone does not supply;
the repository shell provides them without touching system configuration. `flake.lock` pins Nixpkgs
and PrusaSlicer; `uv.lock` pins Python.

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

The subprocess boundary, the eight CadQuery rules in the system prompt, and the receipt schema are
documented in [`docs/design.md`](docs/design.md).

## Reproduce the benchmark

Weights and per-run renders are gitignored (GitHub rejects files over 100 MB and they are
reproducible from the corpus plus a GPU hour). What is checked in is the evidence that does not need
a GPU to verify:

- `data/cases/` — the frozen v1 eval bank, 235 cases across three suites
- `data/cases/eval-v2/` — the v2 bank, 363 cases in five slices, verified disjoint from the v2
  corpus by prompt text rather than by id (ids prove nothing: corpus rows carry reworded prompts)
- `data/manifests/corpus-vault.jsonl` — the v1 curated corpus, one row per accepted transcript
- `results/arms/*/arm.json` — the endpoint and model id behind each checked-in arm; the arm runner
  writes the decoding settings into the same file when it generates one
- `results/summary.md` — phase-0 harness evidence, regenerated by `make evidence`

With a served model and a GPU box:

```sh
# generate a new arm on the frozen bank
python scripts/run_arm.py --cases data/cases/eval*.jsonl \
  --name sft-v2-qwen35-4b --endpoint http://127.0.0.1:8000/v1 --model qwen3.5-4b-partcraft

# compare it against the baseline, with n on every row
python scripts/compare_arms.py --baseline base-qwen35-4b sft-v2-qwen35-4b
```

`compare_arms.py` prints end-to-end and conditional rates side by side on purpose. A conditional
rate measured on eleven cases is not the same claim as one measured on 235, and printing them
identically is how a benchmark lies without lying.

## Run the fine-tune locally

The merged weights were trained on the v1 corpus and were removed from the Hub
(`hasnate/partcraft-qwen35-4b`) along with it; the GGUF numbers below were measured on that build.
Convert merged bf16 to GGUF and serve with llama.cpp; no GPU is required to serve, but a small one
helps.

```bash
llama-server -m partcraft-cad-q4_k_m.gguf -ngl 99 -c 32768 -np 1 --jinja \
  -a qwen3.5-4b-cad --host 127.0.0.1 --port 11434
```

Measured on an RTX 4060 Laptop (8 GB): Q8_0 4.48 GB at 41.1 tok/s, Q4_K_M 2.71 GB at 47.9 tok/s,
both at 32k context. The model declares 262,144 tokens of context; 64k fits that card, 128k does not.
Conversion needs two non-obvious fixes (split SSM tensors, forced `no_mtp`) — see
[`docs/research/local-serving.md`](docs/research/local-serving.md).

## The local dashboard

A local-only web surface around the harness: type a request, watch the repair loop, see the
measured render and the print verdict.

```sh
nix develop -c uv run uvicorn partcraft.web.app:create_app --factory --host 127.0.0.1 --port 8000
```

It expects an OpenAI-compatible model server (`PARTCRAFT_MODEL_BASE_URL`, default
`http://127.0.0.1:11434/v1`), and settings can be changed in the sidebar without a restart. The API
key stays in memory and is never returned or written to disk. Generated CadQuery still runs through
the bounded subprocess executor, so do not expose this service on a public interface.

The dashboard drives the CAD model through the same harness it was trained on
(`partcraft/agent_loop.py`): the canonical `CAD_SYSTEM_PROMPT`, `build`/`edit` tool calls, the
kernel census returned as tool observations. Thinking settings are left to the server/model
default — the app does not force them either way. Chat therefore goes straight from
brief to build; if you want an interviewing layer, point `PARTCRAFT_CHAT_MODEL_BASE_URL` /
`PARTCRAFT_CHAT_MODEL` at a separate general chat model — the fine-tuned CAD model is never asked
to interview (spec I6).

## Where things live

| path | what it is |
| --- | --- |
| `partcraft/` | executor, measurement, DfAM checks, slicing, receipts, sampler, curation, training and comparison code |
| `data/cases/` | frozen evaluation bank (235) and dev splits |
| `data/manifests/` | curated corpus and request manifests |
| `docs/design.md` | the full design: contract, safety boundary, measurement schema, phases |
| `docs/revised-plan.md` | the curation and training plan, including the four-tier verification stack |
| `docs/runbooks/train-on-rental.md` | how to run the fine-tune on rented GPUs, with the measured memory ceiling and what each flag buys |
| `scripts/export_gguf.py` | bf16 to GGUF plus quants, verifying the dump instead of trusting the converter |
| `docs/research/finetune-run-1.md` | the first measured fine-tune, its defects, and its costs |
| `docs/research/3d-coder-training-survey.md` | survey of published CAD-code systems and what they actually measured |
| `results/teacher-pilot/renders/` | measured renders from the teacher pilot, each with its label SHA |

## Honest limits

- **Execution is the headline; geometry and print-readiness are conditional and weakly powered.**
  With *n* = 11 and 12 the intervals are wide, and they are reported that way.
- **No real photographs.** Every image in the project is composed from our own geometry; transfer
  to photographs is not measured and is not claimed.
- **The sandbox isolates accidents, not adversaries.** It is a subprocess with limits, not a
  container or a VM.
- **One base model at one size.** The result is about Qwen3.5-4B on this harness; it is not evidence
  that fine-tuning scales, and the cloud teacher's ceiling is reported separately.
- **The corpus cost $88.68 in teacher API spend.** Cheap GPU hours do not make the data free.
- **24,576 tokens is a hardware ceiling, not a choice.** On a 16 GB A16 that is the longest context
  that trains; 32,768 OOMs in the backward pass even with checkpointed inputs parked on the host.
  The model's own window is 262,144, so it accepts longer inputs — it was simply never fine-tuned
  there, and quality beyond 24,576 is unmeasured rather than claimed.

## License and data provenance

Code is [Apache-2.0](LICENSE). The corpus under `data/` is model-generated output collected through
third-party teacher APIs, kept here for reproducibility and research use; it is not relicensed by
this repository. Weights are not distributed in this repository.
