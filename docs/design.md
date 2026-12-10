# Text-to-CAD student model — design

Date: 2026-11-25
Revised: 2026-11-28 — freeform requests, vision as a core input, and a bounded self-review loop
Status: revised draft, pending re-review
Repo: `PartCraft`

---

## 1. Intent

Build a small local model that turns a described part into a real, editable CAD file, and
measure honestly how often it succeeds.

The point is portfolio material for an AI/ML role, and the domain is chosen because it has
**exact oracles**: the CAD kernel can tell you whether the output is a valid solid, and a slicer
can tell you whether it is printable. Those two judges own **fact**: every number the runtime
reports is measured by them, and neither is a language model. The model owns **intent**: it
decides whether the measured part matches what the transcript asked for, and may repair it. Its
verdict is labelled as a model judgement, recorded verbatim in the run receipt, and never
promoted into a reported measurement (§8.10, §8.20).

That split is the whole honesty argument, and it costs a second experiment: if a model sits in
the accept/repair path, the eval has to grade *the judge* — how often is its judgement right,
and would it say the same thing with the render withheld? A model in the loop whose accuracy is
unmeasured is a claim, not a control (§8.20).

At *eval* time the kernel goes further and checks output against reference numbers carried by
provenance: numbers the user typed or confirmed, never numbers the model invented (§8.20). The
project is about verifiable post-training — data curation, filtering, evals, failure
attribution — rather than demo polish.

Secondary intent: learn the parts of the ML stack that are hard to learn from tutorials —
mining failure traces, building an eval that discriminates, and refusing to claim things
the measurements do not support.

**End user.** Someone with no CAD experience who wants a usable part: described in plain
language, clarified by interview, delivered as editable code plus printable files with a
measured print verdict. Makerspace studies put novice print failure around 41%, a quarter of
it caused by the designer's own geometry choices; the interview plus two deterministic judges
are the intervention.

**Positioning (2026 frontier landscape).** Shipped CAD copilots are orchestration and
retrieval: Onshape's AI Advisor is documentation Q&A; PTC and SolidWorks ship docs guidance,
macro generation and model-aware edits; the strongest shipped text-to-CAD tool (Zoo) has
already abandoned prompt-to-geometry for LLM → editable code → kernel. Two benchmarks bracket
the frontier: GUI-driving agents score near zero (ComAct, 2026), and strict engineering briefs
defeat even GPT-5.5-class pipelines (zero strict passes, FEA-feedback, 2026). The niche left
open is not another assistant: a small, pinnable, offline-capable generator judged by an
independent kernel against an interviewed, perturbable reference — with honest failure
attribution no vendor chat exposes. That is this project.

## 2. What it is

The user experience is one freeform chat and one artifact.

**Runtime (five steps, no schema, no form, nothing the user fills in):**

1. **Chat.** The user describes the part in their own words, optionally with a photo of the
   object, a photo of a sketch, or measurements they took themselves. The same model asks
   clarifying questions in plain conversation and states any default it intends to use before
   building. The transcript *is* the prompt — the numbers the user gives are already in it.
   Provenance tags are assigned **offline**, when the transcript is graded (§8.20); the runtime
   never parses the conversation, and no tag reaches the CLI's report. The interview turns are
   **part of the fine-tune**, not a system prompt alone: the model learns what is worth asking
   for each kind of request, from transcripts that begin underspecified.
2. **Generation.** A LoRA-tuned `Qwen3.5-4B` receives that conversation and emits exactly one
   CadQuery Python program. The chat model asks for it by calling `build_part` (or `edit_part`
   for a change); the harness owns the call and the retry, so a greeting is never a build and a
   code block in a chat reply is never executed (§8.7).
3. **Execution, measurement, retry on kernel failure.** The program runs in a sandboxed
   subprocess under OpenCascade. The harness records validity, solid count, bounding box,
   volume, face/edge counts, and analytic cylinder radii/axes/centres — as JSON, not prose.
   Kernel, syntax, import, API, invalid-solid, and timeout failures retry with a typed error
   packet (≤3 attempts). A part that runs clean but is dimensionally wrong is not detected by the
   kernel — only the bounded review in step 5 can flag it, at model-grade accuracy (§8.10).
4. **Print check.** The solid is exported to STL/3MF and judged by a second deterministic
   oracle: a pinned headless slicer (PrusaSlicer CLI) plus DfAM checks derived from our own
   measurements. The verdict is JSON — print time, filament, support material, warnings. The
   student translates that JSON into plain language; it never originates a printability number.
5. **Self-review, bounded.** The same model — prompted, not separately trained in v1 — reads the
   **unlabelled** render and the measurement JSON against the transcript and returns one labelled
   verdict: `accept`, `repair`, or `unclear`. A repair is re-executed and must still pass the
   deterministic judges; a repair that breaks a part which previously passed is recorded as
   `repair-regression`. The verdict is stored in the receipt as a model judgement and is never
   rendered as a measured fact (§8.20). The reviewer is never shown the assertion set it is
   being graded against, and never shown a render with measured dimensions drawn on it.

**Offline (where the numbers live), not part of the runtime:** a data pipeline that turns sampled
specs and hand-authored requests into transcript-shaped examples and filters them with the
kernel, and a frozen eval set whose references come from two strata — hand-authored specs, which
no model wrote, and transcribed requests whose asserted numbers are tagged by provenance
(§8.20). Both own their reference numbers outright, so neither needs the runtime to extract
anything at request time.

The artifact ships as a runnable CLI plus a frozen eval plus a writeup; the beginner-facing
surface is §8.8. Weights are a component, not the product.

## 3. Goals

- **G1** A student that writes CadQuery for a narrow, explicitly parameterized family of
  prismatic parts, with validity and printability measured by deterministic judges.
- **G2** A harness where the CAD kernel and the slicer — not a language model — are the judges
  of record **for fact**; the model judges *intent*, labelled, logged and graded (§8.20).
- **G3** A reproducible data pipeline: sampled request specifications → a deterministic renderer
  that speaks the stored numbers → teacher generation → kernel filtering against those numbers →
  labelled buckets (gold, printable gold, repaired pair, valid-but-wrong, failed,
  spec-correct-unprintable, execution-only) → SFT, with the measurement JSON retained per sample.
  Numbers are mandatory here and exist by construction (§8.21).
- **G4** An eval that counts failures honestly, with every headline metric defined in §8.4.1:
  invalid, timed-out, and contract-violating outputs count as failures; single-shot and
  after-retry results are reported as separate numbers, never merged. Correctness is graded
  against hand-authored specs (the independent anchor) and against numbers the transcript states,
  tagged by provenance (§8.20).
- **G5** Reproducibility: pinned versions, seeds, dataset hashes, exact commands, and cost per
  accepted part.
- **G6** A beginner can go from a plain-language description to a printable part (STEP +
  STL/3MF + measured dimensions on a render + print verdict) without knowing CAD, and
  print-readiness is measured by a deterministic slicer, not claimed by the model.

## 4. Non-goals

- Fillets, chamfers, revolves, lofts, shells, threads, assemblies, and CAD *pattern features*.
  The kernel's reference-selection features are where small models collapse and where the
  published failures concentrate. Hole **arrays** (N identical holes with spacing) are in
  scope, emitted as repeated holes, not as a pattern feature.
- **A general parts library.** We ship one small, cited table of common hobby-hardware
  dimensions (§8.12), not a catalogue of designed components: no gears, bearings, enclosures,
  or downloaded models. Anything outside the table is answered by asking the user to measure.
- GD&T, tolerance/fit classes (H7 bores), datum schemes, manufacturability guarantees.
- A tool-calling agent that drives its own loop. That is a second project; see §8.7.
- **A hidden spec asserted at runtime.** The runtime never parses the conversation into answers
  it then checks. The user's stated numbers are checked offline for the eval, and at request time
  only through the model's labelled review and the user's own eyes on a measured render (§8.10).
- AI-generated gcode and AI-authored slicer profiles. The slicer is a deterministic judge; the
  best published result that lets an LLM touch profiles (AutoSlice, 2026) needed pinned
  profiles, schema validation, and hardware-specific print validation to work at all. Our model
  explains the slicer's verdict; it never writes toolpaths or settings.
- **Assemblies with mates.** Multi-part requests are in v1 and decompose into sequential
  single-part jobs (§8.17), but the project does not model relative orientation between parts,
  emit an assembly file, or verify that two parts mate. Fit is carried by measured numbers only.
- In-process print monitoring or print rescue. A real category (LLM-3D Print, 2025) but it needs
  instrumented hardware; wrong size for this project.
- **A separate adapter per role.** One adapter trains the generator and the interview turns
  inside the same transcripts; a reviewer adapter is a later, gated decision (§8.3, §8.20).
- Reinforcement learning at scale. GRPO is recorded as infeasible at this budget (§6.4). A
  3-step smoke test is allowed and must be labelled as a toy.
- Commercial licensing. The available data is non-commercial; the weights inherit that.

## 5. Anti-goals

Things that would make this a failure even if it technically runs:

- Headline metric is IoU/Chamfer against one reference mesh. Multiple valid feature trees
  produce the same solid; a single-reference similarity score is not the goal.
- Discarding non-executing generations from the metric. This is the most common way published
  numbers flatter themselves and it is the first thing a strong interviewer probes.
- A vision-language model as judge of **fact**. Measured VLM render critique is ~64–68%
  accurate with 19–27% "Unclear", so the model may judge *intent* — labelled, logged, and graded
  — but never a number the report presents as measured (§8.20).
- A demo that dies without a paid API key.
- A fine-tune reported without a prompted baseline on the same frozen set.
- Claiming RL gains from a run that cannot complete one epoch.
- The model inventing a printability number. Print time, filament, and support cost come from
  the slicer or from nowhere.
- Claiming runtime correctness the runtime does not check. The CLI must not print "verified"
  or "matches your request" for anything beyond validity and printability.

## 6. Constraints

### 6.1 Compute

One rented NVIDIA A16: **15 GB usable VRAM, sm_86 (Ampere GA107), 6 vCPU, 60 GB RAM, 350 GB
disk**, $0.471/GPU-hr. A $100 budget is therefore **~212 GPU-hours**, wall-clock single-GPU.

No NVLink, but with a single GPU that is irrelevant. No FP8 (needs ≥8.9); BF16 is native.

### 6.2 Budget shape

Planned split, from measured/extrapolated transfer throughput (~300–700 tok/s at 2k tokens, and
noticeably less at 4k with images — the SFT setting; §8.3):

| Item | GPU-hours | Cost |
|---|---|---|
| Harness, executor, eval (CPU only) | 0 | $0 |
| First-hour GPU gate sequence | 1 | $0.47 |
| SFT, 10k examples × ~3.5k tokens with images | ~24 | ~$11.30 |
| Eval sweeps + inference | ~2 | ~$1 |
| Teacher data generation (phase 2) | 0 | ~115M tokens, §6.2.1 |
| **Total GPU spend** | ~27 | **< $15** |

The fine-tune is cheap. **GPU money is not the binding constraint**; data quality and a
discriminating eval are. The GPU credits are effectively free and expire anyway, so there is
no reason to be stingy with GPU-hours: the plan may overshoot freely, and the 3-step GRPO toy
(§8.6 gate 5) can run without agonizing over it. The CPU-first phases stay CPU-first for a
different reason — the harness is the project, and building it without a GPU forces the CAD
kernel and the slicer, not a model's self-assessment, to be the judges.

#### 6.2.1 Teacher cost

Teacher spend is a separate budget line, paid in tokens rather than GPU-hours. Phase 2 needs
roughly 10k prompts × 4 candidates ≈ 40k generations, plus a 3k strong-teacher gold subset × 4
≈ 12k, at ~2.2k tokens each — about **115M tokens**. At nano/Haiku-class batch pricing that is
roughly **$40–90**; at frontier pricing it would exceed the entire GPU budget. Cheap cloud
access makes this line ~$0, which is why the design assumes it. If the teacher is ever metered:
shrink phase 2 to 3k prompts × 3 candidates and drop the gold subset to 1k. The teacher must be
named and its price pinned before phase 2 starts, because it is the largest cash item.

### 6.3 Student model

`Qwen3.5-4B`, Apache-2.0. The choice rests on three stated facts and one preference:

- **fits:** BF16 LoRA at **4k tokens with images** lands at ~12–14 GB reserved on 15 GB; QLoRA
  (with `visual` and `lm_head` in 16-bit) is the fallback when sequence length forces it (§8.3)
- **format:** a configurable thinking budget matches the plan-then-code contract
- **fallback:** `Qwen3-4B` is a drop-in replacement if the gradient gate fails (§8.6)

The preference is cohort familiarity: Qwen3.5 is the current small-model generation. Two
arguments are deliberately *not* made. The vision tower is **loaded, never trained** (§8.3): it
is core to reading photos and sketches, and freezing it is what keeps the deployed projector
bit-identical to upstream. And a VLM as judge of *fact* is an anti-goal (§5); as judge of
*intent*, labelled and graded, it is an experiment (§8.20). "Strong coding for its size" is an
unverified vendor claim (§11). The choice stands or falls on the gradient gate below.

**Accepted risk:** Qwen3.5 is a hybrid Gated DeltaNet + full-attention model with custom Triton
kernels. Ampere support is not a first-class test target. There is an open bf16 gradient-correctness
report in `flash-linear-attention` (near-orthogonal gradients in the first GDN layer) on sm_80;
sm_86 is untested. Silent gradient corruption is worse than a crash, so this is the first gate
(§8.6), with `Qwen3-4B` as the documented fallback.

**Rejected: `Qwen3.5-4B-DFlash2`.** It is not a second student to train — it is a 0.7B
speculative drafter for *serving* the stock model, trained to predict the stock (quantized)
model's outputs. Two facts make it a poor fit here: our LoRA shifts the output distribution
the drafter was trained to predict, so acceptance would degrade; and our inference bill is
~2 GPU-hours, so even a 2× serving speedup saves under a dollar while adding a fragile
dependency (pinned vLLM, `trust_remote_code`, a known CUDA-graph workaround). Skip.

**GGUF viability.** llama.cpp merged the `qwen35` hybrid architecture in February 2026, so
shipping quantized GGUFs of the fine-tune is realistic — with pinned-build caveats (§8.9).
Speculative decoding is disabled in every measured arm: on hybrid models it can make
decoding *slower* (recurrent-state checkpointing is host-RAM bound, llama.cpp #32776).

### 6.4 Why not GRPO

Measured public anchor: Qwen3.5-4B GRPO on a 16 GB card runs ~80 s/step with ~450-token
completions. At 2k-token CadQuery completions that extrapolates to ~300 s/step → **~12
steps/hour**. Across 212 GPU-hours that is **~2,500 steps**; at `num_generations=2` that is
~5,000 completions and ~2,500 prompt visits, so under one epoch only if the prompt set exceeds
~2,500 — and ours does. Rollouts, not steps, are the scarce unit, and the row is variance-bound
long before it is data-bound. RL is therefore out of scope on this hardware; stating the
arithmetic is part of the deliverable.

### 6.5 Data

All usable text→CadQuery corpora are non-commercial (CC BY-NC / NC-SA, or inherited from
Onshape/Text2CAD). The project is personal portfolio work and the README will state this.
Candidate inputs:

- `Hula0401/cad-corpus-clean` — 3.76M deduped scripts, ~98.6% executable, per-row license column
- `filapro/cad-recode-v1.5` — ~1M verified programs, no prompts
- `Hula0401/cad-sft` — includes a Text2CAD-derived 171k text/code pairing
- Text2CAD captions — **not** used as the prompt style (see §7.3)

Disk constraint: Text2CAD's full release is ~605 GB and will not fit on 350 GB. Only CSV +
minimal JSON are needed.

Four further candidate corpora were inspected before any teacher spend — CAD-Coder, the Kaggle
181-row snippet dump, `cadquery-llm-skill`, and a Three.js scene model in the same Qwen3.5-4B
family. None is used as training data; the measurements and per-resource verdicts are in
[`docs/research/dataset-sourcing.md`](research/dataset-sourcing.md) and the rulings are §8.19.

## 7. Approaches considered

Ten paths were enumerated and ranked against this budget; the full analysis is in the research
artifacts. Summary:

| Rank | Path | Why it ranks there |
|---|---|---|
| 1 | **Harness: frontier/teacher generator + kernel checks + measure-then-claim** | Best measured outcomes, strongest hiring signal, lowest cost |
| 2 | Retrieval over a macro/script library, edit in place | Cheapest quality jump; composes with 1 |
| 3 | Codegen (CadQuery) single-pass + execution filter | Right representation; insufficient alone |
| 4 | Render-critique loop as *the* judge | Useful diagnostic, weak as proof — shipped only as a labelled, control-armed second pass inside rank 1 (§8.20) |
| 5 | LoRA on one sub-skill (repair or parameter extraction) | Good second-order bet after the eval shows the bottleneck |
| 6 | Narrow command DSL (DeepCAD-style) | High validity, hard ceiling, custom parser |
| 7 | Constraint/feature-tree recovery | Complements editability; input is a solid, not text |
| 8 | Image/point-cloud → CAD | Strong with 3D input, wrong modality for text, no dimensions in renders |
| 9 | Direct STEP / B-rep tokens | Frozen geometry, no parameters, long sequences |
| 10 | Mesh diffusion then reverse-engineer | Out of reach on 15 GB; weakest editability |

### 7.1 Chosen approach

**Harness-first (rank 1 + 2), with a conditional repair adapter (rank 5).**

The adapter is gated, not assumed. Rule: build it only if the frozen eval shows repair-kernel
failures are the dominant error class, and it must beat both prompting and retrieval baselines
on that same set. If the gate fails, the project is complete as harness + eval + writeup.

### 7.2 Rejected: model-first fine-tune

A 4B CadQuery fine-tune would be compared against CAD-Coder, CADmium, C3D-v0, GeoCAD-4B and
existing Qwen3.5 CadQuery LoRAs, on a 15 GB card, with no RL budget. It reads as a
reimplementation and puts the burden on the weakest evidence. It is a strict subset of the
chosen approach, so nothing is lost by doing it second and conditionally.

### 7.3 Rejected: training on Text2CAD prompts as-is

Text2CAD's four-level captions are normalized-unit, loop-by-loop construction prose. A blind
study (n=6 engineering graduate students) rated them 1.18/4 on geometric accuracy/completeness,
against 3.23/4 for captions grounded in FeatureScript metadata. Two independent 2026 teams
re-captioned the corpus rather than train on it. The prompt distribution is a poor imitation of
how a person specifies a part, and the project's own interview step produces a very different
style. **The geometry is kept; the prompts are regenerated to match the interview's output.**

## 8. Design

### 8.1 Components

**Runtime** — no spec object, no assertions; the conversation is the prompt.

```
freeform chat (numbers already in the transcript; interviewer = same weights,
               interview turns trained, loss masked to assistant turns)
        │
        ▼
conversation transcript ──> generator (Qwen3.5-4B + LoRA) ──> one CadQuery program
        │
        ▼
  executor (subprocess, 60 s default timeout, memory cap)
        │  STEP + STL + renders + measurement JSON
        ├── kernel/syntax fail ──> typed error packet ──> retry (≤3)
        ▼
  print judge: DfAM checks + pinned headless slicer ──> print verdict JSON
        │
        ▼
  report: measured dimensions on the render + print verdict, model translates only
```

**Offline** — where numeric references live (§8.2, §8.4). Neither path touches the runtime.

```
spec sampler (numeric) ──> teacher ──> candidates ──> kernel filter vs those numbers
                                                        ├─ pass     → gold
                                                        ├─ valid/wrong → negative
                                                        └─ fail     → repair pair
hand-authored eval specs (numeric) ──> prompt text ──> every model variant graded vs them
```

### 8.2 Contracts

The spec object and reference assertions are offline-only data/eval machinery. The generator
output contract and error taxonomy are shared with the runtime, but no spec object is produced
from a conversation and no reference assertions run at request time. A user never sees or fills
in any offline spec.

**Spec object** — generated by the sampler for training data, and hand-written for the eval
set. It is never produced by parsing a conversation, which is what removes the extraction step
from the runtime.

```json
{
  "kind": "plate | block | l_bracket | u_bracket",
  "use_case": "free text, one sentence",
  "units": "mm",
  "L": 40, "W": 25, "T": 4,
  "arms": {
    "present": false,
    "height": 30, "thickness": 4, "gap": 40,
    "base": "bottom | back"
  },
  "holes": [{
    "d": 6, "count": 1,
    "arrangement": "single | line",
    "anchor": {"face": "Z+", "offset": [12.0, 8.0]},
    "spacing": null
  }],
  "cuts": [{
    "type": "slot | rect | pocket",
    "L": 10, "W": 3, "depth": 2,
    "anchor": {"face": "Z+", "offset": [5.0, 12.5]}
  }],
  "print": {
    "intent": true,
    "printer": "prusa_mk4_checked-in-profile",
    "material": "PLA",
    "bed": [250.0, 210.0, 210.0],
    "mating": null
  },
  "notes": "mounting surface should sit flush under the shelf",
  "missing": []
}
```

`anchor` is nullable. A hole or cut without an anchor is generation context but never a
position assertion: a hole's position is checked only when the sampler or the eval author
pinned it down. `notes` is never asserted — it is passed verbatim to the generator prompt and
reported as `unasserted` context.

**The `arms` group is present only for `u_bracket`** (`present: false` otherwise). It exists
because a U-bracket is base + two arms, and `L/W/T` alone — a box's outer extents — cannot
express the number a user actually says: *"the arms are 4 cm apart"* is an interior gap, not
an overall width. Users measure the space between things; bounding boxes measure outer edges.
So the spec stores the user's number directly:

- `gap` — clear space between the inner faces of the two arms (the servo-mount number);
- `thickness` — each arm's wall thickness; the sampler *derives* overall width as `gap +
  2 × thickness` and never verbalizes the derived value as if the user said it;
- `height` — arm height above the base;
- `base` — which face the base is, so holes on the base and holes on the arms anchor to
  different faces of the same part.

Cross-arm hole spacing ("the screw holes are 5 cm apart") is not a new field: the eval author
or sampler pins each hole's anchor so the *measured hole centres* land 50 mm apart, and the
measurement JSON's cylinder inventory supports that assertion (§8.4.1). Without the `arms`
group this was inexpressible — the canonical §8.11 request's hardest number could not appear
in any spec, therefore in no training example and no eval prompt. The gap between the arms is
asserted from the measurement JSON as `bbox_width − 2 × thickness` within the §8.4.1
tolerances.

**Assertion coverage (eval and data filter only).** Two tiers by design: the core fields
(kind, units, L/W/T, hole count/diameter, single watertight solid, print profile) are always
asserted when present; `notes` and un-anchored hole/cut positions are never asserted, and the
eval reports the asserted share so a weaker property can never be presented as the headline.
For a **transcript-derived** reference, the required-field list is the hand-authored checklist per
request class, not whatever the interview happened to ask (§8.20) — otherwise a field nobody
asked about produces no assertion and the part cannot fail on it. **Structure is asserted from
the inventory, not assumed:** solids = 1, plus face/edge/cylinder counts and the bbox axis that
encodes the part's defining feature, so a topology error carrying correct numbers is still
visible. Where no structural expectation can be written, the eval says shape is unverified rather
than staying silent.
Assertable from the measurement JSON: bbox (L/W/T), volume, solid count = 1, watertight, hole
count, hole diameter, hole axis, and hole centre *when* the cylinder is recoverable
unambiguously (a full cylinder, not a partial arc) **and** the spec carries an anchor. Cut
presence is asserted via volume and face-count delta, not via position. If a requested
assertion cannot be evaluated, that prompt is excluded from `spec-pass` and counted
separately as `unasserted` — never silently dropped, never counted as a pass.

**Error taxonomy** (drives the typed packet, the repair data, and the §8.5 gate). Ordered from
cheapest to most interesting:

| Class | Signal |
|---|---|
| `contract_violation` | missing fenced block, no `result`, prose outside the block; also an ordinary exception in model code outside CadQuery/OCP (documented fallback, not charged to API/kernel metrics) |
| `syntax_error` / `import_error` | Python raises before any geometry exists |
| `api_hallucination` | attribute/keyword misuse whose deepest model frame is a `cq`/`cadquery` expression, whose failing receiver is a CadQuery/OCP object (including aliases), or an AttributeError/TypeError inside CadQuery |
| `kernel_exception` | OCP/OCCT exception class or a traceback reaching OCP: boolean failure, wire not closed, invalid radius |
| `invalid_solid` | runs, but `BRepCheck` fails, or solids ≠ 1, or not watertight |
| `timeout` | exceeds the wall-clock cap |
| `spec_mismatch` | valid watertight solid that fails ≥1 reference assertion. Eval-only: recorded, and never used to trigger a kernel retry — the review may act on it, as a labelled model judgement (§8.20) |

`print.intent: false` skips the print judge — the part may be headed for machining, or the
user may just not want the verdict. This offline print preference is never recovered from a
runtime conversation; runtime print behavior is a product setting, not spec extraction.

The fixed taxonomy has seven runtime classes, one eval-only class, and one **review-stage**
violation (`contract_violation` at the review stage, for a malformed verdict block or a repair
that introduces a number absent from the transcript — §8.20). It intentionally has
no separate “ordinary Python bug” class: a plain exception raised by model code outside
CadQuery/OCP is reported as `contract_violation` at the execute stage, a documented fallback
that keeps API and kernel failure rates honest. Traceback location, not exception type alone,
distinguishes a missing `cq` method from an ordinary dict/list typo.

**Print verdict JSON** (second judge, retained like the measurement JSON):

```json
{
  "slices_clean": true,
  "warnings": ["thin wall 0.6 mm at Z+ face"],
  "orientations": [{"rot": [0, 0, 0], "time_s": 15600, "filament_g": 41.2, "support_g": 3.1}],
  "dfam": {"min_wall_mm": 0.6, "min_hole_mm": 6.0, "fits_bed": true,
           "footprint_ratio": 0.31, "overhang_gt45": false}
}
```

DfAM checks for our prismatic family reduce to spec arithmetic, not mesh analysis: wall
thickness is plate thickness minus cut/pocket depth; hole diameter is already measured; bed
fit and tipping come from the bounding box against the interviewed bed. The slicer supplies
what geometry alone cannot: print time, filament, support material, and its own warnings.
Orientation candidates (2–4 rotations, supports on) come from `--rotate-x/--rotate-y` re-slice
runs; the support-gram figure is a proxy, reported as one.

**Generator output contract** (exact, and the SFT data must match it byte-for-byte):

- one fenced `python` block, no prose outside it
- imports `cadquery as cq`
- assigns the final solid to a module-level name `result`
- numbers only from the spec; no hidden constants
- selector chains discouraged; explicit faces/edges preferred

**Measurement JSON** (retained per candidate, and included in training samples):

```json
{
  "valid": true, "solids": 1, "watertight": true,
  "bbox": [40.0, 25.0, 4.0], "volume": 3812.4,
  "faces": 8, "edges": 18, "cylinders": [{"d": 6.0, "axis": "Z", "c": [12.0, 8.0]}],
  "exec_ms": 214, "error": null
}
```

**Typed error packet** (fed back on retry, and used to build repair pairs):

```json
{"code": "kernel_exception", "message": "Standard_ConstructionError: ...",
 "stage": "execute", "line": 7}
```

### 8.3 Training recipe

- Base `Qwen3.5-4B` with its **vision tower loaded and frozen** — loaded because photos are a
  core input, frozen because vision-side updates carry at most ~1.3 pp of target accuracy across
  four architectures and produce negative off-target effects in most measured configurations. A
  frozen tower also keeps the deployed `mmproj` bit-identical to upstream (§8.9), which removes
  the "trained it, deployed it unchanged" failure class entirely.
- **BF16 LoRA** on the language model, confirmed by the method audit: full FT needs ~64 GB of
  optimizer state (impossible on 15 GB); DoRA/rsLoRA failed a 1,000+-run multi-seed audit on
  small models; higher ranks buy little at this data scale (a Qwen3.5-4B sweep: r=128 only
  ~0.002 NLL better than r=16). **QLoRA is the documented fallback, not a dismissal:** with
  images in the batch, bf16 LoRA at 4k tokens lands at ~12–14 GB on 15 GB and 8k does not fit,
  so QLoRA with `visual` and `lm_head` kept in 16-bit is the sanctioned recipe when sequence
  length forces it. The earlier "memory savings are unneeded" claim was measured text-only and
  no longer holds.
- `r=32, alpha=64, dropout 0.05`; try r=64 only if held-out CadQuery metrics improve.
- **Targets (corrected for the hybrid architecture):** attention `q/k/v/o_proj`, MLP
  `gate/up/down_proj`, **and the GDN layers' `linear_attn.in_proj_qkv`, `in_proj_z`,
  `out_proj`** — 24 of 32 layers are GDN, so attention-only targeting adapts a minority of
  the network. No embeddings or `lm_head` (248k tied vocab: breaks weight tying, costs VRAM,
  blocks fused loss).
- LR 1e-4 cosine, 3% warmup, **seq 4096**, effective batch 16 (micro 1 × accum 16),
  `adamw_8bit`, gradient checkpointing, fused/chunked cross-entropy (the 248k-vocab logits are a
  memory trap well before 4k), 2–3 epochs. 4096 is not padding: a capped phone photo costs
  ~1024–1536 visual tokens at one token per 32×32 px, plus the transcript, plus 600–900 tokens
  of CadQuery. A 12 MP photo uncapped is ~11,900 tokens and must be capped client-side.
- **Checkpoint selection on held-out CadQuery execution success, not training loss** — a
  published run at this scale peaked at epoch 1 and declined after. Keep a ~5% blind holdout
  the tuner never sees.
- **Packing: off by default.** Position-id-only packing on hybrid models silently leaks GDN
  state across packed samples (documented: loss 0 in Axolotl, NaN grads in Unsloth, logp off
  by ~2 nats in TRL — none of them warn). If ever enabled: TRL ≥1.17 with
  `DataCollatorWithFlattening(return_flash_attn_kwargs=True, return_seq_idx=True)`, only
  after the §8.6 parity gates pass, with an unpacked control run kept.
- **Stack pins:** `trl==1.19.0`, `peft==0.21.2`, `transformers==5.23.0`,
  `flash-linear-attention==0.6.0` + `fla-core==0.6.0` (never `0.5.2` — the implicated Ampere
  version; note Axolotl's docs pin exactly that version), `torch==2.13.0+cu130`, Python 3.12.
  Versions logged in every run receipt.
- Data mix. Target SFT set is **6–10k** gold samples; the phase-2 gate admits 3k as a floor,
  which forces more epochs and a smaller ablation surface. Mix proportions:

```
55%  teacher gold, transcript-shaped       learn the skill and what to ask
20%  repair pairs, typed kernel error      learn the loop
10%  valid-but-wrong negatives             contrastive / reviewer input, not SFT
15%  general / tool-call mix               protect capabilities outside CAD
```

Decomposition conversations (§8.17: "X is made of A, B, C — here is A") are drawn from the 55%
and 15% pools rather than given their own line, but they are **required** in it: multi-part
requests are v1, and a LoRA trained only on single-body skeletons answers "make me a hinge" with
a fused blob.

**The unit of a training example is a transcript, not a request.** An example begins with an
underspecified request, contains the interview turns, and ends with the build; loss is masked to
assistant turns, so questions and code are learned by the same gradients from the same example.
Training on fully specified requests while serving interviewed ones is the definitive
train-inference skew of this design, and it is easy to fall into because sampled specs are
complete by construction. A fraction of the simulated users in the corpus must be vague, evasive,
or wrong about a dimension — otherwise the interview being trained has never met a real user.

**The mix is measured in tokens, not samples.** A 1024-visual-token image is roughly half a
2k-token text sample, so a sample-count ratio understates the visual share. Require **≥20% of
samples and ≥40% of tokens** to carry an image, and let the **final epoch be image-heavy** — a
text-only tail is where visual ability is quietly traded away.

**What an image is for, which decides where it can come from.** Most images belong to the
*request*, not to the answer. A user arrives with a photo of the broken bracket, the gap they
want filled, the part they already own and want adapted, or their own pencil sketch of what they
have in mind. A picture of the finished part is the smallest share, and the least useful: it
teaches "does this look like what I asked", not "read the problem". Requests therefore carry an
image slot naming the picture they want, and the slot's kind decides its provenance:

- **`problem`** — the situation to solve: a snapped bracket, a gap, a shelf edge, a cable on the
  floor. The geometry is *props*, not our output, so it cannot come from rendering our own parts;
  it is composited from prop primitives or generated behind a mask, and its labels describe the
  situation rather than the part.
- **`existing_part`** — an object the user already has, to be matched or adapted. Same provenance
  as `problem`, and the reference for "same thing but 12 mm".
- **`sketch`** — the user's rough drawing of intent. Derived from the intended geometry so that
  sketch and built part agree, then stylised (line jitter, paper grain, uneven pressure). It is
  evidence of intent, never a dimension source, which is why §8.4 grades sketch cases on
  interview recall rather than on extracted numbers.
- **`finished_part`** — a photo-look render of the result: our own part, randomised background,
  lighting, camera angle and clutter, optionally restyled. Free and unlimited, and the only kind
  with dimensions known by construction.

**Ordering follows from that split.** `problem`, `existing_part` and `sketch` are inputs, so they
must exist before the build; `finished_part` is derived, so it can only exist after a verified
build. The corpus is therefore authored as prompts with slots, then builds, then finished-part
pictures — never pictures first.

**The honesty rule survives the restyling.** Stylisation can move geometry, so a stylised image
whose shape quietly changed is a mislabelled example and nothing downstream can detect it. It is
allowed on images that are not the dimension source, and never on eval.

**There are no real photographs in this project, by decision.** No one photographs anything and
no image is retrieved from the web (2026-11-29). Every image is composed from our own geometry, and
the eval holds out by **generator, scene distribution and part instance** rather than by capture
device. So the design cannot claim transfer to real photographs, and it must not imply it: every
results table carries the line "transfer to real photographs: not measured", because "trained on
composed images, evaluated on composed images" is a strictly smaller claim than the one a reader
will assume from the vision story in §8.11.

What still holds without photographs is the attention question, and that is the one the evidence
says is decisive. The eval swaps the image three ways — same image, no image, a different part's
image — and a model whose accuracy does not move has learned to ignore pixels (§8.4). That control
needs only our own images, and it is the reason the no-photograph decision costs a transfer claim
rather than the whole vision result.

Two rules: train on the **exact** system prompt and output contract the harness uses at
inference (train-inference skew is the most likely silent failure of the whole project), and do
**not** train only on the harness's own traces (self-distillation caps you at the harness ceiling).
A third follows from the corpus audit: no external row enters this mix unmapped — fenced block,
`result`, and millimetre scale are normalised first or the row is dropped (§8.19).

**Where this recipe sits against the published ones, and where it is behind.** A survey of
twelve CAD-code systems ([`docs/research/3d-coder-training-survey.md`](research/3d-coder-training-survey.md))
puts the SFT corpora between 3.9k and 1M examples, with the closest precedent being a
Qwen3.5-**4B** QLoRA run on 7,956 executed examples that moved geometric pass@1 from 8.3% to
91.7% on one RTX 4090. Rank choices in that population run r=8 to r=256. Of the four that used
images at all, three froze the encoder outright; the fourth trained one on 2D sketches rather than
solids. Freezing is what §8.3 already does, and nothing in the survey is a counter-example.

**The one place the field is ahead is the stage after SFT.** Every published system reporting
strong geometric validity in 2025–26 follows its SFT with a verification-driven stage: cadrille
adds DPO then a GRPO variant with an explicit invalidity penalty and drives image-side
invalid-rate from 7.7 to 0.1; Guan et al. SFT on 8,000 of 110,000 selected by Chamfer distance
and then spend 7 h on SFT against 146 h on GRPO; BlenderLLM runs four self-improvement rounds on
8k seeds; PLLM rejection-samples against an executor with LoRA r=8 over six iterations and no
ground-truth labels at all.

PLLM's shape is the cheap one, and **this pipeline already produces its inputs**: the `gold` and
`printable_gold` buckets are a rejection-sampled corpus by construction. A round is roughly two
hours of LoRA on the rented card with no teacher spend and no new annotation. It is scheduled as
the second branch of phase 4 (§8.5).

Two cautions travel with it. The Qwen3.5-4B precedent audited 6,110 generated items and found
3,969 defective, so generated yield is low and the plan must measure it on the first 100 rather
than at item 3,000. And no published CAD-code filter asserts against sampled dimension specs;
they check executability, BRep validity, Chamfer distance, or volume difference. That is where
this project's contribution actually lies, and it is why no external benchmark number can be
borrowed for it.

**Counter the prompt-ignoring failure deliberately.** A rigid output contract plus a narrow
corpus is the one documented degradation that regularization does not fix — measured as a ~37 pp
collapse when a distractor is introduced. Vary user voice, request phrasing, whether
measurements appear, and how the part is described, while keeping the fenced-block contract
fixed.

### 8.4 Eval

**Input form.** The frozen eval set has **two strata**, and the headline is reported per stratum.

*Stratum A — hand-authored specs.* Prompts whose reference numbers we wrote down and no model
authored. This is the anchor: it is the only reference set that is fully independent, and it is
what makes cross-run comparability possible. It is also small and atypical, and the eval must
say so.

*Stratum B — transcribed requests.* Freeform requests recorded from real use or written as
plausible beginner messages, with assertions extracted from the transcript and tagged by
provenance (§8.20). This is the stratum that carries the freeform claim, so it must be defined
rather than assumed:

- **Size and sourcing:** n ≥ 60, half recorded from real sessions (with consent, redacted) and
  half hand-written, labelled which. Recorded transcripts are the only ones that can expose
  interviewer drift, so the split is reported, not averaged.
- **No headline pass rate.** B is reported per provenance tier (`user_typed`,
  `user_confirmed`, and the separate `looked_up` / `vision_read` rows), plus `defaulted-share`.
  A single aggregate over B is not published, because its denominator is partly model-authored.
- **Extractor accuracy is published beside it:** agreement against hand labels on a stratified
  sample of at least 50 transcripts (§8.20). A pass rate whose extractor is unmeasured is not a
  measurement.
- **What B cannot show:** fit, ergonomics, or whether the part is the one the user wanted. Those
  are the empty row of the claim hierarchy.

*Stratum A's set:*

- **Frozen set:** 60–100 hand-authored prompts, split into four tiers: tier 1 blocks/plates/
  holes; tier 2 L-brackets/slots/hole arrays; tier 3 one loft (reported as a documented failure);
  **tier 4 two-turn revision** — build an archetype with no dimensions, then revise it with known
  numbers (§8.16). Tier 4 is gradeable precisely because the *revision* carries reference values.
- **Comparability set:** one public split (CADPrompt or the Text2CAD test set), so one number
  can be placed next to published work — with protocol differences stated, including that
  published work often drops non-executing outputs.
- **Noise floor:** repeat the eval ≥3 times and report variance; disclose any prompt used during
  development.
- **Sketch subset (~10–15 composed rough sketches, degraded from our own geometry), graded
  separately.** Pass rates
  here are expected to be low and are reported as such. What matters is `interview-missing-recall`
  against a hand-authored checklist: given a sketch that omits dimensions, did the interview ask
  for the values actually needed? A system that asks well and builds from an answered sketch is
  working even when its sketch-reading is poor — and that distinction is the point of grading it
  apart from the text tier.
- **Image subset (composed photos), with three controls per case.** Same request with the image,
  without the image, and with a *different* part's image. This is the row the evidence calls decisive: if accuracy
  does not collapse when the image is withheld or swapped, the model is answering from priors and
  the photo eval is lying. Pre-registered: with-image agreement at least 3× the no-image floor.
- **The canonical servo mount is a tier-2 prompt, not just a motif — once §8.19 settles it.** The
  §8.11 example is hand-authored once as a full eval prompt with its reference numbers, and it
  doubles as a **sampler expressibility test**: spec → generated geometry → measured gap and hole
  spacing match within §8.4.1 tolerances. Its numbers are whatever §8.19 resolves the physical
  hardware to, not the fixture's current 50 mm / 3.4 mm, which are known to be wrong. If the
  sampler cannot express the project's own mascot request, the model cannot learn it and the eval
  cannot grade it — so this test runs in phase 1 and its failure blocks phase 2 rather than
  degrading a headline silently.

#### 8.4.1 Metric definitions

All metrics are over the frozen set of `n` specs. Invalid, timed-out, and contract-violating
outputs **always count as failures**; nothing is dropped.

| Metric | Definition |
|---|---|
| `exec-rate` | fraction where the program ran and produced a non-null shape |
| `single-shot-pass` | fraction where **one** generation matches the eval prompt's reference numbers within tolerance. This is pass@1; there is no retry in this arm |
| `harness-pass@3` | fraction where the harness succeeds within 3 attempts for repairable runtime failures (syntax/import/API/kernel/invalid-solid/timeout). Kernel retries and review-driven repairs are **budgeted and reported separately** (§8.20), never merged |
| `spec-pass \| exec` | fraction of executing outputs that match the reference, **stratified by assertion provenance** — `user_typed` and `user_confirmed` are the headline; `looked_up`, `vision_read`, and `model_default` are separate rows (§8.20) |
| `invalid-rate` | fraction failing at or before `invalid_solid` in §8.2's taxonomy |
| `silent-failure` | **measured in the eval only:** fraction where the runtime's user-facing report says success while the reference numbers disagree. Reported per provenance tier; the extractor's own agreement with hand labels (≥50 transcripts) is published alongside it |
| `defaulted-share` | fraction of the numbers in an accepted build that were model defaults rather than user-stated. High values mean the "obeys your numbers" claim is thin, and the report must say so |
| `unasserted` | requests where ≥1 required-field assertion could not be evaluated, against a **hand-authored checklist per request class** — not against whatever the interview happened to ask |
| `interview-missing-recall` | fraction of the required-field checklist the interviewer actually asks for |
| `interview-over-ask` | fraction of questions asked that were not on the required-field checklist. Reported beside recall, because asking everything is the failure mode a recall metric alone rewards |
| `review-false-approve` / `review-false-reject` | the paired review metrics (§8.20). Never reported singly |
| `repair-regression` | repairs that broke a part which previously passed every deterministic judge |
| `review-silent-failure` | the runtime reports "reviewed and accepted" while the reference numbers disagree |
| `print-ready rate` | of the frozen-set requests with `print.intent`, the fraction whose STL slices clean with zero hard warnings (bed fit, floating features, sub-minimum walls). Slicer output is the source, never the model |
| `support overhead` | median support-material grams at the best orientation, as a share of part grams. A proxy, labelled as one |
| `p50/p95 latency`, `VRAM`, `$/accepted part`, `$/accepted request` | measured per run; `$/accepted part` uses the actual invoice, not list price; `$/accepted request` is the one that matters for a multi-part job (§8.20) |

**On "done precision".** The generator's contract (§8.2) forbids prose, so the single-shot
model makes no completion claim. That changes with the review turn, which is prose by
construction (§8.20) — so `done-precision` returns as `P(assertions pass | model claims done)`,
exactly as this section predicted it would if prose came back.

**Assertion tolerances** (fixed now, because they block phase 0): bbox per dimension
`±max(0.5 mm, 1%)`; volume `±3%`; hole diameter `±0.1 mm`; hole count exact; solids exactly 1;
watertight exactly true. Rationale: OpenCascade booleans are numerically exact for these
primitives, so tolerance absorbs float and unit-conversion noise, not model error. Tightening
them would flatter the project; loosening them would hide real mistakes.

**Baselines** — same set, same sampling params, same tolerance:

1. base model, single shot
2. prompted teacher, single shot
3. prompt + retrieval, single shot
4. SFT, single shot
5. **SFT + naive retry** (resample on failure, no error packet)
6. **SFT + typed-error retry** (the §8.2 packet)
7. **SFT + self-review + repair** (§8.20). Without it, the review's contribution is asserted
   rather than measured. Report its delta against arms 4 *and* 6, so review is not credited with
   work the deterministic loop did
8. **base + self-review, no SFT** — separates "review helps" from "review helps *this* SFT"

Arm 5 exists specifically to isolate the project's central claim. Without it, "kernel feedback
beats nothing" is untested and "typed errors beat blind resampling" is unmeasured. Below ~7B the
literature suggests blind resampling may win, so this arm is expected to be informative either
way.

#### 8.4.2 Precision and deployment tables

Two tables, never mixed into one number.

**Primary table (the claim).** BF16 base vs BF16 merged-LoRA, both served **identically** —
both in vLLM (`--dtype bfloat16 --max-model-len 8192 --enforce-eager
--gpu-memory-utilization 0.85`, **vision enabled in both arms**; `--language-model-only` would
drop the tower and measure a configuration the product never runs), or both as BF16 GGUFs in one
pinned llama.cpp build; never one engine per arm, which confounds kernels and tokenization with
the training effect.

**Run the primary table in vLLM/HF parity, and reserve llama.cpp for the deployment table.**
llama.cpp's Qwen-VL preprocessing was materially wrong until 2026-10-19 — it letterboxed images
and rounded sizes differently from `smart_resize`, giving a worst-token embedding cosine of
0.0367 on a non-square input and differing image-token counts (312 vs 288). Measuring the
training effect through a preprocessing bug the size of the effect is not a measurement.

Greedy decoding, same prompts, 3 repeats; report pass counts with Wilson 95% intervals and
**paired flips** (how many specs changed base→SFT; McNemar or bootstrap) rather than a bare
delta, because at n≈100 a 1–2 point difference is noise. No speculative decoding in any
measured arm.

**Deployment table (the artifact).** For each of base and SFT: **Q8_0 / Q5_K_M** rows in one
pinned llama.cpp build, both models quantized identically, each row compared to *its own* BF16
number, with file size, build hash, tok/s, and imatrix provenance. Q4_K_M is dropped: on a vision
model it is the riskiest quant available (measured bimodal failure — 46 of 254 images scored
zero on total failure while 46 scored perfect), and this model's whole job is reading geometry.
The **`mmproj` is a fixed F16 component, not a table row** — 672 MB, never quantized, provenance
recorded, because the same quant type from a different source has produced a completely broken
projector while the text path stayed fine.

Labelled deployment quality checks, not training evidence. Published evidence says 8-bit is
essentially free for code and 5-bit usually within noise, but nobody has measured a fine-tuned
hybrid 4B on a kernel-judged CAD task, so this table is a genuine measurement, not a formality.

### 8.5 Phases and gates

| Phase | Work | Cost | Gate to proceed |
|---|---|---|---|
| 0 | Executor, measurement JSON, sandbox, kernel-error retry, STL export + pinned headless slicer as print judge, labelled-dimension render, **cross-request measurement carry-over (§8.17)** | $0 | 20 hand-written CadQuery scripts execute, measure, and slice; a known-bad script is caught by the kernel; a known-unprintable one (0.4 mm wall) is caught by the print judge; a follow-up request can read a previous run's measurements |
| 1 | Spec sampler, frozen eval set (prompts + reference numbers, **both strata** §8.4), baselines (base model, teacher prompt), **prompted self-review loop + its three-condition controls (§8.20)**, **vision preflight: 20 composed photos + 20 composed sketches on the base VLM** (half a day, $0) | $0 + teacher tokens | Prompted teacher scores well enough (≥70% tier 1) that the task is real; vision preflight recovers structure and declines to state absolute dimensions |
| 2 | Data pipeline: request specification → rendered prompt → teacher generation → filtering → provenance-labelled buckets (§8.21) | teacher tokens | ≥3k gold, ≥1k repair pairs, with measurement JSON attached |
| 3 | SFT on Qwen3.5-4B | ~$7 GPU | **Adapter gate** (below) |
| 4 | Conditional: **trained** repair adapter / router, **or** one or two rejection-sampled self-training rounds in PLLM's shape (§8.3). The prompted review loop itself landed in phase 1, because arms 7 and 8 must exist before the phase-3 claim | ~$5–7 | Whichever branch is attempted beats its own comparator, or is reported as not earning its place |
| 5 | Demo (CLI + viewer, beginner surface §8.8), in-repo `results/`, 60-second demo script (§8.18), physical prints, GGUF, writeup | $0 + a few $ filament | Reproducible from a clean clone in <5 commands; every claim in the README has an in-repo table behind it |

**Phase 3 → 4 gate.** Phase 3 trains the repair pairs as part of the first SFT — they are free
data, since the executor already produces them. Phase 4 is a *second-stage adapter focused only
on repair*, and it is built only if both hold:

- **(a)** in the SFT model's failure set, `kernel_exception` + `invalid_solid` together account
  for **≥50% of failures** (§8.2 taxonomy). Note `spec_mismatch` is deliberately absent: the
  kernel does not retry on it, and the prompted review already acts on it as a labelled model
  judgement (§8.20), so a *trained* repair adapter for it is a separate, later question.
- **(b)** arm 6 (`SFT + typed-error retry`) beats arm 5 (`SFT + naive retry`) on the same frozen
  set, i.e. typed feedback already demonstrably helps before we spend GPU time teaching it.

If (a) or (b) fails, skip to phase 5 and report the harness result. If the **prompted base model
already reaches ≥80% on tier 1**, the SFT delta is uninformative: report that plainly, and pivot
the model work to whichever failure classes remain rather than to tier 1.

**Phase 4's second branch.** Self-training and the repair adapter compete for the same $5–7 and are
not both required. Run the self-training round when the SFT model's residual failures are ones the
judge can already recognise and score (a part that executes but misses asserted numbers, or one
that passes geometry and fails printability), because those are exactly what rejection sampling
converts into training signal. Run the repair adapter when residual failures are kernel errors that
the typed packet does not fix. Report either against arm 6, and report a branch that was not
attempted as not attempted.

### 8.6 First-hour GPU gate

Run before committing any remaining budget:

1. `nvidia-smi` + `torch.cuda.get_device_capability()` — must be (8,6), bf16 True. If it reports
   a T4 (sm_75, bf16 False), stop and use `Qwen3-4B`.
2. Pin a known-good stack: current `unsloth`/`unsloth_zoo`, `transformers>=5.8`, `trl>=1.18`,
   `fla>=0.6.0`, `causal-conv1d`. Explicitly avoid `fla==0.5.2`.
3. **GDN gradient parity, at the training sequence length.** fla issue #1598 is still open
   with **no published sm_86 result** — this gate is the first measurement on that hardware
   class. Use the issue's script pattern: grads enabled on layer-0 and layer-30
   `linear_attn.in_proj_qkv` plus the last `self_attn.q_proj`, at the SFT sequence length (§8.3) —
   Triton chunking differs by length —, swap `m.torch_chunk_gated_delta_rule` between the fla
   dispatch and its `__wrapped__` PyTorch reference, compare against a float32 reference.
   Pass = cosine ≥0.99 **and** two repeats agreeing within 1e-3; A/B TF32 flags and fla 0.6.0
   vs no-fla. Near-zero or negative cosine at layer 0 with clean late layers is the smoking
   gun. Fail → the pure-PyTorch GDN path is confirmed correct in BF16 at ~2.9× slower
   training: use it rather than abandoning the model, or fall back to `Qwen3-4B` if the
   wall-clock cost is unacceptable. Also watch the first 20 steps of gate 4: a loss curve
   that is flat or non-decreasing while other layers move is the signature of corrupted
   early-layer gradients.
4. **SFT smoke:** 20 steps. Pass ≥300 tok/s steady, ≤14 GB reserved at seq 4096 with images
   (re-derived; the earlier 13 GB figure was text-only at 2048 — §6.3), monotonically decreasing
   loss outside the first few steps, and coherent samples. A one-step cosine check cannot
   certify thousands of accumulated steps; the loss curve is the second half of this gate.
5. **GRPO smoke** (optional, labelled toy): `num_generations=2`, 3 steps with the real CadQuery
   reward. Expect ~300 s/step; this documents the infeasibility claim rather than producing a model.

### 8.7 Deferred: model-driven kernel tools

A version where the model calls `execute`/`render`/`measure` itself is still out of scope. It needs
multi-turn traces, tool-schema formatting, and credit assignment across turns, and small models are
measurably poor at it. In v1 the harness owns the kernel loop and the model never sees more than a
typed result packet. Tool-calling on those primitives is preserved as a **regression test** (20–30
prompts before and after SFT), reported as a delta either way.

**What the runtime does expose** (`partcraft/web/chat.py`): two conversation tools, `build_part`
and `edit_part`. They carry intent and prose, not kernel operations. The harness turns each call
into one CadQuery generation, one sandboxed execution, and one structured result -- passing the
model its own program back on a failure so the retry repairs instead of restarting. A reply that
contains CadQuery code is treated as a protocol violation and is never executed, which is what
keeps a greeting from becoming a build.

### 8.8 Print judge and beginner surface

Two core-v1 additions, both CPU-only and free.

**The print judge (second deterministic oracle).** Runs on any solid the executor produced:

1. Export STL/3MF — CadQuery native, and the beginner's handoff format for any slicer.
2. DfAM assertions from our own measurements: remaining wall ≥ 0.8 mm default, vertical hole
   ≥ 2.0 mm, bbox fits the interviewed bed, footprint large enough not to tip. Defaults are
   shown with their source and can be overridden — the numbers are machine-specific, not laws.
3. Pinned PrusaSlicer CLI run with a checked-in printer/material profile; hash the STL and the
   profile, parse print time, filament, and warnings.
4. **Deferred orientation comparison:** v1's implemented print judge slices the as-designed
   orientation only. Re-slicing 2–4 rotations, selecting the best candidate, and adding a
   tipping/footprint check are required before “support overhead at the best orientation” is
   reported; until then support overhead is explicitly as-designed, not best-orientation.
5. **Solid validity includes positive volume and nonzero thickness.** OpenCascade can report a
   zero-volume revolved surface as a valid closed solid; the executor rejects it before export.
6. **Slicer stability warnings are hard print warnings.** PrusaSlicer's “Detected print stability
   issues” block is parsed into named `stability_warnings`, copied into `hard_warnings`, and makes
   `print_ready` false even when G-code was produced.

**The printer profile is verification-only unless the request explicitly targets it.** Open-ended
teacher prompts contain no bed dimensions, nozzle limits, minimum walls, or minimum holes. Those
constraints are added only for a request that asks to fit the checked-in printer. Geometry
correctness and printability are separate judgments: an oversized or thin part may be a correct
model and still fail `print_ready`. The generator must not silently shrink or remove requested
features to satisfy the profile; the harness reports the print failure and the user decides whether
to split, reorient, rescale, or use another printer.

Precedent: `prusaslicer-mcp` (2026) does inspect/slice/suggest-orientation exactly this way;
AutoSlice (2026) demonstrated LLM + deterministic slicer end-to-end with physical prints;
the strongest published beginner assistant (2026) grounds an LLM in geometry evidence rather
than letting it guess. Caveats designed around: a clean slice is not proof of printability
(keep the slicer's warnings verbatim in the report); profiles drift (pin and hash); the
supports delta is a proxy, labelled.

**The beginner surface.** What the user sees is generated from the two judge JSONs, and the
student may only translate, never originate, numbers:

- one rendered view **with the measured dimensions printed on it**, so the user can confirm
  with their own eyes that the part is the size they asked for. With step 5's review this is no
  longer the only check on the runtime path, but it is still the only *authoritative* one — the
  review is a model judgement (§8.10).
- a plain-language verdict: "Prints in 4 h 20 m, ~$2.14 of PLA, one warning: a 0.6 mm wall.
  Rotate 90° to halve the supports?" Every number traces to a judge JSON.
- exports: STEP (editable), STL/3MF (printable), the CadQuery program itself (parametric).
- **wording guardrail:** the CLI may say built / valid / printable / these are its measured
  dimensions, and it may report the review as *"a model second pass: accepted"* or *"moved two
  holes"* — a fact about what happened. It may not say verified, correct, or matches your
  request, and it may not present a model verdict as a measurement.

Rationale from the novice-print literature: 41% makerspace failure rates with ~26% of failures
designer-caused (Song & Telenko, 2019); 73% of novice study parts had defects (Budinoff &
McMains, 2021); a structured pre-print checklist cut failures roughly in half (Purdue, 2016).
The interview automates the checklist; the print judge makes printability enforceable. The
*design-intent* half of that checklist is left to the user's eyes on the labelled render.

### 8.9 Shipping a GGUF

llama.cpp supports the `qwen35` hybrid architecture (merged 2026-02; `GATED_DELTA_NET` op
since b8233; community quants of our exact model exist), but the support is young: pin a
build past the 2026-09-30 LoRA-converter fix (#28324), the **2026-10-19 Qwen-VL resize and
preprocessing parity fix (#30736)**, and the 2026-11-04 bf16 merge fix (#31609), record the
commit hash, and smoke-test every artifact through the real CadQuery harness before publishing.
The preprocessing pin is the one that matters most for a photo→code model: the failure is
silent, and it produces plausible-looking but wrong reads of text and geometry.

**Two artifacts, not one.** llama.cpp keeps multimodal components in a separate `mmproj` GGUF;
`convert_hf_to_gguf.py` exports a text-only model unless `--mmproj` is passed. Because the vision
tower and projector are frozen (§8.3), the projector is bit-identical to upstream — so **reuse the
upstream-published F16 `mmproj`** and never convert or quantize it. That removes the entire
"trained it, deployed it unchanged" failure class. Pipeline:

1. Merge the PEFT adapter into the **BF16** HF base (never into an NF4/QLoRA base).
2. Convert to BF16 GGUF (`convert_hf_to_gguf.py`; `--no-mtp` / `--no-lazy` if the known MTP
   block-count or `_reorder_v_heads` crashes appear).
3. Build the imatrix on code-heavy text that does **not** contain eval prompts.
4. Quantize once from the single BF16 source: Q8_0 (the recommended download), Q5_K_M.
5. Attach the upstream F16 `mmproj`; set `--image-max-tokens` explicitly and `-ub` to at least
   twice that budget (the server silently caps image tokens to `n_ubatch/2`); pass `--jinja` for
   the vision placeholders; disable thinking for deterministic emission.
6. Validate each artifact in `llama-server` on CUDA (not Mac/Vulkan/SYCL — open corruption
   reports for this architecture), 3 smoke prompts through the harness, then publish with
   SHA256, size, and build id.

**Three parity gates, all cheap, all required before any measurement is trusted:**

- **Token-count parity** on ten held-out images — image-token counts must match the HF processor
  exactly. This catches resize and rounding bugs in minutes without a GPU.
- **Embedding parity** — per-token cosine against `get_image_features`; accept mean ≥ 0.99 and
  worst token ≥ 0.95. A worst token below 0.9 is a preprocessing bug, not a quantization effect.
- **End-to-end parity** on identical prompts with `temp 0` and thinking disabled.

**At least one image in every parity set must be non-square.** Every preprocessing bug of this
class is invisible on square inputs, which is precisely why it survived until 2026-10.

Ships: merged GGUFs (primary), the F16 `mmproj`, the PEFT adapter (optional re-merge path), and
the §8.4.2 deployment table. Never requantize a quant; never estimate what can be measured.

### 8.10 What is asserted at runtime, and what was reversed

This section began as a ledger of what followed from running without runtime assertions. Two of
those decisions have since been reversed. The ledger is kept rather than rewritten, because the
reasoning is what makes the reversal checkable.

**The part that stands.** The runtime never parses the conversation into a hidden spec and asserts
against it. There is one source of truth for what was asked (the transcript) and one source for
what was built (the kernel's measurement JSON), and no extraction step sits between them at
request time. That is still the design.

**Reversed: retry on wrong dimensions.** *Was:* a valid, watertight, incorrect part never
retriggers generation, and that was named the single largest quality cost of the decision. *Now:*
the model reviews its own output against the transcript and may repair it (§8.20). The old
argument was not wrong; the reference moved. With hand-authored specs an assertion was cheap and
independent, so the only question was whether to hide it. With freeform requests the only
available reference *is* the transcript, and comparing a transcript to a part is a reading task,
not a parsing task.

**Reversed: no model judgement in the output path.** *Was:* "considered and rejected: silent
retry-only extraction", on the grounds that "a hidden judge that rebuilds the user's part without
telling them is a worse product behaviour than a visible measured dimension the user can read".
*Now:* the model may repair, and that objection is answered rather than deleted:

- the review is **not hidden** — its verdict and findings appear in the receipt and in the
  transcript the user is reading;
- it is **labelled** — a model judgement is never written into a measured field, and §8.8's
  wording guardrail extends to it, so the CLI may say "a second pass moved two holes", never
  "verified" or "matches your request";
- it is **bounded** — a repair must still pass the deterministic judges, and a repair that breaks
  a part which previously passed is recorded as `repair-regression`.

What survives from the rejection is the reason for it: the sensor is weak. VLM render critique
measures ~64–68% accurate with 19–27% "Unclear", and a 4B reviewer sits in the high
modality-neglect regime, where accuracy can rise while the model stops looking at the image. So
the review ships as an experiment with a control arm, not as a capability with a claim (§8.20).

**Still given up, unchanged: runtime "matches your request" claims.** The product promises
printable, and it promises to show what it measured. Correctness is claimed only where a
reference exists — the eval (§8.20).

**Reversal cost was low, as predicted.** The executor already recorded bbox, volume and cylinder
geometry, so the review needed a prompt and a second output contract, not a rewrite.

### 8.11 Prompt style and input modalities

**Rule: users write like people, so the prompts do too.** Real requests are one breath long,
miss units, embed file paths, hedge, misspell, and contain placeholders the user genuinely does
not know. The canonical target for both the eval set and the training prompts:

> "can you make a mount for this servo /tmp/pi-clipboard-f45c2ea8-c6b7-4749-97b5-efa7124c4327.png.
> it needs to arms with 4cm in between. the screw holes are 5cm apart. the arms should connect
> to a flat thing with a signle <size> screw hole in middle."

What that single message contains, and what each part requires:

| Feature | Requirement it creates |
|---|---|
| image path | an input-modality policy (below) |
| "mount" (family never named) | nothing — no family has to be named or confirmed; the interview asks what the part does |
| 4 cm / 5 cm | the two numbers that must survive verbatim into the code |
| "signle", "needs to arms" | prompts are never cleaned up before training |
| `<size>` | an unknown the *user* cannot resolve — the interview must ask |
| "flat thing", "arms" | spatial relations expressed in everyday words, not CAD terms |

**Consequences for the pipeline.**

1. **The sampler gains a verbalizer.** Sampling numeric specs produces JSON; a verbalizer turns
   each into a spoken request in this register, with optional realistic noise (hedging, dropped
   units, embedded paths, an occasional typo or `<placeholder>`). Training prompts are the
   verbalized form — never the JSON.

   **Register rule: speak the user's numbers, not the derived ones.** A spec stores what the
   user would say — the gap between arms, the spacing between holes — and the sampler derives
   box extents from them (§8.2). The verbalizer must phrase the *stored* numbers, never a
   derived one: "two arms, 40 mm between them," never "overall width 48 mm." A derived value
   verbalized as if the user said it creates a training distribution of numbers no user would
   say — the silent-wrong-dimension failure, manufactured at data time. Derived extents may
   appear only as *answers* in the interview ("so that's 48 mm across the outside"), never as
   the request.
2. **Eval prompts are hand-written in this voice**, with their reference numbers written
   beside them. Authoring them as numbered requirements would measure a task nobody asks for.
3. **The interview now has a second, stronger justification.** `<size>` is unresolvable without
   a conversational step; a one-shot generator would silently invent a bolt diameter. This is
   the case for asking even though the runtime keeps no spec.
4. **The part family admits the archetype.** `u_bracket` added to `kind`: a base with two arms is
   the single most common beginner request and falls outside plate/block/L-bracket. Device
   *templates* stay out of scope (§4) — we ask for the numbers instead.
5. **Unresolved unknowns degrade explicitly.** If the interview cannot resolve a value, `notes`
   carries "hole size unspecified" and generation picks a documented default, labelled as a
   default in the report.

**Input modalities: the runtime reads, the interview asks, the student builds.** Three input
kinds, one policy.

| Input | What it reliably supplies | What it cannot |
|---|---|---|
| text only | whatever the user chose to say | everything they left out |
| photo of a real object | part family, topology, what mates with what, roughly how many holes | scale — a photo has none |
| sketch or drawing (photo of paper, or a CAD screenshot) | intended shape, feature layout, which faces matter, sometimes written numbers | trustworthy dimensions — handwriting, perspective, and no scale bar all corrupt them |

The base model has a vision tower, but **the vision pass is a phase-gated experiment, not an
assumed capability.** No measurement exists anywhere for what a 4B VLM produces on real
hand-drawn sketches, and if it yields bad topology then the gap analysis asks the wrong
questions and the whole flow degrades silently. So: 20 hand photos and 20 hand sketches through
the base VLM **before any teacher spend** (half a day, $0). Pass = it recovers the feature
structure, *and* correctly declines to state absolute dimensions when no reference object is in
frame. Fail = the photo path ships structure-only and every number is asked for, which is a
smaller claim but an honest one. The text-only fallback is gone: photos are a primary modality,
not an optional path.

**Deployment cost, which the first draft of this section ignored, is now a non-issue — and that
is worth stating.** The student *is* the VLM, so one process serves interview, generation and
review: no swap, no reload, no second model. The real limits are narrower and easier to miss:
`--image-max-tokens` must be set explicitly (a 12 MP photo is ~11,900 visual tokens at one token
per 32×32 px), `llama-server` silently caps image tokens to `n_ubatch/2` unless `-ub` is raised,
and `--jinja` is required for the vision placeholders in the chat template.

**The number rule, tightened.** A photo of an object may contribute **structure only** — what the
part is, what features it has, what mates with what, roughly how many holes. It may contribute
**no number at all**, not even a candidate, unless a reference object of known size is in frame.

The reason is measured, not cautious: a ~4B VLM reads absolute dimensions from a cluttered real
scene at roughly 6–20% within 10% (7B: 20.8%), and on that split a *text-only* model that never
sees the photo beats every VLM tested. LoRA fine-tuning "patches existing weak channels rather
than introducing new visual-geometry use". Confirming a hallucinated number in text does not fix
this — "is this 40 mm across the outside?" invites "sure" from a user who does not know, and the
guess is then remembered as if it were a measurement — which is why a number keeps the tier of its
origin and confirmation never upgrades it (§8.20).

**Sketches split the claim.** A *written* numeral is OCR, where this model class is genuinely
strong, so it becomes a `vision_read` candidate and is asked back for confirmation. Unwritten
proportions are **ordinal only** — bigger than, twice as wide as — and never become millimetres.

**Reference objects are the one lever that works**, and it is a product decision, not a model
capability: spontaneous reference use is low (~23%), while with a reference present, accuracy
within 2 inches rose from 64% to 83%, with four references optimal and five degrading. So the
interview may **offer** it — "put a coin or a ruler next to it and send another photo, or just
tell me the width" — and the take-up plus the accuracy delta are reported. It is an offer, never a
requirement: a hardware dependency in a chat interface is the wrong trade.

**What the eval cannot say, stated once.** §8.3 fixes the image source: composed from our own
geometry, with no photographs anywhere in the project. A reader will assume phone-snapshot
robustness from everything above, and the results must refuse that inference explicitly rather than
leave it to be drawn.

**Gap analysis is the vision pass's real job.** Reading the sketch produces a draft — family,
features, relations, and an explicit list of what is missing (bore diameter, arm spacing,
overall width, thread, material). The interview then asks *only* those, one or two at a time, in
plain language, and confirms the reading back ("so: a U-mount, two arms 40 mm apart, one 5 mm
hole in the base — right?"). Generation does not start until the missing list is empty or the
user says "just pick something," in which case the default is labelled in the report.

**Failure modes handled explicitly:**

- no scale bar or ruler in frame → proportions only, every dimension asked;
- perspective distortion → proportions treated as ordinal, never measured;
- handwriting → low OCR confidence, values always confirmed;
- ambiguous or incomplete sketch → the interview names the ambiguity rather than guessing
  ("is the base the flat one on the left, or the whole L?");
- unreadable or unsupported file → say so plainly and ask for the dimensions by name; never
  infer from a filename.

Why sketches are worth the trouble: the canonical request in this section is a beginner holding
an object or a pencil, not someone who knows how to type a spec. Sketch-plus-questions is the
only input path that matches how a non-CAD user actually thinks about a part, and the research
backs the split — models recover coarse shape from images well and parameters poorly, so
letting vision handle shape while the interview handles numbers puts each where it is strong.

### 8.12 Known-parts table (why families are not enough)

"A mount for this servo" cannot be sized from a photo: with no scale reference, a 23 mm servo and
a 40 mm servo are the same picture. The dimensions have to come from somewhere, and there are
only three candidates — reading them off the image (unreliable, silent), asking the user (who
usually does not know), or looking them up.

So: **one small checked-in table of common hobby hardware**, roughly 15–25 rows, keyed by the
names people actually say (`sg90`, `mg90s`, `mg996r`, `nema17`, `m3`, `m4`). Each row carries
body dimensions, mounting-hole spacing, hole diameter, fastener size, and a source URL. Plain
JSON, no model, no retrieval stack.

**How it is used:**

1. The interview asks what the part is, if the user has not said.
2. A name match returns candidate dimensions, which are **confirmed in text** before use — the
   same rule as vision-derived numbers (§8.11).
3. A miss, or a user who does not know the name, degrades to asking for measurements directly,
   with a one-line hint about what to measure ("hole centre to hole centre, with a ruler").
4. Rows are cited. An uncited row does not ship — a wrong entry here produces confidently wrong
   geometry, which is the failure this table exists to prevent.

**Scope discipline:** the table resolves *dimensions of things that already exist*. It contains
no designs, templates, or feature trees. A servo mount is still generated by the student from
the numbers; the table only supplies what a datasheet would.

Note what the canonical example in §8.11 already shows: the user supplied the hardest number
(5 cm hole spacing) unprompted. The table fills in the leftovers — arm thickness, hole diameter,
material around each hole — which is exactly the gap between "I know what I want" and "I know
what to type."

### 8.13 Families are a scope boundary, not an enforcement mechanism

Nothing stops a LoRA from emitting geometry outside the four families — CadQuery is a general
Python library and the model will happily attempt a gear. So state plainly what families do and
do not do.

**They are training and eval structure, not a runtime constraint:**

1. **Sampling grid.** Training data requires a parameter space; "any part" is not samplable.
   "Plates 20–200 mm, 2–20 mm thick, 0–6 holes" is.
2. **Eval strata.** Per-family numbers show *where* it breaks; one aggregate score hides a good
   plate score behind a bad bracket score.
3. **Construction skeleton per family**, which makes candidate filtering, error classification,
   and repair-pair mining tractable.
4. ~~**A structural hint at generation time** ("this is a U-bracket: base plus two parallel
   arms").~~ **Deleted.** With freeform requests the family frequently does not exist, and a
   wrong hint is worse than none; the classification is also non-load-bearing by construction, so
   it cannot justify a prompt line. The receipt still records a matched family when one matches,
   as a counter.

**What family sampling is for now: grading, not generation.** The change of direction demotes
families from "what the model is allowed to build" to "where the references come from". The
sampling grid exists because it is the only way to produce volume whose numbers are known by
construction, and because it is the one eval stratum no model wrote (§8.20). That is a real
demotion and it should be read as one.

**The consequence, and the cheap fix.** With runtime assertions removed (§8.10) and families
unenforced, an out-of-scope request would produce a printable part with a labelled render and
*no signal anywhere that the system was guessing*. The fix is not to make the model announce its
uncertainty — hedging in the conversation is noise the user did not ask for, and a model that
says "I'm guessing" while producing a good part has only made itself less useful. The fix is to
keep the *output* strictly factual:

- the request is matched against the four families **by the harness, not by the interview**, and
  the model proceeds on a miss without comment — full attempt, no disclaimer, no self-narration;
- the match is written to the **run receipt only**, so scope misses are countable later at zero
  cost, for the eval and the writeup rather than for the user;
- the result claims nothing **beyond what it measured**. It reports measured dimensions, the print
  verdict, and — when the review ran — a labelled model judgement (*"a model second pass:
  accepted"*, *"moved two holes"*). It never says "verified," "correct," or "matches your
  request," and it never presents a model verdict as a measurement. Honesty comes from the report
  being factual, not from the model performing doubt.

This is the whole difference between "it can attempt anything" and "it claims everything it
attempts is supported." The first is true and fine. The second would be the project lying.
Neither requires telling the user it might be wrong.

### 8.14 How far this scales, and what expansion costs

Complex parts are not one question, and the answer differs sharply by *kind* of complexity.

| Complexity | Verdict | Reason |
|---|---|---|
| More of the same (10 holes, 3 slots) | scales acceptably | same primitives, more lines; difficulty grows gently |
| Another family (enclosure, standoff, jig) | reachable with work | new skeleton, same primitives — a data + eval problem |
| New primitives (fillet, chamfer, revolve, loft, shell) | cliff | requires *reference selection* ("fillet this edge, not that one"), the exact failure mode that sinks small models |
| Assemblies with mates (relative orientation, mating constraints, assembly files) | a different project | measured: frontier-class agents scored **zero strict passes** on assembled multi-part STEP from a free-form brief. Multi-part *requests* are in v1 and decompose into sequential single-part jobs (§8.17); what is out of scope is verifying that the parts mate |
| Freeform/organic surfaces | out of reach | not a code-generation problem at this scale |

The measured consensus across four independent 2026 benchmarks is the same: models recover
coarse shape and lose parameters, operations, and topology detail. The strongest agentic
system on a 100-task parametric benchmark reached ~61% mean reward with 9/100 fully correct —
as a frontier model with a harness costing hundreds of dollars per run. A 4B LoRA is not going
to beat that shape of result.

**The training set *volume* is not the bottleneck; the checker is.** Every capability needs two
things: (a) examples of it, which the sampler produces cheaply, and (b) a verification method,
which is the real cost. Data *quality and eval discrimination* remain the binding constraint, as
§6.2 says — those are different claims and this section is about volume and verification. Counting cylinders and reading diameters is easy. Asserting *which* edge got
filleted, at what radius, and that it was the intended one, is not — and every claim in this
project rests on verification being cheap per check, not on it being free. A model in the
review loop changes that arithmetic: verification is now unbounded per retry, because each
repair costs a generation. So the review's retry budget is capped and reported separately from
the kernel's (§8.20), and capability expansion is therefore both verification expansion and
review-cost expansion.

On volume, more data is rarely the answer for an existing capability: 8k clean examples beat
70k noisy ones in a published CAD fine-tune. Data is added *per new capability*, not per
percentage point of an old one.

Indicative costs (estimates, not measurements): a new family is ~2–3k gold samples, 20–40 eval
prompts, and new assertion code — and, at ~4 candidates each, **~25–30M teacher tokens against
the §6.2.1 budget**, which is the project's largest cash line and must be updated whenever scope
grows. New primitives cost similar data but far more verification
work, and edge-index-based reference selection is fragile because indices shift when upstream
geometry changes; assemblies need a new data format, a new verifier, and a new failure taxonomy
— a sequel, not an extension.

**Ordered expansion path, cheapest first:** more instances of existing families (free, sampler)
→ `u_bracket` (already in scope) → one additional family → chamfers/fillets with explicit edge
references → slots/ribs/bosses → revolves/lofts → assemblies. Each step is gated on the same
question: can the assertion be written cheaply and honestly? If not, the capability does not
ship.

### 8.15 Inbound: turning CAD back into code (mostly deferred)

The difficulty depends entirely on what you start from:

| Source | What it contains | Status for v1 |
|---|---|---|
| **CadQuery / OpenSCAD / FeatureScript** | the program itself | free — it *is* code, so an imported file needs no conversion at all |
| **STEP / B-rep** | exact geometry, no feature tree | **not built.** Feature recognition is ill-posed and research-grade; use existing work |
| **STL / mesh** | triangles only | **not built.** See the blockers below |

**Correction to an earlier draft of this section.** It claimed mesh→Code was "a few hundred
lines" and "self-verifying at zero extra cost." Both were wrong, and the mistakes are worth
recording because they are the kind this project exists to catch:

- **Real meshes defeat naive clustering.** Non-manifold geometry, noise, smoothing, near-tangent
  faces, and — fatally — fillets, which arrive as hundreds of micro-planes whose normals defeat
  simple plane grouping. Published work treats patch segmentation as a research problem.
- **STL is unitless.** A Thingiverse download has no declared scale or orientation, so "fit
  extents to L/W/T" and "make the hole 8 mm" both assume something the file does not say. This
  is exactly the "a photo has no scale" problem from §8.11, applied to a format that looks like
  it carries data but doesn't.
- **The round trip is not free.** Comparing volume against a non-manifold mesh is undefined,
  B-rep and faceted volumes differ by tessellation error, and both need a manifold-repair and
  volume-integration toolchain that the executor's JSON does not provide.
- **It silently revived a rejected approach.** §7 ranks constraint/feature-tree recovery 7/10
  and mesh reverse-engineering 10/10. This section reintroduced the latter without reconciling
  that ranking, and proposed a *second data pipeline* (mesh corpora → training pairs) with no
  phase, no cost line, and no gate.

**What v1 does instead:** accepts CadQuery/OpenSCAD files directly (they are already code), and
defers everything else. If it is ever built, the named blockers above — units, manifold repair,
segmentation thresholds, and a tessellation-aware comparison — are the entry ticket, and the
prerequisite is a published failure rate on real downloaded STLs, not an argument.

**Not to build:** general B-rep feature recognition, freeform surface recovery, assembly
structure inference. CAD-Recode and the STEP/B-rep line cover those, non-commercially licensed
and research-grade. Reuse if it is ever needed; never reimplement for a v1.

### 8.16 Zero-question requests, archetypes, and the honest limit of a narrow fine-tune

"Model a phone stand, no questions, just make it" is a supported instruction, not a failure. The
model has seen a phone stand; CadQuery is general; it produces a base plate, a raked rest, a lip,
maybe a cable slot. It executes and slices like anything else.

**One refinement: announce defaults instead of asking about them** — and the mechanism
matters, because the obvious implementation reintroduces extraction.

*Wrong:* let the generator invent values, then read them out of the emitted code. That is
parsing the program to recover what it decided, which is precisely the runtime extraction §8.10
removed, and §8.2's no-prose contract gives no cleaner channel.

*Right:* **the interviewer announces the values in the transcript, before generation.** The
conversational model says "no questions — I'll build for a 75 mm-wide phone, 65° lean, 10 mm
lip" and that sentence joins the prompt. Generation then consumes values that are already user-
visible text, and the receipt costs nothing because it was written before the code existed:

> "Building for a 75 mm-wide phone, 65° lean, 10 mm lip." → generates →
> "Measured: 90 × 80 × 112 mm."

This keeps the transcript as the single source of numbers (§8.10), makes the assumptions
correctable in one message ("my phone is 85 mm"), and requires no new machinery — just a
speaking constraint on the interviewer. It does mean the student must obey transcript-stated
values rather than invent its own; that is the same obedience every other spec'd request
requires, so it is inside the training distribution, not outside it.

**The caveat this exposes, which is worth publishing rather than hiding.** A phone stand is not
one of our families; it is an archetype from pretraining. Narrow fine-tunes lose flexibility, so
the honest prediction is that **the base model may produce a better phone stand than the LoRA**,
which has been pushed toward four skeletons.

**But the first draft's tier-4 metric was undefined**, and the review was right to call it: an
archetype prompt carries no reference numbers, so `spec-pass` has no meaning there, while
`exec-rate` and `print-ready` will favour the LoRA trivially — it was trained on the output
contract — and therefore cannot show "possibly worse."

**Fix: make the archetype case a two-turn revision metric.**

1. Turn 1: "model a phone stand, no questions, just make it." Nothing is graded yet.
2. Turn 2: "my phone is 85 mm wide, make the lip 15 mm." **These numbers are known**, so the
   revised part is fully gradeable against them.

The score is whether the model *accepted a revision to a part it invented* — which is the loop a
beginner actually lives in, needs no shape-quality judge (avoiding §5's VLM anti-goal), and is
measurable with the machinery that already exists. "LoRA may be worse" then becomes visible as
failed revisions, not as an unmeasurable vibe.

Costs a dozen two-turn prompts in the same sweep. The second-turn behaviour is now trained rather
than assumed (§8.3, §8.18), so this tier costs only the prompts.

**This tier is no longer a deferred metric — it is the shape of every freeform request.** Turn 1
is the interview, turn 2 is the build carrying the user's numbers; the revision tier is the same
loop with a human-written instruction instead of a transcript. It is graded, and its numbers are
the strongest provenance tier available (§8.20).

### 8.17 Mechanisms decompose into parts

A hinge or a linear actuator fails on two independent counts, and only one of them is about
geometry.

**Geometry.** The executor asserts one watertight solid. A hinge is two leaves and a pin; an
actuator is a housing and a slider. Multi-body output does not exist in this pipeline.

**Verification, which is the real reason.** A mechanism's claim is functional — it moves without
binding and survives load. We can check that a gap exists, a pin is captured, and walls are
thick enough. We cannot check motion without printing it. So the cheap, exact, automated judge
that everything here depends on does not cover what the user actually wants to know.

The intended behavior is **decomposition, not refusal** — but the first draft called it "the
correct behavior" when the pipeline has no mechanism for it, and the review was right. Made
concrete:

| Request | Response | Mechanism |
|---|---|---|
| "a hinge" | "Two leaves plus a pin." | **three sequential single-part requests**, each obeying the one-program/one-solid contract |
| the pin | "to match" | needs the leaf's *measured* bore, so part 2 must inherit part 1's measurement JSON |
| "a linear actuator" | "Housing with a bore, plus a slider to match it." | same, two parts |
| "does it move?" | print it | physical test; the project does not fake it |

The parts land inside the existing verification regime (a hinge leaf is a plate with a bore; a
pin is a cylinder), and no multi-body output is required — the decomposition is a *sequence*, not
a single generation.

**This requires one architectural addition, and it was missing:** a cross-request measurement
carry-over, so a follow-up part can be sized to a previous part's measured bore. It is partly built
(`carryover_prompt` reads a prior run's measurement JSON), but it is one-parent where reality is
fan-in, it embeds raw JSON where §8.11 requires speech, and it has no cascade rule. The job
schema — `job_id` > `part_ordinal` > `run_id`, `informed_by`, verbalized carry-over, and
invalidation when a consumed measurement changes — is specified in §8.20.

**Training data implication.** Decomposition behaviour will not emerge from a LoRA trained on
four single-body skeletons; asked for a hinge it will plausibly emit a fused blob. Decomposition
conversations ("X is made of A, B, C — here is A") are therefore in the SFT mix, not deferred,
because multi-part requests are v1.

**Cheap extension: pin-joint hardware.** Bores sized for standard pins join the §8.12 table (M3
pin, 608 bearing), so the assertion is "a hole of diameter X at position Y" — the same check
holes already get. This is the useful 80% of "make it a hinge" at almost no cost.

**Resisted for v1: print-in-place and clearances as first-class features.** It needs multi-body
output, a gap tolerance that is machine- and material-specific (published measurements range
0.15–0.25 mm on one printer to 0.4 mm+ elsewhere), and a claim we cannot verify — that the parts
will not fuse. Geometric gap: checkable. Outcome: not. Shipping it would mean claiming a
capability whose success criterion sits outside the harness, which is the one thing this design
does not do.

**Load and fatigue are out of scope entirely.** A printed hinge under load is a mechanical
engineering problem; nothing here models stress, cycle life, or failure.

### 8.18 The gaps these sections exposed

Three things the interface work above made obvious, plus the artifact problem.

**Turn 2 used to be undefined; it is now the point.** The generator contract says "exactly one
fenced block", but a revision transcript already contains a previous block. Revision is now
trained rather than assumed: transcripts carry the previous program plus the new instruction,
loss is masked to the new turn, and tier 4 (§8.16) is the eval that measures it. The self-review
loop (§8.20) is the same shape with a machine-written instruction instead of a human one.

**Question budget.** No cap and no metric. A model that asks nine questions loses a beginner on
the third. Fix: log questions-per-request in the run receipt, report median and p95, and hold the
interview prompt to a soft cap of two questions per turn.

**Failure recovery UX.** What the user sees after all three kernel retries fail is undefined.
Fix: define it explicitly — the last error in plain language, what it means for them, and the
options (rephrase, simplify, give missing numbers). Undefined failure UX is where honest tools
become frustrating ones.

**The artifact problem, which is the one that actually matters for a portfolio.** §11 places the
research outside the repo, in a private session directory no reader can reach. A reader cannot
verify claims they cannot see. Three additions, all phase 5 and all cheap:

- **In-repo `results/`**: one script dumps every eval run — all eight arms, the deployment table,
  run receipts — as JSON plus a generated table. This is the artifact a hiring panel reads.
- **A written 60-second demo script.** The §8.8 wording guardrail makes the natural money line
  ("it made what I asked!") unsayable, so the demo must be choreographed to impress *within* the
  honesty rules: sketch → questions → part → measured dimensions → slice verdict → one revision.
  No one has written this, and without it the demo will drift toward overclaiming under pressure.
- **Physical prints**, promoted from a §9 footnote to a phase-5 line item. For a project whose
  second judge is a slicer, five to ten printed outputs with photos is the single artifact that
  makes printability claims visceral to a non-ML reader. Out of pocket, a few dollars of
  filament.

**Afforded by cutting:** the Q6_K deployment row (near-zero information between Q8_0 and Q5_K_M)
and the tier-3 loft prompt (one prompt, both arms fail, zero information). Both removals pay for
the additions above.

### 8.19 External corpora and the teacher

Five candidate corpora were inspected before spending teacher tokens. Measurements and
per-resource detail are in [`docs/research/dataset-sourcing.md`](research/dataset-sourcing.md).
The rulings:

- **No external corpus is the primary training set.** The plan's gold data still comes from the
  sampler → teacher → kernel assertion loop (§8.1). CAD-Coder and the Kaggle snippet dump are at
  most auxiliaries, and only as separately measured ablations.
- **Contract and scale are normalisation gates, not preferences.** In the two text→CadQuery
  corpora, effectively no row was in our fenced-block form or assigned `result`, and CAD-Coder's
  parts are unit-cube normalised rather than millimetre-scaled. A borrowed row is rewritten to
  the harness contract or dropped; it is never trained on as found.
- **Prompt register stays ours.** Both corpora narrate construction steps; §8.11 requires
  beginner requests. External prompts are not imported into the training mix.
- **The teacher loop is a repair loop.** The only published execution-feedback figure found (53%
  → 85% executable) supports generate → execute → typed error → regenerate over single-shot
  prompting. This is the shape of the 100-request teacher pilot, and its output is judged by
  §8.4.1 assertions, not by render similarity.
- **A scene-graph model in our base family is not a shortcut.** The Three.js SFT of Qwen3.5-4B
  has a different target, a visual judge, and no measured transfer to CadQuery. Its transferable
  content is methodological: a fixed output contract, staged corpus growth, family holdouts, and
  reporting first-pass separately from eventual success.
- **Guidance is selected, not imported.** `cadquery-llm-skill` documents real failure modes
  (workplane `centerOption`, index selectors, unclosed wires, `cutBlind` direction, fillet radii)
  but two runnable examples is not a policy, and its anti-boolean rule is stricter than our
  families need.
- **What the published CAD-code systems actually do.** Twelve were surveyed in
  [`docs/research/3d-coder-training-survey.md`](research/3d-coder-training-survey.md). Three
  findings bear on this design. Their SFT corpora span 3.9k to 1M examples, so 3–10k is inside
  the field, not below it. Every mature system adds a verification-driven stage after SFT, which
  §8.3 schedules. And **none of them uses slicer or printability feedback** in training or
  filtering: every published verifier is a CAD kernel, a Chamfer distance, or a VLM judge. That
  absence is either an opportunity or a warning that it does not help, and this project cannot
  tell which until `print-ready rate` (§8.4.1) is measured against the geometry-only label.

**Open blocker, recorded rather than resolved.** The servo fixture is a harness test, not a
verified physical interface: published SG90-class mounting spacing is ~27.5 mm with ~2 mm holes,
while the fixture uses 50 mm and 3.4 mm. No teacher data or eval prompt may be generated from it
until the intended hardware dimensions are settled.

### 8.20 Freeform grading, provenance, and the review loop

Freeform requests need four things the earlier design did not have: a reference, a claim
hierarchy, a review contract, and a unit for a multi-part request.

**1. The reference is the transcript — and it is partly model-authored.** The eval asserts
measured geometry against the numbers that appear in the conversation. That verifies
*obedience*: the code did what the conversation said. It is broader than family specs, because
it works on requests nobody authored, and it is circular in one specific way: the interviewer
announces defaults (§8.16), proposes table values (§8.12), and reads numbers back from sketches
(§8.11). Those numbers land in the transcript, so a naive scheme has the same weights grading
themselves — and it rewards an interviewer that announces *fewer* numbers, since fewer
announcements mean fewer assertions and a higher pass rate.

So assertions are `(value, provenance)` pairs, and the headline is computed only over the strong
tiers:

| Provenance | Source | In headline |
|---|---|---|
| `user_typed` | the user's own message | yes |
| `user_confirmed` | a value the user **supplies** in answer to a question — never one they merely agree to | yes, reported separately |
| `looked_up` | §8.12 row, cited | separate row |
| `vision_read` | a written numeral on a sketch, confirmed | separate row, small n |
| `model_default` | interviewer invention, announced per §8.16 | **never** — reported as `defaulted-share` |

**A number keeps the tier of its origin, not of its ratification.** An announced default stays
`model_default` even when the user agrees to it; a confirmed table row stays `looked_up`; a
confirmed sketch numeral stays `vision_read`. `user_confirmed` requires the user to *supply* the
value. Without that rule the scheme defeats itself, because §8.16's mechanism *is* the
interviewer proposing a number — so every ratified default would enter the headline, which is
exactly what the `model_default` row forbids.

**A repair may introduce no number that is absent from the transcript.** A repair emits a new
program, and nothing in the scheme above would otherwise catch a dimension the model invented at
review time: it would enter an accepted build, be asserted by nothing, and be counted by no
metric. The same rule as the generator's applies at the review stage, and a violation is a
`contract_violation` there.

This is the single most important addition in the redesign: it converts one unfalsifiable metric
into four falsifiable ones and removes most of the incentive to under-specify. It also settles the
"no interviewer-produced JSON" language from the old §8.10 — the model may write a **visible
brief in prose** in the transcript, and the harness still never parses that brief at request
time. Extraction happens offline, for grading only, and its own accuracy is a published number:
extractor-versus-hand-labelled agreement on a stratified sample of at least 50 transcripts.

**Coverage cannot be endogenous.** Under freeform requests a field nobody asked about produces
no assertion, so the part cannot fail on it. §8.2's required-field rule therefore moves from
"assert what the spec contains" to "a required-field checklist per request class", authored by
hand, so that an omission shows up as `unasserted` instead of vanishing.

**2. The claim hierarchy.** The eval's front page is four rows, and the empty one is the point:

| # | Claim | Measured by | Status |
|---|---|---|---|
| 1 | one valid watertight solid | kernel | measured |
| 2 | slices clean, no hard warnings | slicer | measured |
| 3 | obeys the numbers the user stated or confirmed | kernel vs transcript, by provenance | measured per tier |
| 4 | it is the part the user **wanted** | — | **not claimed** |

Row 3 is obedience, not fit: a 4B reads absolute dimensions from a cluttered photo at roughly
6–20% within 10%, so "40 mm between the arms" graded against a transcript says the code obeyed
the user's belief, not that a servo fits inside it.

**3. What the review may see, and what it must emit.** The reviewer receives the transcript, the
measurement JSON, and an **unlabelled** rendered view — never a render with measured dimensions
drawn on it, because `render_labelled_svg` prints the harness's own numbers and agreement with
them would be evidence of nothing. `render.py` produces SVG, which the multimodal GGUF path cannot
consume, so the review path needs a rasterized view at a stated resolution.

Review output needs its own contract, because the generator's contract forbids prose:

> **One** fenced `json` block:
> `{"verdict": "accept" | "repair" | "unclear", "findings": [{"check", "expected", "actual", "basis"}]}`
>
> When `verdict` is `repair`, **exactly one** fenced `python` block follows: the corrected program.

A malformed review block is a `contract_violation` at a new stage: it is reported, and it does not
silently consume the kernel retry budget. `unclear` is a legitimate verdict — forcing 19–27% of
critique mass into accept/reject converts it into noise — and its behaviour is "report, do not
retry".

**4. Controls, because the reviewer is a weak sensor.** Three gates, set before training:

- **Three-condition control, not one.** The reviewer receives the transcript, the measurement
  JSON and an unlabelled render, so "verdict unchanged when the render is withheld" does **not**
  imply neglect — the measurement JSON already carries the quantities being judged, and an
  attentive reviewer doing arithmetic *should* be unmoved. Run three conditions: full,
  render-withheld, and **transcript + program only** (no render, no measurement JSON). Only the
  third separates "ignores the image" from "the image was redundant". Pre-registered threshold:
  full-condition agreement at least 3× the transcript-only floor.
- **Paired review metrics, never one number:** `review-false-approve` (wrong parts passed) and
  `review-false-reject` (correct parts flagged). A reviewer that approves everything has a
  perfect false-reject rate and is worthless, and reporting only one of the pair is how that gets
  flattered. Alongside them: `repair-regression`, `review-noop`, `review-unclear`.
- **`review-silent-failure`** — the runtime reports "reviewed and accepted" while the reference
  numbers disagree. This is the failure the architecture uniquely creates, and it is the honest
  successor to the runtime silent-failure metric that was given up.

With prose now in the output path, `done-precision` returns as §8.4.1 predicted it would:
`P(assertions pass | model claims done)`.

**A seventh baseline arm is required, not optional.** Arm 4 is single-shot, arm 6 is typed-error
retry. Without **arm 7 = SFT + review + repair**, the review's contribution is asserted rather
than measured — the same argument the design already makes for arm 5. Report its delta against
both arms 4 and 6, so review is not credited with work the deterministic loop did; arm 8
(base + review, no SFT) separates "review helps" from "review helps *this* SFT".

**5. The unit of a multi-part request.** One program is still one solid, one run, one receipt.
Above that:

- `job_id` > `part_ordinal` > `run_id`; the job aggregates per-part receipts.
- Carry-over is a **fan-in**: a pin may need bore measurements from two leaves, so receipts record
  `informed_by: [run_id...]`, not a single parent.
- Carry-over text is **verbalized**, never raw JSON — §8.11's register rule forbids JSON prompts,
  and a follow-up written in the same voice as the first turn is in-distribution while an embedded
  JSON blob is not.
- **Cascade invalidation:** if a repair changes any measurement a downstream part consumed, those
  parts are invalidated and re-run, or the job is reported as inconsistent.
- Retry budgets are split and reported separately: kernel retries versus review-driven repairs.
  Mixing them lets `harness-pass@3` average a deterministic-feedback arm with a model-judgement
  arm.

### 8.21 The request corpus: specification, words, verdict

§8.11 argues the training prompt must be in the user's register and must speak the stored numbers.
That argument is now machinery, and the pilot put it through a teacher. Four pieces, each separate
because each can be reviewed on its own:

1. **The sampler** (`partcraft/requests.py`) emits a specification, not a sentence: object, action,
   target, how much geometry is stated (`full` / `partial` / `bare`), mechanism and what it must
   survive, constraints, material, and a 5% class of impossible requests. 54 objects, each mapped
   to an archetype, including everyday vessels so a bottle can be asked for; proportions come from
   the archetype; sizes are continuous whole millimetres; a target's one size is drawn continuously
   between 0.6x and 1.8x its template so a phrase does not repeat 100 times in a 7,000-row corpus.
2. **The renderer** (`partcraft/prompting.py`) turns that into the words. Two rules are enforced by
   an audit rather than by care: the text contains only numbers the specification carries, so no
   derived dimension is ever spoken as if the user said it; and the printer bed is written as
   "250 by 210 by 210 mm" because `A x B x C mm` is a *part envelope* to the dimension checker, and
   a bed written that way would fail every part against the printer it was meant to fit.
3. **The case** (`partcraft/casebuilder.py`) adds identity and tier and keeps the specification
   beside the prompt, because a prompt cannot tell a bracket from a bushing for the purpose of a
   later archetype check. A revision becomes a two-turn case: the request, then what to change
   about the answer. Rendering a revision as one prompt is still refused, because the second turn
   only means anything against the first answer.
4. **The verdict** (`partcraft/request_report.py`) is one of five per case: `passed`, `failed` with
   a reason, `declined`, `ignored_impossible`, or `not_run`.

**Three policies this work settled, which apply beyond the corpus.**

- **Printability is recorded on every attempt and gates nothing.** A right part that will not print
  is a fact about the printer. Repair is separate again: `print_feedback` shows the teacher the DfAM
  warning without letting print readiness decide the verdict. Asking for both was the mistake that
  left wall defects invisible for a whole pilot.
- **A correct refusal is a success.** A request that cannot be met is judged by whether the teacher
  said so. Building the contradiction anyway is its own recorded outcome, not a generic failure.
  Truncation is excluded from "declined" by the finish reason, so a token budget is never read as a
  judgement.
- **The contract must permit refusal before refusal can be measured.** The first pilot scored 0 of
  2 impossible requests as declined, and the cause was the output contract, which demanded a code
  block and nothing else. A teacher forbidden to explain itself will always build the impossible,
  and the metric reads as a model property. Same shape of error as a gate that forbids what it
  measures: check the contract before believing the score.
- **A text-only run carries no image placeholder.** Telling a teacher "I've attached a photo" and
  handing it none produces a completion that improvises around an absent picture; trained on, it
  teaches that attachments carry no information. Slots are rendered only when a picture will be
  passed with the prompt.
- **Every failed check is a repair, and every check that gates must be wired.** Dimension claims and
  archetype shape assertions were both computed and neither was fed back, so a 40 mm part answering
  "about 22 mm across" spent its attempts on printing. A check that cannot cause a repair is a report
  about the harness, not a constraint on the model.
- **A repair names every defect so far.** A model told about one defect fixes it and uncovers the
  next; three attempts then buy three discoveries. The packet carries the history, and a truncated
  reply does not spend an attempt, because being cut off says nothing about capability.

- **A revision is a second request, not a repair of the first.** Turn 2 gets its own attempt
  budget and its own measured claim, because "make it 15 mm taller" is a fresh instruction. What it
  keeps is the conversation: the teacher sees its own accepted program before answering, which is
  the only way the delta means anything. The gate is `revised_size` — the harness knows the
  expected triple, the prompt states only the delta, and the model had to do the arithmetic.
- **A part that has to clear its target is floored by the target, not by its archetype.** A housing
  asked to cover a 19 mm tube was sampled at 21 x 12 x 12 mm; the teacher declined it, and declining
  a request we made impossible is the right answer to the wrong question. A round target needs
  `anchor + 2 x wall` in both cross-section dimensions; a flat one (a drawer front) needs it once.
  This is the same rule as the dimension floor: a request that cannot be met teaches nothing.
- **A revision is judged against the turn it answers, at 8%, not at the gross-miss band.** Turn two
  was checked against turn one's text, so a revision was scored against the size it was asked to
  abandon. When the harness knows the answer — a stated delta or a newly stated size — the tolerance
  is rounding, not drift; 0.6-1.6x passed a 158 mm part answering "about 133 mm across".
- **A follow-up on a part that was never built is never asked.** A revision that fails at turn 1
  stops there; asking what to change about a rejected answer spends a call to learn nothing.

**What the pilot measured, and what it cannot.** 22 cases through a strong cloud teacher, twice,
plus a print-repair probe on the 8 mechanism cases. Geometry 18/22, printable 8/22, mechanisms 1 of
8 printable before repair and 4-5 of 8 after. Four defects in the harness and four in the teacher
came out of it (`docs/research/request-pilot.md`). At n=22 with one seed and a provider that does
not honour the seed exactly, the differences between the last three runs are inside the noise. The
number worth acting on is the mechanism tier's, because it is the ceiling any student trained on
this corpus would inherit.

### 8.22 From curated runs to training rows

§8.21 produces cases and verdicts. A training corpus needs two more artefacts, and keeping them
separate is what makes the row count auditable: the **manifest** says what each case is, and the
**SFT file** says what the conversation looked like.

1. **Manifest** (`partcraft/dataset.py`): one record per curated case — bucket, program, failed
   program and the feedback that named the defect, measurement, print verdict, teacher provenance.
   Buckets are ordered by precedence and report the weakest property actually known, so verified
   geometry that did not slice is `spec_correct_unprintable`, not verified.
2. **Transcript** (`partcraft/sft.py`): a system turn, the user's request, the assistant's answer,
   with `train_on` naming the assistant indices. Four decisions live here rather than in the
   trainer:

- **The system prompt is the runtime prompt**, imported from `partcraft.teacher.SYSTEM`. Training on
  a different one is train-inference skew that stays invisible until deployment.
- **Only assistant turns are trained.** A model trained on its own user turns learns to write
  requests instead of parts.
- **A repair is a transcript, not a pair.** The failed program and the harness complaint both appear,
  because that is what the model sees at inference.
- **A correct decline is a target.** An impossible request has a right answer in prose; a model that
  has never seen a refusal refuses nothing, and a decline recorded as a failure would delete the
  behaviour the corpus is meant to teach.

**Two bugs this work had to fix before any money was spent, both found by asking what a row would
contain.** The manifest paired the *first* turn's prompt with the *final* turn's program, so 12% of
rows taught "answer a request with a change nobody asked for"; a two-turn record now carries
`followup` and `history_program`, and a revision whose first turn produced nothing is skipped rather
than mislabelled. Separately, `AttemptRecord.prompt` recorded the case prompt on every turn, so the
follow-up text existed nowhere in the evidence — an attempt now records the prompt the teacher
actually read. A third surfaced only when the writer was pointed at real evidence rather than
fixtures: runs made before that fix have turn two carrying turn one's text, and the manifest now
refuses such a case instead of building a transcript that asks the same question twice.

**The eval bank is sampled from a disjoint seed and guarded at three levels** — same request key,
same normalized prompt, 0.92 text similarity — with collisions dropped and counted rather than
silently kept or aborting the build. 235 eval cases now exist (60 hand-authored, 175 sampled), 187 of
them open-ended, against a training corpus of the same shape. Measuring a fine-tune's delta on the
12 open-ended cases that existed before would have been measuring noise.

## 9. Risks

| Risk | Mitigation |
|---|---|
| GDN bf16 gradient corruption on sm_86 | §8.6 gate 3; fallback to `Qwen3-4B` |
| The **kernel** cannot detect a wrong-but-valid part | the review's translated verdict, labelled as a model judgement; labelled-dimension render; no "verified" wording; `review-silent-failure` measures how often the pair is wrong together |
| Train–inference skew | SFT data uses the same system prompt and output contract as the runtime |
| Silent failures inflate results | Eval grades against hand-authored references while the runtime reports only validity/printability; the gap between them is measured, not hidden |
| Over-filtering teaches nothing | Keep valid-but-wrong negatives; gold is execution-checked, not geometry-perfect |
| Teacher data inherits its own blind spots | Include a 2–5k strong-teacher gold subset; report divergence on the frozen set |
| Tier 4 fails to improve, or regresses | Expected, not a failure — reported as the fine-tune's boundary (§8.16) |
| Model inherits style but not flexibility from narrow SFT | Tier 4 measurement; 10% general replay; report per-tier, never aggregate only |
| Rented instance lost mid-run | Push adapters, eval JSON, and traces to remote storage continuously |
| Evidence invisible to readers | In-repo `results/` from phase 0 onward; every README claim cites a table (§8.18) |
| Scope creep outrunning the plan | Any §8.11–§8.18 feature enters the phase table, budget, and risk table or it is not in scope |
| Unmeasured capability claims (sketch reading, decomposition) | Phase-gated preflights run before teacher spend, because the text-only fallback is no longer available for the primary photo modality; decomposition conversations are in the SFT mix (§8.17) |
| License taint | README states non-commercial provenance; per-row license filtering in the corpus |
| 2026-dated sources are unverified | Depend on measurements we produce locally; cite external numbers as directional only |
| Slicer profile/CLI drift skews print metrics | Pin slicer version + profile, hash both inputs, re-baseline on any bump |
| "Slices clean" ≠ printable | Keep slicer warnings verbatim; optional small set of physical calibration prints, out of pocket |
| Packed-sample GDN state leakage corrupts SFT | Packing off by default; explicit-boundary collator + unpacked control if ever enabled (§8.3) |
| Stack version drift (TRL/fla/transformers) | Pinned versions logged in run receipts; fla 0.5.2 forbidden |
| Overfitting on 6–10k rows | Checkpoint selection on blind held-out CAD success, not training loss |

## 10. Left to the builder

- The exact CadQuery whitelist (which API calls the data pipeline permits).
- Whether to use `build123d` for the executor's assertions (explicit objects make checks easier)
  while the model still emits CadQuery.
- Whether tier 3 is worth including at all, or only as a documented failure case.
- The physical dimensions of the servo fixture (§8.19) — now scheduled, because §8.4's canonical
  eval prompt and the sampler-expressibility test both block on it. Settle it in phase 0 or drop
  the servo motif from the eval.
- Repo layout, CLI surface, and the viewer.

## 11. Evidence posture

Research artifacts (ten briefs, ~2,300 lines) live outside the repo in the session artifact
directory. Several cited papers are 2026-dated preprints with author-reported numbers on
non-comparable protocols; they support *relative* conclusions (kernel feedback beats visual
judgment; specialized models beat general VLMs; reliability collapses with feature complexity;
deterministic slicers beat LLM-authored toolpaths; structured pre-print questions demonstrably
cut novice failures; BF16 LoRA beats QLoRA/full-FT at this scale; packing on hybrid models is
a silent-corruption risk; 8-bit quantization is essentially free for code) and are not quoted
as hard numbers. Where a number is a vendor claim, it is labelled.

### 8.23 The judge is an instrument, and instruments drift silently

The print judge slices with PrusaSlicer under `partcraft/profiles/partcraft-default.ini`. That file
began with a preset header, `[print:partcraft-default-0.4mm-PLA]`. PrusaSlicer's `--load` ignores a
file whose keys sit under a preset header, and **says nothing**. Every verdict of the first corpus
run was therefore measured against factory defaults:

| setting | profile says | the slicer used |
| --- | --- | --- |
| bed | 250 x 210 | 200 x 200 |
| infill | 100% | 20% |
| supports | enabled | disabled |
| layer | 0.20 mm | 0.30 mm |

A wrong verdict is not distinguishable from a right one by looking at it: `print_ready: false` with
`hard_warnings: ["PrusaSlicer stability: Floating bridge anchors"]` is exactly what an unprintable
part produces. The bug was found by reading the G-code header, not the verdict.

Consequences, and the policy that follows from them:

- **A profile test asserts the instrument against its own output.** The profile is parsed, a 220 mm
  part is sliced, and the G-code header must match the profile. 220 mm fits the bed we declare and
  does not fit the factory bed, so the test fails on both counts if the profile is ignored again.
  The pre-existing oversized-part test could not catch this: 260 mm is too big for either bed.
- **A recorded verdict is not rewritten; it is corrected alongside.** `scripts/rejudge_prints.py`
  re-executes each program whose verdict was recorded, re-slices it with the profile as it stands,
  and writes old-versus-new. `build_sft.py --rejudged` applies the correction when the manifest is
  built, so the correction is reproducible and the history stays auditable. Attempts already carry
  `profile_sha256`, so corrected and uncorrected evidence stay separable in the report.
- **The direction of the flips is the evidence.** 409 attempts re-judged: 98 flipped, all 98 to
  printable, none the other way; case-level print rate 42% -> 63%. A correct profile can make an
  over-strict verdict lenient. It cannot invent a defect, and it did not: what remains unprintable
  keeps its verdict on wall thickness (0.06-0.50 mm), which no profile influences.
- **A preference pair whose complaint is an artifact teaches the wrong lesson.**
  `scripts/rejudge_pairs.py` re-judges both halves of every print pair and keeps it only when the
  rejected program still fails and the chosen one passes. 53 print pairs -> 20 kept; 33 were
  teaching the student to avoid a defect that did not exist. Non-print pairs (execution, dimension,
  archetype) are untouched: those verdicts come from the kernel and the prompt, which no slicer
  profile can change.
- **The cost is measurable.** `print_feedback` spent 108 teacher attempts chasing stability warnings
  raised by a profile with supports disabled. That spend bought no rows, because a
  `spec_correct_unprintable` case was already a training row.

### 8.24 A per-request wall floor

`minimum_wall_mm = 0.8` is the minimum printable *wall*. A living hinge is a compliant mechanism
whose leaf thickness is the entire design, and PLA hinges are printed at 0.3-0.5 mm; judging one
against the wall floor fails the feature that was requested, and the repair that follows thickens
the leaf until it stops bending. A repair loop with a wrong threshold does not converge on a better
part, it converges on a part that no longer works.

So the floor is a property of the request: `_wall_floor_for` reads the case's own words and passes
0.4 mm when the request asks for a living hinge, the profile default otherwise. The floor travels
to the process that measures (`PARTCRAFT_MIN_WALL_MM` in the worker's environment) and is recorded
in the verdict as `minimum_wall_threshold_mm`, so a reader can see which floor judged the part.

### 8.25 What the corpus turned out to contain

The first full corpus: 1,000 sampled requests, curated by two teachers against the same deterministic
judges, sliced with a profile that was wrong for the first 265 cases and then fixed (§8.23).

| stage | count |
| --- | --- |
| cases curated | 1,000 |
| manifested (complete, deduplicated, servo-free) | 995 |
| **SFT rows** | **647** |
| two-turn revisions | 59 |
| repair rows | 50 |
| preference pairs (after rejecting artifact complaints) | 166 |

Bucket mix, and each one is a claim the harness verified: 518 `prompt_verified`, 101
`spec_correct_unprintable`, 28 `refused_correctly`; excluded 161 `execution_only` (ran, nothing
checked), 101 `failed`, 63 `valid_but_wrong`, 23 `ignored_impossible`.

Tiers came out 194 / 264 / 189 across simple, medium and mechanism. That balance is not luck: the
bank is ordered by tier, so the first run of 265 cases was 100% mechanism requests, and only letting
the client continue into tiers 1 and 2 made the corpus trainable on the requests most users actually
type.

41% of the corpus tokens carry loss. The rest is system prompt, request, and the failed attempt a
repair is bound to -- context the model must read, never imitate.

**Printability, measured after the profile fix:** 445 of the 647 rows are print-ready, 95 are not,
107 have no verdict (the slicer was unavailable or the case is a decline). Before the fix the same
corpus reported 42% print-ready; the corrected figure is 63% of judged parts.

**Base arm on 235 frozen eval cases:** 73.2% valid solids, 78.7% prompt-spec pass, 82.4%
print-ready, 4.33M completion tokens, p50 103 s and p95 488 s per case. Of the failures, 48 are
contract violations -- a reply with no fenced block, usually because the model explained instead of
answering. That number is why a midtrain was rejected: the API is not the bottleneck, the output
contract is (see §8.26).

### 8.26 Why this project does not need a midtrain

A midtrain teaches a domain's vocabulary before the task. Its fuel is unlabelled tokens, usually
hundreds of millions. The whole corpus -- every program in 1,000 cases -- is about 500k tokens.

The measurement that settles it is the *cloud teacher's* failure histogram, and it is worth being
precise about whose histogram it is. `deepseek-v4.1-flash` scored 73.2% valid solids on 235 frozen
cases with three `api_hallucination`s, 48 contract violations and 8 invalid solids: a model that
already writes CadQuery, failing on the output contract and on dimensions.

That is not the student's histogram. `Qwen3.5-4B` on the same bank executes 6.0% of programs, with
122 API misuses and 49 invented arguments (measured 2026-12-06, see
`docs/research/finetune-run-1.md`). The student does not write CadQuery yet. That is the gap SFT
closes -- it took execution to 58.7% -- and it is also why no amount of midtraining on code would
have been the efficient fix: the 647 verified transcripts teach the API in one epoch, and the corpus
is still three orders of magnitude short of what a midtrain wants.

The second stage worth paying for is DPO on the 166 pairs, which targets exactly the distinctions
the harness measured -- unprintable versus printable, executed versus failed -- rather than a generic
prior over the library.

### 8.27 What the first fine-tune actually bought

Measured on 235 frozen cases, judged on the rented box with the same kernel and slicer that judged
the corpus: **execution 6.0% -> 58.7%, 125 wins to 1 loss, McNemar p < 0.0001**. Full run report in
`docs/research/finetune-run-1.md`. Four things about that number are worth keeping.

**The shape of the failure changed, not just its size.** The base model's 122 API misuses became 37,
and its 35 missing code blocks became 2; at the same time kernel exceptions rose from 11 to 23 and
invalid solids from 2 to 26. The fine-tune moved the model from "cannot call the library" to
"builds the wrong solid". A benchmark that only reported a pass rate would have hidden the second,
which is the one the next run has to fix.

**A conditional rate is not a rate.** Geometry and print-ready can only be scored on a program that
executed, so with a base arm at 6% those metrics are measured on 11 and 12 paired cases. The base
arm's 72.7% geometry pass is the survivor rate of its own filter, and quoting it beside the tuned
arm's 100% would be a lie of arithmetic rather than of intent. Hence `compare.py` now distinguishes
*unavailable* from *failed* and reports `n` on every row.

**One code name was hiding two failures.** 34 cases recorded as `contract_violation` were programs
with no code block; 122 recorded under the same name were well-formed programs that called CadQuery
wrongly. The `stage` field separated them all along. `compare.failure_breakdown` reports
`(code, stage)` pairs so a format failure can never again be counted as an API failure or the
reverse.

**The 4096 OOM was never a hardware limit.** `Qwen3.5-4B`'s vocabulary is 248,320, not the 151,936 of
its predecessors, so stock cross-entropy materialises about 12.2 GB of fp32 intermediates at 4096
tokens -- which is the entire gap between fitting and not fitting on a 15 GB card. Chunking the loss
is the fix and needs no second GPU. The lesson generalises: when a training run OOMs, measure the
loss path before renting hardware.

### 8.28 The measurement can be wrong in ways the model cannot be

Four defects found on 2026-12-07, each of which had already been written into a number. They share a
shape: the harness recorded one thing and did another, and the difference was not visible from any
output the report printed.

**Decoding that was recorded but never sent.** `arms.py::teacher_for` constructed a `TeacherConfig`
without `temperature`, so it used the client default of 0.2 while every `arm.json` recorded 0.0. The
comparison of a repair arm against a single-shot arm was therefore not a comparison of two decoding
strategies; it was two samples. The retry loop's "effect" on print-readiness was 80 vs 71 with
McNemar p = 0.328 — nothing. A settings block in a report is a claim about the request; the only way
to keep it honest is to read it back off the client object in a test.

**A repair loop that could only repair a crash.** `run_case` broke as soon as `execution.ok` was
true. A program that ran and was the wrong size, the wrong shape, or unprintable was never retried,
and the feedback packets that name those defects were unreachable. Executing is not being right, and
the loop now asks the repairer whether anything is left to fix.

**An absence scored as a failure.** `_end_to_end` mapped `None` to `False`, so 44 of 235 cases with
no assertions and no prompt checks counted as wrong parts. That put a ceiling of 79% on the metric
for a bank whose perfect oracle could not do better. A program that never ran is still a failure; a
case with nothing to check against is unscored, and the table now says how many.

**A refusal scored as a contract violation.** The refusal record lives on attempts, and the scorer
read it from the top level, where it never was. The six impossible cases in the bank therefore
punished the only correct answer. The harness's own rule — a correct refusal is a success — was
implemented in `evaluation.score_case` and never reached the table.

The general lesson for this project: a deterministic judge removes disagreement about *what the
answer is*, not about *whether the pipeline measured it*. Every claim needs a test that fails when
the wiring changes, because the wiring is where the errors were.

### 8.29 A GGUF is a claim about a runtime, not just a model

The first GGUF conversion produced a file that no installed llama.cpp would load, in two different
ways, and both were invisible until the file was put in front of a loader:

* **Tensor layout is a version.** Master's converter fuses `ssm_beta` and `ssm_alpha` into one
  tensor; the installed build predates the fusion and looks for the split names. The same weights,
  two file formats, and no error message that mentions versions.
* **Metadata can declare layers that do not exist.** The checkpoint's config names
  `Qwen3_5ForConditionalGeneration`, which bypassed the converter's "text model, no MTP head" guard,
  so the file declared 33 blocks for a 32-layer model. The loader then asked for `blk.32.attn_norm`
  and refused the file with a message about a missing tensor rather than a wrong block count.

The lesson is the same one the benchmark taught: a file that "is the model" is really a set of
agreements between a converter and a runtime, and the disagreements only surface at load time. So
the local-serving recipe records the runtime generation it was verified against, and a conversion
without a successful load is not counted as done.

Two further facts are worth keeping in the design rather than in a chat log:

* **Context is cheap here.** Qwen3.5 is hybrid — 24 Gated DeltaNet layers and 8 attention layers —
  so only the attention layers pay KV per token. 64k fits an 8 GB card at 6.6 GB; 128k does not.
  The model declares 262,144.
* **A projector makes the server multimodal, not the model.** `--mmproj` attaches a vision tower to
  our text weights and the encoder genuinely works: given a render, the model described it correctly
  and wrote a program from it. The program was wrong about the part's wall and thread, because the
  LoRA is `all-linear` over the layers that consume those embeddings and was trained on 647
  text-only transcripts. Capability we never trained must not appear in a card as capability we did.
