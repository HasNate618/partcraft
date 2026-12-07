# PartCraft

Generate and validate 3D-printable parts with AI. PartCraft is a deterministic harness for
generated CadQuery programs: the model writes editable CAD, while the kernel and slicer decide
whether its output is a valid solid and printable.

## Result, in one paragraph

A 4B model fine-tuned on 647 judged CAD transcripts goes from **6.0% to 62.1%** of requests producing
a program the kernel accepts, and from **3.9% to 37.7%** producing a part that also passes the
request's own geometry checks. Paired on a frozen 235-case bank: 135 wins, 3 losses, exact McNemar
p < 1e-35. The retry loop on its own changes nothing (6.0% → 6.8%, p = 0.83) — the loop is only worth
what the model can do with it. A preference-tuning stage on 166 pairs then moved nothing measurable
(execution −1.2 points, end-to-end geometry +1.3 points, both inside the interval).

The interesting part of this repository is not the delta. It is that four separate wiring defects
were found *after* the deltas had been written down — a temperature that was recorded but never sent,
a repair loop that stopped before repairing anything but a crash, unscored cases counted as failures,
and a refusal scored as a contract violation. Each is documented with the number it changed
([`docs/design.md` §8.28](docs/design.md), [`docs/research/finetune-run-1.md`](docs/research/finetune-run-1.md)).
A deterministic judge removes disagreement about what the answer is, not about whether the pipeline
measured it.

On the rebuilt 363-case bank the same arms read: base 4.5% execution, SFT 54.0% / 28.6% / 36.5%,
SFT+DPO 53.1% / 26.2% / 37.4%, and SFT with a working repair loop **61.4% / 36.5% / 46.2%** — repair
adds +7.4 points of execution and +9.7 of print-readiness on top of single-shot SFT, and 29 of 163
first-attempt failures were fixed by a later attempt. The parametric slice is the uncomfortable
number: 77% of exact specifications execute and 30% satisfy every assertion.

Full writeup: [`docs/research/benchmark-v2.md`](docs/research/benchmark-v2.md). Model card:
[`MODEL_CARD.md`](MODEL_CARD.md). Dataset card: [`DATASET_CARD.md`](DATASET_CARD.md).

## Run the fine-tune locally

The merged weights are on the Hub (`hasnate/partcraft-qwen35-4b`). Convert them to GGUF and serve
with llama.cpp; no GPU is required to serve, but a small one helps.

```bash
llama-server -m partcraft-cad-q4_k_m.gguf -ngl 99 -c 32768 -np 1 --jinja \
  -a qwen3.5-4b-cad --host 127.0.0.1 --port 11434
```

Measured on an RTX 4060 Laptop (8 GB): Q8_0 4.48 GB at 41.1 tok/s, Q4_K_M 2.71 GB at 47.9 tok/s,
both at 32k context. The model declares 262,144 tokens of context; 64k fits that card, 128k does not.
Conversion needs two non-obvious fixes (split SSM tensors, forced `no_mtp`) — see
[`docs/research/local-serving.md`](docs/research/local-serving.md).

Then run the dashboard against it:

```bash
uvicorn partcraft.web.app:create_app --factory --port 8000
```

It expects the model at `127.0.0.1:11434/v1` under the name `qwen3.5-4b-cad`, and produces the
generated program, a rendered SVG, STEP/STL artifacts and a slicer verdict per run.

## The harness

Phase 0 is complete: 20 checked-in parts execute, measure, render, and slice print-ready; bad and
unprintable fixtures are rejected; receipts and evidence tables are reproducible. See
[`results/summary.md`](results/summary.md).

See [`docs/design.md`](docs/design.md) for the full design and
[`docs/plan-phase0.md`](docs/plan-phase0.md) for the implementation plan.

## Develop on NixOS

CadQuery's PyPI OpenCascade wheel needs OpenGL/X11 libraries that `nix-ld` alone does not supply.
The repository shell provides them without changing system configuration:

```sh
nix develop
uv sync --python 3.12
make test      # fast lane, ~75 s
make test-all  # everything, ~4 min
make lint
```

`make test` runs 701 tests and skips the `slow` mark: those 183 tests each pay a fixed
external-process price, because `execute` starts a fresh interpreter that imports CadQuery/OCP
(~1.3 s per call, by design — untrusted programs never share a process) and the print judge runs a
real PrusaSlicer. They are not slow logic; they are a fixed toll. `make test-all` includes them.

`flake.lock` pins Nixpkgs and PrusaSlicer 2.9.6; `uv.lock` pins Python dependencies.
`nix-shell shell.nix` resolves Nixpkgs through this repository's pinned flake lock, so the
convenience wrapper uses the same versions as `nix develop`.

## Run the complete harness

`run_program` is the stable interface later model backends will call. It enforces the
model output contract (exactly one fenced Python block, no surrounding prose), executes the CAD,
measures it, runs DfAM checks, exports STL, renders measured labels, slices with the pinned
profile, and writes a receipt. Raw Python is accepted only when a trusted fixture explicitly
passes `model_output=False`:

```sh
nix develop -c uv run python - <<'PY'
from pathlib import Path
from partcraft.pipeline import run_program

program = (
    "```python\n"
    "import cadquery as cq\n"
    "result = cq.Workplane('XY').box(40, 25, 4)\n"
    "```\n"
)
result = run_program(program, prompt="make a plate", results_dir=Path("results"))
print(result["execution"].measurement["bbox_mm"])
print(result["print_verdict"]["print_ready"])
print(result["path"])
PY
```

Regenerate the checked-in evidence tables with `make evidence`. Reproduce the 20-fixture
phase-0 run with `nix develop -c uv run python -m partcraft.phase0`.

The subprocess has a scrubbed environment, a temporary working directory, wall-clock/CPU/memory
limits, and a JSON-only protocol. It isolates accidents; it is **not** a hardened sandbox for
adversarial code.

## Phase-1 offline spec API

`sample_specs` produces deterministic typed specs, `verbalize` renders them as natural-language
requests, and `as_generator` adapts a provider-neutral backend to the `run_program` callback
interface. For example, inspect sampled requests and wire the checked-in servo fixture as a local
callback:

```sh
nix develop -c uv run python - <<'PY'
from pathlib import Path

from partcraft.backends import CallbackBackend, as_generator
from partcraft.sampler import sample_specs
from partcraft.verbalizer import verbalize

specs = sample_specs(4, seed=7)
for spec in specs:
    print(verbalize(spec))

program = Path("tests/fixtures/good/servo_mount.py").read_text()
generate = as_generator(
    CallbackBackend("servo-fixture", lambda prompt, feedback: program)
)
PY
```

This path is entirely offline: no provider is called, no network or provider SDK is involved, and
specs are not compiled into CadQuery. The callback above is a trusted fixture source, so its raw
Python must be run with `model_output=False`. Frozen evaluation sets/scoring and baseline runs
remain later phase-1 work.

## Run the local CAD dashboard

The dashboard is a local-only web surface around the existing harness. Start the API and
open `http://127.0.0.1:8000`:

```sh
nix develop -c uv run uvicorn partcraft.web.app:create_app \
  --factory --host 127.0.0.1 --port 8000
```

The backend expects an OpenAI-compatible model server. Defaults:

- `PARTCRAFT_MODEL_BASE_URL=http://127.0.0.1:11434/v1`
- `PARTCRAFT_MODEL=qwen3.5-4b-cad`
- `PARTCRAFT_MODEL_LABEL=Qwen3.5 4B CAD`
- `PARTCRAFT_MODEL_API_KEY` (optional; kept in memory only)
- `PARTCRAFT_RESULTS_DIR=results`
- `PARTCRAFT_MAX_ATTEMPTS=3`
- `PARTCRAFT_MAX_CONCURRENT_RUNS=1`
- `PARTCRAFT_MODEL_TIMEOUT_SECONDS=180`

Generated CadQuery still runs through the bounded subprocess executor. That boundary isolates
accidents; it is not a hardened sandbox for adversarial code. Do not expose this service on a
public interface.

Use **Model settings** at the bottom of the sidebar to change the endpoint, optional API key,
or model without restarting. The model selector reads the provider's `/models` response and
still accepts a manually entered model ID. Endpoint and model persist in
`<PARTCRAFT_RESULTS_DIR>/dashboard-settings.json`; the API key stays in memory and is never
returned by the API or written to disk. Settings changes are rejected while a run is active.

Run the deterministic browser smoke test without a real model:

```sh
bash scripts/smoke-live-dashboard.sh
```
