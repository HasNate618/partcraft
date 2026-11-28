# Text-to-CAD student model — design

Date: 2026-11-25
Status: draft, pending review
Repo: `PartCraft` (empty at time of writing)

---

## 1. Intent

Build a small local model that turns a described part into a real, editable CAD file, and
measure honestly how often it succeeds.

The point is portfolio material for an AI/ML role, and the domain is chosen because it has
**exact oracles**: the CAD kernel can tell you whether the output is a valid solid, and a slicer
can tell you whether it is printable. At *request* time those are the two judges — the runtime
reports measured facts and claims nothing more (§8.10). At *eval* time the kernel goes further
and checks output against hand-authored reference dimensions, because that is the only place a
numeric reference exists. The project is about verifiable post-training — data curation,
filtering, evals, failure attribution — rather than demo polish.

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
independent kernel against an interviewed, perturbable spec — with honest failure
attribution no vendor chat exposes. That is this project.

## 2. What it is

The user experience is one freeform chat and one artifact.

**Runtime (four steps, no schema, no extraction, nothing the user fills in):**

1. **Chat.** The user describes the part in their own words. The same model (system prompt
   only, never trained) asks clarifying questions in plain conversation. The transcript *is*
   the prompt — the numbers the user gives are already in it.
2. **Generation.** A LoRA-tuned `Qwen3.5-4B` receives that conversation and emits exactly one
   CadQuery Python program.
3. **Execution, measurement, retry on kernel failure.** The program runs in a sandboxed
   subprocess under OpenCascade. The harness records validity, solid count, bounding box,
   volume, face/edge counts, and analytic cylinder radii/axes/centres — as JSON, not prose.
   Kernel, syntax, import, API, invalid-solid, and timeout failures retry with a typed error
packet (≤3 attempts). A part that runs
   clean but is dimensionally wrong is **not** detected at runtime (see §8.10).
4. **Print check.** The solid is exported to STL/3MF and judged by a second deterministic
   oracle: a pinned headless slicer (PrusaSlicer CLI) plus DfAM checks derived from our own
   measurements. The verdict is JSON — print time, filament, support material, warnings. The
   student translates that JSON into plain language; it never originates a printability number.

**Offline (where the numbers live), not part of the runtime:** a data pipeline that samples
numeric specs to generate and filter training data, and a frozen eval set of hand-authored,
number-bearing prompts used to grade every model variant. Both own their reference numbers
outright, so neither needs the runtime to extract anything.

The artifact ships as a runnable CLI plus a frozen eval plus a writeup; the beginner-facing
surface is §8.8. Weights are a component, not the product.

## 3. Goals

- **G1** A student that writes CadQuery for a narrow, explicitly parameterized family of
  prismatic parts, with validity and printability measured by deterministic judges.
- **G2** A harness where the CAD kernel and the slicer — not a language model — are the judges
  of record.
- **G3** A reproducible data pipeline: sampled numeric specs → teacher generation → kernel
  filtering against those numbers → three buckets (gold, valid-but-wrong, invalid) → SFT, with
  the measurement JSON retained per sample. Numbers are mandatory here and exist by
  construction.
- **G4** An eval that counts failures honestly, with every headline metric defined in §8.4.1:
  invalid, timed-out, and contract-violating outputs count as failures; single-shot and
  after-retry results are reported as separate numbers, never merged. Correctness is graded
  against hand-authored eval specs, which is the only place a numeric reference is needed.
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
- **Runtime correctness assertions.** v1 does not extract or machine-check the user's requested
  numbers at runtime; a part that builds incorrectly is not detected by the system (§8.10).
- AI-generated gcode and AI-authored slicer profiles. The slicer is a deterministic judge; the
  best published result that lets an LLM touch profiles (AutoSlice, 2026) needed pinned
  profiles, schema validation, and hardware-specific print validation to work at all. Our model
  explains the slicer's verdict; it never writes toolpaths or settings.
- General part decomposition. v1 parts fit the bed as one piece. Named multi-component output
  (an L-bracket as two plates with dowels) is a documented extension, not v1.
- In-process print monitoring or print rescue. A real category (LLM-3D Print, 2025) but it needs
  instrumented hardware; wrong size for this project.
- Training the interviewer.
- Reinforcement learning at scale. GRPO is recorded as infeasible at this budget (§6.4). A
  3-step smoke test is allowed and must be labelled as a toy.
- Commercial licensing. The available data is non-commercial; the weights inherit that.

## 5. Anti-goals

Things that would make this a failure even if it technically runs:

- Headline metric is IoU/Chamfer against one reference mesh. Multiple valid feature trees
  produce the same solid; a single-reference similarity score is not the goal.
- Discarding non-executing generations from the metric. This is the most common way published
  numbers flatter themselves and it is the first thing a strong interviewer probes.
- A vision-language model as judge of record. Measured VLM render critique is ~64–68% accurate
  with 19–27% "Unclear".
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

Planned split, from measured/extrapolated transfer throughput (~300–700 tok/s at 2k tokens):

| Item | GPU-hours | Cost |
|---|---|---|
| Harness, executor, eval (CPU only) | 0 | $0 |
| First-hour GPU gate sequence | 1 | $0.47 |
| SFT, 10k examples × 2k tokens | ~14 | ~$6.60 |
| Eval sweeps + inference | ~2 | ~$1 |
| Teacher data generation (phase 2) | 0 | ~115M tokens, §6.2.1 |
| **Total GPU spend** | ~17 | **< $15** |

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

- **fits:** BF16 LoRA at 2k tokens lands at ~8–12 GB reserved on 15 GB
- **format:** a configurable thinking budget matches the plan-then-code contract
- **fallback:** `Qwen3-4B` is a drop-in replacement if the gradient gate fails (§8.6)

The preference is cohort familiarity: Qwen3.5 is the current small-model generation. Two
arguments are deliberately *not* made. The vision tower is unused for *training and generation*
(§8.3); it is used only by the phase-gated interviewer pass (§8.11), never as a judge. VLM-as-judge
is an anti-goal (§5). "Strong coding for its size" is an unverified vendor claim (§11). The
choice stands or falls on the gradient gate below.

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
| 4 | Render-critique loop | Useful diagnostic, weak as proof |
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
               system prompt only, never trained)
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
| `spec_mismatch` | valid watertight solid that fails ≥1 reference assertion. Eval-only: it is recorded, never used to trigger a runtime retry (§8.10) |

`print.intent: false` skips the print judge — the part may be headed for machining, or the
user may just not want the verdict. This offline print preference is never recovered from a
runtime conversation; runtime print behavior is a product setting, not spec extraction.

The fixed taxonomy has seven runtime classes and one eval-only class. It intentionally has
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

- Base `Qwen3.5-4B`, text-only head (do not load the vision tower), **BF16 LoRA** — confirmed
  by the method audit: full FT needs ~64 GB of optimizer state (impossible on 15 GB); QLoRA
  is quality-comparable but ~2× slower and its memory savings are unneeded; DoRA/rsLoRA
  failed a 1,000+-run multi-seed audit on small models; higher ranks buy little at this data
  scale (a Qwen3.5-4B sweep: r=128 only ~0.002 NLL better than r=16).
- `r=32, alpha=64, dropout 0.05`; try r=64 only if held-out CadQuery metrics improve.
- **Targets (corrected for the hybrid architecture):** attention `q/k/v/o_proj`, MLP
  `gate/up/down_proj`, **and the GDN layers' `linear_attn.in_proj_qkv`, `in_proj_z`,
  `out_proj`** — 24 of 32 layers are GDN, so attention-only targeting adapts a minority of
  the network. No embeddings or `lm_head` (248k tied vocab: breaks weight tying, costs VRAM,
  blocks fused loss).
- LR 1e-4 cosine, 3% warmup, seq 2048, effective batch 16 (micro 1 × accum 16), `adamw_8bit`,
  gradient checkpointing, fused/chunked cross-entropy (the 248k-vocab logits are a memory
  trap at 2k), 2–3 epochs.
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
60%  teacher gold, harness format          learn the skill
20%  repair pairs, typed kernel error      learn the loop
10%  valid-but-wrong negatives             learn discrimination
10%  general / tool-call mix               protect capabilities outside CAD
```

Two rules: train on the **exact** system prompt and output contract the harness uses at
inference (train-inference skew is the most likely silent failure of the whole project), and do
**not** train only on the harness's own traces (self-distillation caps you at the harness ceiling).
A third follows from the corpus audit: no external row enters this mix unmapped — fenced block,
`result`, and millimetre scale are normalised first or the row is dropped (§8.19).

### 8.4 Eval

**Input form.** The frozen eval set is a list of **hand-authored prompts with their reference
numbers attached** — the model receives the prompt as plain text (exactly the form a user's
conversation produces), and the harness grades the output against numbers we wrote down when
authoring the prompt. This is the only place a numeric reference is required, and it costs
nothing: the reference is static text in the repo, not extracted from anything at runtime.

- **Frozen set:** 60–100 hand-authored prompts, split into four tiers: tier 1 blocks/plates/
  holes; tier 2 L-brackets/slots/hole arrays; tier 3 one loft (reported as a documented failure);
  **tier 4 two-turn revision** — build an archetype with no dimensions, then revise it with known
  numbers (§8.16). Tier 4 is gradeable precisely because the *revision* carries reference values.
- **Comparability set:** one public split (CADPrompt or the Text2CAD test set), so one number
  can be placed next to published work — with protocol differences stated, including that
  published work often drops non-executing outputs.
- **Noise floor:** repeat the eval ≥3 times and report variance; disclose any prompt used during
  development.
- **Sketch subset (~10–15 hand-drawn or photographed sketches), graded separately.** Pass rates
  here are expected to be low and are reported as such. The metric that matters is
  `interview-missing-recall`: given a sketch that omits dimensions, did the interview ask for
  the values actually needed? A system that asks well and builds from an answered sketch is
  working even when its sketch-reading is poor — and that distinction is the point of grading it
  apart from the text tier.
- **The canonical servo mount is a tier-2 prompt, not just a motif.** The §8.11 example is
  hand-authored once as a full eval prompt with its reference numbers (gap 40, hole centres
  50, base hole per the resolved `<size>`), and it doubles as a **sampler expressibility
  test**: spec → generated geometry → measured gap and hole spacing match within §8.4.1
  tolerances. If the sampler cannot express the project's own mascot request, the model cannot
  learn it and the eval cannot grade it — so this test runs in phase 1, before any teacher
  tokens are spent, and its failure blocks phase 2 rather than degrading a headline silently.

#### 8.4.1 Metric definitions

All metrics are over the frozen set of `n` specs. Invalid, timed-out, and contract-violating
outputs **always count as failures**; nothing is dropped.

| Metric | Definition |
|---|---|
| `exec-rate` | fraction where the program ran and produced a non-null shape |
| `single-shot-pass` | fraction where **one** generation matches the eval prompt's reference numbers within tolerance. This is pass@1; there is no retry in this arm |
| `harness-pass@3` | fraction where the harness succeeds within 3 attempts for repairable runtime failures (syntax/import/API/kernel/invalid-solid/timeout — dimensional mismatch does not trigger a retry at runtime, §8.10). Reported separately, never merged with the above |
| `spec-pass \| exec` | fraction of executing outputs that match the eval reference; the complement is "valid but wrong" |
| `invalid-rate` | fraction failing at or before `invalid_solid` in §8.2's taxonomy |
| `silent-failure` | **measured in the eval only:** fraction where the runtime's user-facing report says success while the eval's reference numbers disagree. At runtime nothing compares the part to the user's numbers, so the CLI's honest claim is "built, valid, printable" — and this metric quantifies how often that claim coexists with a wrong part |
| `unasserted` | eval prompts where ≥1 reference assertion could not be evaluated. Reported as a count, never as a pass |
| `interview-missing-precision` | on free-text requests with a known-required missing field, fraction where the interviewer never asks. Lower is better |
| `interview-missing-recall` | fraction of required missing fields the interviewer actually asks for |
| `print-ready rate` | of the frozen-set specs with `print.intent`, the fraction whose STL slices clean with zero hard warnings (bed fit, floating features, sub-minimum walls). Slicer output is the source, never the model |
| `support overhead` | median support-material grams at the best orientation, as a share of part grams. A proxy, labelled as one |
| `p50/p95 latency`, `VRAM`, `$/accepted part` | measured per run; `$/accepted part` uses the actual invoice, not list price |

**On "done precision".** The generator's output contract (§8.2) forbids prose, so the model
makes no completion claim — and a metric with no source signal is not a metric. This is a
deliberate choice: banning prose removes the class of unbacked claims that the published
silent-failure work measures, at the cost of not being able to measure it on the generator.
Claim quality is therefore measured in the eval, where a reference exists: `silent-failure`
(runtime says printable while the reference disagrees) and, for the interview half,
`interview-missing-precision`. If a later version re-admits runtime assertions or prose,
`done-precision` returns as `P(assertions pass | model claims done)`.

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

Arm 5 exists specifically to isolate the project's central claim. Without it, "kernel feedback
beats nothing" is untested and "typed errors beat blind resampling" is unmeasured. Below ~7B the
literature suggests blind resampling may win, so this arm is expected to be informative either
way.

#### 8.4.2 Precision and deployment tables

Two tables, never mixed into one number.

**Primary table (the claim).** BF16 base vs BF16 merged-LoRA, both served **identically** —
both in vLLM (`--dtype bfloat16 --language-model-only --max-model-len 8192 --enforce-eager
--gpu-memory-utilization 0.85`), or both as BF16 GGUFs in one pinned llama.cpp build; never
one engine per arm, which confounds kernels and tokenization with the training effect.
Greedy decoding, same prompts, 3 repeats; report pass counts with Wilson 95% intervals and
**paired flips** (how many specs changed base→SFT; McNemar or bootstrap) rather than a bare
delta, because at n≈100 a 1–2 point difference is noise. No speculative decoding in any
measured arm.

**Deployment table (the artifact).** For each of base and SFT: Q8_0 / Q6_K / Q4_K_M rows in
one pinned llama.cpp build, both models quantized identically, each row compared to *its own*
BF16 number, with file size, build hash, tok/s, and imatrix provenance. Labelled deployment
quality checks, not training evidence — base-BF16 vs SFT-Q4 is never the headline.
Published evidence says 8-bit is essentially free for code and 4-bit usually within noise,
but nobody has measured a fine-tuned hybrid 4B on a kernel-judged CAD task, so this table is
a genuine measurement, not a formality.

### 8.5 Phases and gates

| Phase | Work | Cost | Gate to proceed |
|---|---|---|---|
| 0 | Executor, measurement JSON, sandbox, kernel-error retry, STL export + pinned headless slicer as print judge, labelled-dimension render, **cross-request measurement carry-over (§8.17)** | $0 | 20 hand-written CadQuery scripts execute, measure, and slice; a known-bad script is caught by the kernel; a known-unprintable one (0.4 mm wall) is caught by the print judge; a follow-up request can read a previous run's measurements |
| 1 | Spec sampler, frozen eval set (prompts + reference numbers), baselines (base model, teacher prompt) | $0 + teacher tokens | Prompted teacher scores well enough (≥70% tier 1) that the task is real |
| 2 | Data pipeline: teacher generation → filtering → three buckets | teacher tokens | ≥3k gold, ≥1k repair pairs, with measurement JSON attached |
| 3 | SFT on Qwen3.5-4B | ~$7 GPU | **Adapter gate** (below) |
| 4 | Conditional: repair adapter / router; **+ §8.11 vision preflight (20 sketches) and interview metrics base-vs-LoRA** | ~$5 | Vision preflight passes or the sketch path ships text-only; interview precision/recall does not regress after SFT |
| 5 | Demo (CLI + viewer, beginner surface §8.8), in-repo `results/`, 60-second demo script (§8.18), physical prints, GGUF, writeup | $0 + a few $ filament | Reproducible from a clean clone in <5 commands; every claim in the README has an in-repo table behind it |

**Phase 3 → 4 gate.** Phase 3 trains the repair pairs as part of the first SFT — they are free
data, since the executor already produces them. Phase 4 is a *second-stage adapter focused only
on repair*, and it is built only if both hold:

- **(a)** in the SFT model's failure set, `kernel_exception` + `invalid_solid` together account
  for **≥50% of failures** (§8.2 taxonomy). Note `spec_mismatch` is deliberately absent: with no
  runtime assertions it produces no retries, so it cannot be a repair-adapter target.
- **(b)** arm 6 (`SFT + typed-error retry`) beats arm 5 (`SFT + naive retry`) on the same frozen
  set, i.e. typed feedback already demonstrably helps before we spend GPU time teaching it.

If (a) or (b) fails, skip to phase 5 and report the harness result. If the **prompted base model
already reaches ≥80% on tier 1**, the SFT delta is uninformative: report that plainly, and pivot
the model work to whichever failure classes remain rather than to tier 1.

### 8.6 First-hour GPU gate

Run before committing any remaining budget:

1. `nvidia-smi` + `torch.cuda.get_device_capability()` — must be (8,6), bf16 True. If it reports
   a T4 (sm_75, bf16 False), stop and use `Qwen3-4B`.
2. Pin a known-good stack: current `unsloth`/`unsloth_zoo`, `transformers>=5.8`, `trl>=1.18`,
   `fla>=0.6.0`, `causal-conv1d`. Explicitly avoid `fla==0.5.2`.
3. **GDN gradient parity, at the training sequence length.** fla issue #1598 is still open
   with **no published sm_86 result** — this gate is the first measurement on that hardware
   class. Use the issue's script pattern: grads enabled on layer-0 and layer-30
   `linear_attn.in_proj_qkv` plus the last `self_attn.q_proj`, 2,048 tokens (the SFT setting —
   Triton chunking differs by length), swap `m.torch_chunk_gated_delta_rule` between the fla
   dispatch and its `__wrapped__` PyTorch reference, compare against a float32 reference.
   Pass = cosine ≥0.99 **and** two repeats agreeing within 1e-3; A/B TF32 flags and fla 0.6.0
   vs no-fla. Near-zero or negative cosine at layer 0 with clean late layers is the smoking
   gun. Fail → the pure-PyTorch GDN path is confirmed correct in BF16 at ~2.9× slower
   training: use it rather than abandoning the model, or fall back to `Qwen3-4B` if the
   wall-clock cost is unacceptable. Also watch the first 20 steps of gate 4: a loss curve
   that is flat or non-decreasing while other layers move is the signature of corrupted
   early-layer gradients.
4. **SFT smoke:** 20 steps. Pass ≥300 tok/s steady, ≤13 GB reserved, monotonically decreasing
   loss outside the first few steps, and coherent samples. A one-step cosine check cannot
   certify thousands of accumulated steps; the loss curve is the second half of this gate.
5. **GRPO smoke** (optional, labelled toy): `num_generations=2`, 3 steps with the real CadQuery
   reward. Expect ~300 s/step; this documents the infeasibility claim rather than producing a model.

### 8.7 Deferred: agentic tool use

A version where the model calls `execute`/`render`/`measure` itself is deliberately out of scope.
It needs multi-turn traces, tool-schema formatting, and credit assignment across turns, and small
models are measurably poor at it. In v1 the harness owns the loop and the model is a pure code
generator. Tool-calling is preserved as a **regression test** (20–30 prompts before and after
SFT), reported as a delta either way.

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
  with their own eyes that the part is the size they asked for. This is the only correctness
  check on the runtime path, and it is a human one — deliberately (§8.10).
- a plain-language verdict: "Prints in 4 h 20 m, ~$2.14 of PLA, one warning: a 0.6 mm wall.
  Rotate 90° to halve the supports?" Every number traces to a judge JSON.
- exports: STEP (editable), STL/3MF (printable), the CadQuery program itself (parametric).
- **wording guardrail:** the CLI may say built / valid / printable / these are its measured
  dimensions. It may not say verified, correct, or matches your request.

Rationale from the novice-print literature: 41% makerspace failure rates with ~26% of failures
designer-caused (Song & Telenko, 2019); 73% of novice study parts had defects (Budinoff &
McMains, 2021); a structured pre-print checklist cut failures roughly in half (Purdue, 2016).
The interview automates the checklist; the print judge makes printability enforceable. The
*design-intent* half of that checklist is left to the user's eyes on the labelled render.

### 8.9 Shipping a GGUF

llama.cpp supports the `qwen35` hybrid architecture (merged 2026-02; `GATED_DELTA_NET` op
since b8233; community quants of our exact model exist), but the support is young: pin a
build past the 2026-09-30 LoRA-converter fix (#28324) and the 2026-11-04 bf16 merge fix
(#31609), record the commit hash, and smoke-test every artifact through the real CadQuery
harness before publishing. Pipeline:

1. Merge the PEFT adapter into the **BF16** HF base (never into an NF4/QLoRA base).
2. Convert to BF16 GGUF (`convert_hf_to_gguf.py`; `--no-mtp` / `--no-lazy` if the known MTP
   block-count or `_reorder_v_heads` crashes appear).
3. Build the imatrix on code-heavy text that does **not** contain eval prompts.
4. Quantize once from the single BF16 source: Q8_0 (the recommended download), Q6_K, Q4_K_M.
5. Validate each artifact in `llama-server` on CUDA (not Mac/Vulkan/SYCL — open corruption
   reports for this architecture), 3 smoke prompts through the harness, then publish with
   SHA256, size, and build id.

Ships: merged GGUFs (primary), the PEFT adapter (optional re-merge path), and the §8.4.2
deployment table. Never requantize a quant; never estimate what can be measured.

### 8.10 What was deliberately given up

This is the honest ledger for the decision to run without runtime assertions.

**Gained:** no schema, no extraction call, no interviewer-produced JSON, no tolerance
tuning at request time, and a smaller phase-0 surface. The user's words are the prompt, once.

**Given up, with the cost named:**

1. **Retry on wrong dimensions.** Kernel and syntax errors still retry with typed packets, and
   that is the majority of the fixable failure mass. But a valid, watertight, *incorrect* part
   does not trigger a retry, because nothing compares it to the request. Research consistently
   finds this the dominant failure mode — models recover coarse shape and miss parameters — so
   this is the single largest quality cost of the decision.
2. **Runtime "matches your request" claims.** The product can promise printable, not correct.
   §8.8's wording guardrail exists so the CLI cannot imply otherwise.
3. **Live silent-failure detection.** `silent-failure` survives as an eval metric because the
   eval owns reference numbers, but a live user gets no such signal — the labelled render is
   the substitute, and it relies on the user looking.

**What this does not weaken:** the training-data filter and the whole eval ladder still have
numeric references (sampler-generated and hand-authored respectively), so every published
number — pass rates, paired flips, baselines, deployment table — remains measurable and
honest. The decision removes a runtime feature, not the project's evidence base.

**Reversal cost is low.** The executor already records bbox, volume, and cylinder geometry. If
runtime verification is ever wanted, it is an extraction function plus assertion code on data
the harness already produces — an afternoon, not a rewrite.

**Considered and rejected: silent retry-only extraction.** A hidden extraction used *solely* to
trigger a retry — never shown to the user, never blocking, no schema, no form — would restore
the retry-on-wrong-dimensions loop (item 1 above) at zero UX cost, and it is the obvious middle
path. It is rejected deliberately, not overlooked: it reintroduces a parsing step on the one
path the design just made single-source, and a hidden judge that rebuilds the user's part without
telling them is a worse product behaviour than a visible measured dimension the user can read.
The chosen trade is stated plainly: **correct-looking parts get caught by the user's eyes on a
labelled render, not by the system.** Anyone revisiting this should treat it as settled rather
than as an oversight.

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
| "mount" (family never named) | the interview must classify and confirm the family |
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
questions and the whole flow degrades silently. So: 20 hand sketches through the base VLM first
(half a day, $0). Pass = it names the right part family and the right *missing* dimensions on a
majority of them. Fail = the sketch path ships as text-only (user describes it), and the vision
story is a documented negative result.

**Deployment cost, which the first draft of this section ignored:** one 15 GB card serves the
student in vLLM at `--gpu-memory-utilization 0.85` (~12.75 GB). A 4B VLM in bf16 does not fit in
the remainder, so "separate process" means either unload/reload per image request (vLLM reload
latency, tens of seconds) or CPU vision on 6 vCPU (minutes per image). Neither is free. The
decided plan: **vision runs offline-ish, once per image, before generation**, with the student
loaded afterwards — a sequential swap, not concurrent serving. If that latency is unacceptable
the feature is dropped, not made concurrent. §6.3's "vision tower unused in v1" refers to
*training* and to the student's generation path; this paragraph is the only place vision runs.

**The number rule.** Vision-derived numbers are **candidates, never inputs**. No value reaches
the generated code unless the user typed it or confirmed it in text. A sketch marked "40" gets
read as a candidate, then asked back: "is this 40 mm across the outside?" This is the one place
the design is deliberately distrustful, because misread handwriting and unknown scale are
silent errors that no runtime check will catch (§8.10) — confirmation in text is the only
cheap guard.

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
4. **A structural hint at generation time** ("this is a U-bracket: base plus two parallel
   arms"). Conditioning the prompt on family helps; it does not gate anything.

**The consequence, and the cheap fix.** With runtime assertions removed (§8.10) and families
unenforced, an out-of-scope request would produce a printable part with a labelled render and
*no signal anywhere that the system was guessing*. The fix is not to make the model announce its
uncertainty — hedging in the conversation is noise the user did not ask for, and a model that
says "I'm guessing" while producing a good part has only made itself less useful. The fix is to
keep the *output* strictly factual:

- the interview classifies the request against the four families as part of the conversation
  and **proceeds on a miss without comment** — full attempt, no disclaimer, no self-narration;
- the classification is written to the **run receipt only**, so scope misses are countable later
  at zero cost, for the eval and the writeup rather than for the user;
- the result claims nothing in either direction. It reports measured dimensions and the print
  verdict, and never says "verified," "correct," or "matches your request." Honesty comes from
  the report being factual, not from the model performing doubt.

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
| Assemblies with mates | a different project | measured: frontier-class agents scored **zero strict passes** on assembled multi-part STEP from a free-form brief |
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
project rests on verification staying nearly free. Capability expansion is therefore
verification expansion, and that is where the engineering time goes.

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

Costs a dozen two-turn prompts in the same sweep. The second-turn behaviour is required
regardless — see §8.18 — so this tier is nearly free once that exists.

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

**This does require one small architectural addition, and it was missing:** a cross-request
measurement carry-over, so a follow-up part can be sized to a previous part's measured bore. That
is a run-receipt field plus a prompt line, not a new subsystem — but it must exist before the
claim is made, and it belongs to phase 0's executor work rather than to hand-waving.

**Training data implication.** Decomposition behavior will not emerge from a LoRA trained on
four single-body skeletons; asked for a hinge it will plausibly emit a fused blob. So a small set
of decomposition conversations ("X is made of A, B, C — here is A") goes into the SFT mix, or the
behavior is dropped from the claims. Either is honest; asserting it untrained is not.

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

**Turn 2 is undefined and is the most common real flow.** The generator contract says "exactly
one fenced block," but a revision transcript already contains a previous block — so prompt
construction for a second turn is a genuine spec hole, not a metric gap. Revision behaviour is
untrained and unspecified. Fix, before building: define turn-2 prompt construction (previous
program + previous measurement JSON + the new instruction), and add a dozen two-turn prompts to
the eval as tier 4 (§8.16). Cheap, and it measures the loop beginners actually live in.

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

- **In-repo `results/`**: one script dumps every eval run — all six arms, the deployment table,
  run receipts — as JSON plus a generated table. This is the artifact a hiring panel reads.
- **A written 60-second demo script.** The §8.8 wording guardrail makes the natural money line
  ("it made what I asked!") unsayable, so the demo must be choreographed to impress *within* the
  honesty rules: sketch → questions → part → measured dimensions → slice verdict → one revision.
  No one has written this, and without it the demo will drift toward overclaiming under pressure.
- **Physical prints**, promoted from a §9 footnote to a phase-5 line item. For a project whose
  second judge is a slicer, five to ten printed outputs with photos is the single artifact that
  makes printability claims visceral to a non-ML reader. Out of pocket, a few dollars of
  filament.

**Afforded by cutting:** the Q6_K deployment row (near-zero information between Q8 and Q4_K_M)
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

**Open blocker, recorded rather than resolved.** The servo fixture is a harness test, not a
verified physical interface: published SG90-class mounting spacing is ~27.5 mm with ~2 mm holes,
while the fixture uses 50 mm and 3.4 mm. No teacher data or eval prompt may be generated from it
until the intended hardware dimensions are settled.

## 9. Risks

| Risk | Mitigation |
|---|---|
| GDN bf16 gradient corruption on sm_86 | §8.6 gate 3; fallback to `Qwen3-4B` |
| Runtime cannot detect a wrong-but-valid part | §8.10 ledger; labelled-dimension render; no "verified" wording |
| Train–inference skew | SFT data uses the same system prompt and output contract as the runtime |
| Silent failures inflate results | Eval grades against hand-authored references while the runtime reports only validity/printability; the gap between them is measured, not hidden |
| Over-filtering teaches nothing | Keep valid-but-wrong negatives; gold is execution-checked, not geometry-perfect |
| Teacher data inherits its own blind spots | Include a 2–5k strong-teacher gold subset; report divergence on the frozen set |
| Tier 4 fails to improve, or regresses | Expected, not a failure — reported as the fine-tune's boundary (§8.16) |
| Model inherits style but not flexibility from narrow SFT | Tier 4 measurement; 10% general replay; report per-tier, never aggregate only |
| Rented instance lost mid-run | Push adapters, eval JSON, and traces to remote storage continuously |
| Evidence invisible to readers | In-repo `results/` from phase 0 onward; every README claim cites a table (§8.18) |
| Scope creep outrunning the plan | Any §8.11–§8.18 feature enters the phase table, budget, and risk table or it is not in scope |
| Unmeasured capability claims (sketch reading, decomposition) | Phase-gated preflights; ship text-only fallback if the preflight fails |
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
