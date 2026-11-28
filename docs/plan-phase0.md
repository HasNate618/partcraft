# Phase 0 implementation plan — the harness

Predecessor: `docs/design.md` §8.5 (phase table), §8.2 (contracts), §8.4.1 (metrics),
§8.8 (print judge), §8.17 (measurement carry-over), §8.18 (in-repo results).

Everything here is CPU-only and $0. No model runs in phase 0; the harness is built and gated
on hand-written fixtures. Phase 1 then points existing models at it unchanged.

**Status: phase 0 complete.** The executable gate passes, all 20 checked-in good fixtures have
persisted receipts under `results/runs/`, and `results/summary.md` reports 20/20 executed and
20/20 print-ready. That is a harness self-test, **not** a model result; no LLM has run yet.

## Why harness-first (one paragraph, then no more about it)

The harness is the product; models are swappable ingredients. Baseline arms 1–3 (base model,
prompted teacher, prompt+retrieval) run through the exact same executor, judges, and frozen eval
the fine-tuned student will face, so "does a stock model already do this?" gets answered before
any GPU money. If the student model changes mid-project (better release, or the Qwen3.5
gradient gate fails → Qwen3-4B fallback), the eval table gains a column and nothing is rewritten.

## Repo layout after phase 0

```
PartCraft/
  partcraft/
    executor.py      # run one CadQuery program, sandboxed, timed
    measure.py       # solid -> measurement JSON
    dfam.py          # measured wall/hole/bed checks
    errors.py        # 7 runtime classes + eval-only spec_mismatch
    retry.py        # kernel-error retry loop (typed feedback, max 3)
    print_judge.py  # pinned headless slicer -> print verdict JSON
    render.py       # labelled-dimension ortho view
    receipt.py      # run receipt + cross-request measurement carry-over
    pipeline.py     # execute -> judges -> artifacts -> receipt
    dump.py         # receipts -> deterministic evidence tables
    phase0.py       # reproduce the 20-fixture evidence run
    profiles/partcraft-default.ini
  tests/
    fixtures/
      good/         # 20 hand-written scripts, 5 per family
      bad/          # known-bad scripts, one per error class
      unprintable/  # 0.4 mm wall, oversized-for-bed, thin pin, small hole
  results/          # exists from day one (§8.18): every run dumps here
  docs/
```

## Work order

### M1 — repo bootstrap + executor

- `git init` (finally), `pyproject.toml` with `uv`, lock everything.
- `cadquery` pin: latest stable, recorded in lockfile. Note: OCP wheels bundle their own
  shared libraries; on NixOS they may need `nix-ld`. Spike task: get `import cadquery` working
  under the chosen dev environment, and write down whichever route works (uv in a `nix-ld`
  shell, or a small flake). This is a 30-minute detour that saves a day of confusion later.
  **Resolved:** `uv` + Python 3.12 works with repo-local `shell.nix`. The wheel still needs
  OpenGL/X11 libraries, so the shell adds their paths to `LD_LIBRARY_PATH`; no system config
  changed. Verified with CadQuery 2.8.0 / OCP 7.9.3.1.1 building a valid 10×20×30 mm solid.
- `executor.py`: run a program as a subprocess — temp `cwd`, scrubbed env, wall-clock timeout
  (60 s default), memory rlimit. Not a security boundary in v1: it runs our own and the
  teacher's code, not adversarial code. A note in the doc marks hardening (bwrap) as optional
  and out of the phase-0 gate.
- Output contract (§8.2): the program must produce a `show_object`-style result or export; we
  standardize on "the program must assign the final solid to a variable named `result`."
  Simple, checkable, and what the retry feedback can name.

### M2 — measurement JSON + error taxonomy

- `measure.py` takes the solid and emits: `solid_count`, `watertight`, `bbox_mm {x,y,z}`,
  `volume_mm3`, `face_count`, `cylinders [{center, axis, radius, depth}]`, and a grouped
  `holes` inventory. A cylinder is a *face* measurement; `hole_count` groups coaxial concave
  full-circle walls so one hole crossing two arms counts once. `center` is the midpoint of the
  measured axis segment, not an arbitrary surface parameter origin. Tolerances per §8.4.1:
  bbox ±max(0.5 mm, 1%), volume ±3%, hole dia ±0.1 mm, count exact, solids exactly 1,
  watertight exactly true.
- `errors.py` maps failures to seven runtime classes plus the eval-only class, in detection order:
  1. `contract_violation` — model output is not exactly one fenced `python` block with no
     prose outside it; no `result` binding; or an ordinary Python exception raised by model
     code outside CadQuery/OCP (the documented fallback that keeps API/kernel rates honest).
     `run_program` and `execute_with_retry` enforce the fence by default; raw fixture programs
     opt out with `model_output=False`.
  2. `syntax_error` / `import_error` — interpreter fails before any cq call
  3. `api_hallucination` — AttributeError/TypeError in a `cq`/`cadquery` expression, on a
     CadQuery/OCP receiver (including an aliased local), or inside CadQuery; classification uses
     the deepest model traceback frame and receiver/local types, not type alone
  4. `kernel_exception` — OCP exception class or traceback reaching OCP/OCCT
  5. `invalid_solid` — executes, but 0 solids, >1 solid, or not watertight
  6. `timeout` — wall clock
  7. `spec_mismatch` — eval-only, never produced by the runtime
  Order matters: one failure, one class, first match wins. The class string is part of the
  run receipt from day one.
- `retry.py`: on classes 2–6, re-prompt with typed feedback (`code`, `message`, `stage`,
  and the failing `program.py` line when available), max 3 attempts. Every attempt stores its
  generated program, feedback packet, and execution result. Naive retry (class name only) is
  also implemented — arms 5/6 of the eval need both, and the difference is one flag.

### M3 — STL export + print judge

- Export: the executor already has the solid; `result.val().exportStl(...)` at a fixed
  tolerance. STL is for the slicer only, never the product surface.
- `print_judge.py`: pinned PrusaSlicer 2.9.6 from nixpkgs, with a checked-in
  `partcraft/profiles/partcraft-default.ini` (0.4 mm nozzle, 1.75 mm PLA filament, 250×210×210 mm
  bed). Every verdict records the slicer version plus SHA-256 hashes of the profile, STL, and
  G-code. Headless CLI, isolated user-config directory, no ambient profiles.
- Verdict JSON: `fits_bed` (inside DfAM), `gcode_bytes` (via the hashed artifact),
  `extruded_volume_mm3`, `support_volume_mm3`, `print_ready`, print time, and verbatim warnings.
- **DfAM is the thin-feature check; volume ratio is not.** The original plan proposed
  "extruded volume <90% of CAD volume means dropped features." Real slices disproved it: a
  valid 40×25×4 mm plate at 15% infill extrudes 57.5% of CAD volume, while a 0.4 mm wall is
  rounded up to a 0.45 mm extrusion and reaches 385%. `dfam.py` instead casts inward rays from
  sampled face normals to measure local wall thickness and checks hole diameter separately.
  Defaults: wall ≥0.8 mm, hole ≥2.0 mm. This is sampled, deterministic evidence for prismatic
  parts, not a proof for arbitrary freeform geometry.
- **Support overhead** (§8.4.1): support extrusion volume ÷ part volume, parsed from the
  g-code by extrusion role. The parser handles absolute/relative E, retractions, G92 resets,
  and PrusaSlicer's prime-before-TYPE ordering. A 100% rectilinear verification profile keeps
  the slice expensive but deterministic; no volume threshold is used.

### M4 — labelled-dimension render

- Deterministic, CPU, no GPU renderer. First spike: CadQuery's built-in SVG exporter (hidden-
  line orthographic views — top + front + iso), then overlay the measurement JSON's values as
  text labels (bbox extents, hole diameters/positions) by post-processing the SVG. A render
  is "labelled" when every number in it comes from `measure.py`, never from the program's
  own variables — labels are measured facts, which is the whole §8.8 wording position.
- Fallback if SVG overlay proves ugly: `matplotlib` 3D from the STL with annotations. Pick
  whichever looks acceptable in half a day and pin it; do not iterate on aesthetics in phase 0.
  **Resolved:** CadQuery hidden-line SVG won. The output has Top/Front/Isometric panels and a
  measurement-only label list; a PNG visual check caught and fixed overlapping footer text and
  a grouped-hole center bug before completion.

### M5 — receipts, carry-over, results dump

- `receipt.py`: every run writes `results/runs/<id>/receipt.json` — schema version 2,
  prompt, attempt transcripts, error classes per attempt, retry mode/max attempts, measurement
  JSON, print verdict, render path, wall-clock times. Receipt JSON is tracked; bulky STL, G-code,
  and SVG artifacts are ignored. This is the §8.18 in-repo evidence habit, installed from the
  first run rather than retrofitted.
- **Cross-request carry-over** (§8.17): the receipt is stored in a small local run store keyed
  by run id; a follow-up request can pull a prior run's measurement JSON (e.g. the leaf's
  measured bore) into its prompt. Deliberately a file store, not a database — v1 is one user,
  one machine.
- `results/` dump script: a single `make evidence` (or `python -m partcraft.dump`) that
  regenerates the summary tables from receipts, so no table in the repo is ever hand-typed.
  **Resolved:** `pipeline.run_program` is the stable one-call interface. It writes STL, SVG,
  G-code, and `receipt.json` into `results/runs/<id>/`. `load_measurement` and
  `carryover_prompt` provide the leaf→pin path; `dump_evidence` writes `summary.json` and
  `summary.md`. Corrupt receipts — invalid JSON or invalid required structure — fail with a
  named path instead of silently changing a table. A worker killed by SIGABRT/SIGSEGV is
  reported as `kernel_exception`, with the configured memory limit in the message.

## The gate (from §8.5, made executable)

A pytest suite, runnable from a clean clone:

1. all 20 `fixtures/good/` scripts (5 per family: plate, block, l_bracket, u_bracket)
   execute, measure, and slice without error — **including one servo-mount-shaped u_bracket
   with holes on the base *and* both arms.** Hole-detection code that has only ever seen
   holes drilled straight down (axis along Z) can silently fail on arm holes drilled sideways
   (axis along X); `measure.py` must recover cylinders in multiple orientations and this
   fixture is what proves it;
2. every `fixtures/bad/` script is caught and correctly classified (one fixture per error
   class where constructible);
3. the retry loop improves at least one bad fixture to success (proves typed feedback is
   wired, not decorative);
4. `fixtures/unprintable/0.4mm_wall.py` is flagged by the measured DfAM wall check;
   an oversized fixture is rejected for bed fit;
5. a two-request sequence (leaf, then pin sized to the leaf's measured bore) succeeds via
   the carry-over store;
6. `make evidence` regenerates identical tables from the receipts (deterministic).

Passing that suite *is* the phase-0 exit. No GPU, no model, no teacher API has been touched.

**Verification commands:** `make test`, `make lint`, and
`nix develop -c uv run python -m partcraft.phase0`. The last command recreates the 20 persisted
fixture runs and regenerates the evidence tables.

## What phase 1 inherits untouched

The sampler, verbalizer, frozen eval set, and baselines are new code, but they only ever
talk to this harness through `pipeline.run_program(program, prompt, results_dir, metadata)`.
Model responses must be exactly one fenced Python block; the phase-0 fixture runner explicitly
passes `model_output=False` for its raw scripts. Baseline arms 1–3 point stock models at that
same call the LoRA will use later, which is what makes "test other models on the harness" a
configuration step instead of a porting job.
The one new piece of plumbing phase 1 needs is a `backends/` shim so the harness calls any
model through one interface (API teacher now, vLLM student later, llama.cpp GGUF at deployment
— matching the §8.4.2 tables).

**Deferred harness work:** orientation re-slicing, best-orientation selection, and the tipping /
footprint check are not part of phase 0. They must land before §8.4.1's “support overhead at the
best orientation” is reported; current support evidence is for the as-designed orientation only.

## Risks specific to phase 0

- OCP wheels on NixOS may fight the dynamic linker (nix-ld). Spike first (M1), don't discover
  mid-build.
- PrusaSlicer CLI output format is not a stable contract between versions — hence the
  checked-in profile, recorded version, and artifact hashes in every verdict.
- Hidden-line SVG export quality varies with shape complexity; if labels are unreadable on
  tier-2 shapes, take the matplotlib fallback and move on.
- Wall thickness is sampled along face normals; it can miss a sub-0.8 mm sliver that contains
  no sample. Keep the warning labelled "minimum measured wall," never "minimum wall."
