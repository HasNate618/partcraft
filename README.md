# stark

A deterministic harness for generated CadQuery programs. The long-term goal is a small
fine-tuned model that writes editable CAD; the kernel and slicer decide whether its output is a
valid solid and printable.

The current milestone is the CPU-only harness. **Phase 0 is complete:** 20 checked-in parts
execute, measure, render, and slice print-ready; bad and unprintable fixtures are rejected;
receipts and evidence tables are reproducible. See [`results/summary.md`](results/summary.md).
No LLM has run yet — these are harness self-tests, not model results.

See [`docs/design.md`](docs/design.md) for the full design and
[`docs/plan-phase0.md`](docs/plan-phase0.md) for the implementation plan.

## Develop on NixOS

CadQuery's PyPI OpenCascade wheel needs OpenGL/X11 libraries that `nix-ld` alone does not supply.
The repository shell provides them without changing system configuration:

```sh
nix develop
uv sync --python 3.12
make test
make lint
```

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
from harness.pipeline import run_program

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
phase-0 run with `nix develop -c uv run python -m harness.phase0`.

The subprocess has a scrubbed environment, a temporary working directory, wall-clock/CPU/memory
limits, and a JSON-only protocol. It isolates accidents; it is **not** a hardened sandbox for
adversarial code.
