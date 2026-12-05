# PartCraft v2: Revised Dataset Curation & Training Design Plan

## 1. Scope Reconciliation & Product Contract

### What changes from `docs/design.md` (2026-11-28)
* **Retire the 4-family ceiling (`plate`, `block`, `l_bracket`, `u_bracket`) as the main training distribution.** Demote `PartSpec` from 3,000+ training rows to a **precision anchor (~10% of SFT) + frozen Stratum A eval**.
* **Promote general functional CAD, mechanisms, and multi-part sequential jobs to first-class v1 scope:**
  * **Supported geometry primitives:** extrusions, cuts, holes/arrays, **revolves, shells, sweeps/lofts (simple), chamfers/fillets (late, safe radii), and printable coarse threads**.
  * **Supported multi-part jobs:** sequential single-solid builds (`job_id > part_ordinal > run_id`) with **verbalized measured carry-over** plus offline OCCT assembly/clearance checks (e.g., *bottle body → threaded cap → straw lid/spout*).
  * **Still out of scope:** freeform organic sculpting, FEA/stress claims, AI-authored slicer profiles/gcode, and unverified "it definitely fits" claims.

### Unified Conversation & Code Contract (Eliminating Train–Inference Skew)
Every training transcript and runtime session uses **one system prompt** and **one conversational format**:

1. **Clarify (only if underspecified):** Ask 1–2 concise, plain-language questions per turn about genuinely missing functional dimensions (never ask for dimensions already stated; never use CAD jargon like *"extrude boss"*). Offer known-hardware lookup (`sg90`, `M3`, `608 bearing`, standard bottle neck) or a measurement hint when helpful.
2. **State assumptions before building:** Emit a short, user-visible summary distinguishing **confirmed user numbers** from **proposed defaults** (e.g., *"Building a 75 mm OD × 220 mm tall bottle with 2.5 mm walls, coarse M60×4 thread, 0.35 mm cap clearance, and an 8 mm straw bore. Let me know if you want to adjust any of those."*).
3. **Decompose if multi-part:** Name the parts first (*"This needs 3 printable parts: (1) bottle body, (2) screw-on cap with straw port, (3) flip/plug straw stopper — starting with Part 1: bottle body."*), then build one part per turn with verbalized measured mating specs passed into the next part.
4. **Emit parametric CadQuery:** Exactly one fenced `python` block, `import cadquery as cq`, assigning a single connected solid to `result`, with **all key dimensions and clearances declared as named constants at the top of the file** (so beginners and Turn-2 revisions can edit cleanly).
5. **Handle revisions & repairs in-thread:** Accept follow-up edits (*"make the straw hole 10 mm"*, *"the lid is too tight, add 0.2 mm clearance"*) and typed kernel/slicer repair feedback in the same conversation format.

**Loss masking rule:** Compute SFT loss **only on clean assistant turns** (good interview questions, clean assumption summaries, verified CadQuery programs, valid revisions, and valid repairs). Never mask-in premature `DONE` turns, system-nudge turns, or intermediate failed drafts.

---

## 2. Target SFT Dataset Mix (6,500–8,000 Verified Examples)

Instead of 3,000 prismatic boxes, allocate your budget across **five functional lines**:

| Corpus Line | Target Rows | Share | Primary Purpose | Verification Tier |
|---|---:|---:|---|---|
| **A. Prismatic Precision Anchors** (`PartSpec`) | 700 | ~10% | Strict dimensional/positional obedience, hole arrays, U/L-bracket frames | Tier 1 + exact `check_spec` |
| **B. General Functional Single-Part CAD** | 2,500 | ~35% | Everyday beginner solutions (vessels, mounts, brackets, enclosures, trays, organizers, funnels, clips, adaptors, stands, handles, jigs) | Tier 1 + Tier 2 + Tier 3 (+ Tier 4 spot/filter) |
| **C. Mechanisms & Multi-Part Assemblies** | 1,600 | ~23% | Threads, snap-fits, compliant clips, hinges, sliding rails, ratchets, `lid_and_body`, `mated_pair`, 2–3 part sequential builds (bottle+cap+straw, box+lid, hinge+pin) | Tier 1 + Tier 2 (cavity + OCCT clearance) + Tier 3 |
| **D. Revisions & Execution/Print Repairs** | 1,500 | ~21% | **~800** Turn-2/Turn-3 user revisions + **~700** runtime/print repair traces | Revision delta-check / Repair pass |
| **E. General / Refusal / Impossible Replay** | 700 | ~10% | Preserve general chat/reasoning; ~300 **impossible/contradictory requests** (push back instead of faking physics) | Rule/review checks |
| **Total SFT** | **~7,000** | **100%** | Full-transcript examples | 100% deterministic-filtered |

**Separate Non-SFT Assets (saved automatically from the same curation runs):**
* `hard_negatives.jsonl` (~1,500–3,000 pairs): `(gold, valid_but_wrong)` and `(gold, failed)` pairs for **Stage-2 DPO**—never used as SFT positives.
* `review_fixtures.jsonl` (≥250 twin pairs): seeded single-defect perturbations for grading the bounded self-review loop.

---

## 3. Four-Tier Verification Stack (Closing the Open-Ended Gap)

Open-ended CAD fails if you only check `"does it execute and slice?"` (a solid cylinder passes for a threaded water bottle). Every curated CAD build passes through a **tiered deterministic-first funnel**:

### Tier 1 — Kernel & Slicer Oracles (Mandatory for 100% of CAD rows)
* Existing `partcraft/executor.py` + `partcraft/dfam.py` + pinned `PrusaSlicer`:
  * `valid == True`, `watertight == True`, `solid_count == 1` (per part), `volume > 0`, execution `< 20 s`.
  * Slicer runs on every geometry-passing STL; `print_ready` is recorded **separately** from geometry validity.
  * **Bug fix in `partcraft/dataset.py`:** `PROMPT_VERIFIED` must **not** short-circuit before `_slice_error` and `_print_ready` checks; split into `prompt_verified_printable` vs `prompt_verified_unprintable`. Also decouple `repair_used` metadata from final bucket so a repaired printable gold part doesn't lose its `printable_gold` status.

### Tier 2 — Shape-Agnostic Geometry Probes (New in `partcraft/measure.py`)
Cheap deterministic OCCT measurements computed on **every** solid (no `PartSpec` required):
1. **Hollowness & cavity probe:** Compute `fill_ratio = volume / bbox_volume` and slice horizontal/vertical OCCT cross-sections (`BRepAlgoAPI_Section`) at 25%, 50%, 75% of Z (and X/Y for horizontal tubes). Count inner closed wire loops and measure internal cavity depth/diameter.
   * *Catches:* solid bricks/cylinders masquerading as bottles, cups, enclosures, trays, or sleeves.
2. **Cross-section wall thickness estimate:** Measure minimum distance between outer and inner wire loops on those sections (catches zero-strength paper walls or solid-filled cavities before slicing).
3. **Bore / through-hole inventory:** Already in `measure.py`; extend to also report **external cylindrical bosses/necks** (convex full-circle cylinders) so bottle necks, pins, and shafts are directly measurable.
4. **Multi-part OCCT mating & clearance checker (new `partcraft/assembly_check.py`):**
   * Given sequentially built parts `(part_1, part_2, ...)` in their declared mating alignment:
     * **Zero interpenetration:** `part_a.intersect(part_b).Volume() <= 1e-3 mm³` (catches fused threads, overlapping lids, or colliding hinge knuckles).
     * **Mating gap check:** `BRepExtrema_DistShapeShape` between mating faces/zones verifies realistic clearance (e.g., `0.15–0.8 mm` for sliding/threaded/hinge interfaces, not 15 mm floating in air and not 0.0 mm fused).

### Tier 3 — Independent Prompt-Derived CAD Unit Tests (New `partcraft/assertions.py`)
For Line B & Line C prompts (which have no `PartSpec`):
* A separate teacher call sees **only the prompt/transcript + the `measure.py` JSON schema** (never the generated CadQuery solution) and emits a compact, deterministic JSON assertion spec (or safe declarative predicate list, *not* arbitrary `exec`):
  ```json
  {
    "part": "water_bottle_body",
    "checks": [
      {"metric": "bbox_xy_max", "op": "approx", "target": 75.0, "tol": 2.0, "provenance": "user_typed"},
      {"metric": "bbox_z", "op": "approx", "target": 220.0, "tol": 5.0, "provenance": "user_typed"},
      {"metric": "has_internal_cavity", "op": "eq", "target": true, "provenance": "inferred_from_object"},
      {"metric": "fill_ratio", "op": "lt", "target": 0.45, "provenance": "inferred_from_object"},
      {"metric": "top_opening_min_dia", "op": "gt", "target": 35.0, "provenance": "model_default"}
    ]
  }
  ```
* Evaluated deterministically against `measurement.json`.
* Every check retains its **provenance** (`user_typed`, `user_confirmed`, `looked_up`, `vision_read`, `inferred_from_object`, `model_default`), preserving §8.20’s anti-gaming guarantee.
* Audit assertion-generator accuracy against ≥50 hand-labeled transcripts and report agreement alongside eval metrics.

### Tier 4 — Multi-View VLM Semantic Gate (Offline Curation Filter Only)
* Only invoked **after Tiers 1–3 pass** on open-ended/mechanism candidates.
* Renders 4 unlabelled views (isometric, top, front, cross-section cut) and asks a stronger VLM: *"Does this geometry structurally implement the requested features (e.g., threads, straw port, snap tab, dividers), or is it a degenerate placeholder?"*
* Used **strictly to reject false-positive synthetic training data**, never reported as a measured fact and never allowed to override a deterministic failure.

---

## 4. Redesigning Request Sampling, Interviews, Revisions & Multi-Part Curation

### 4.1 Upgrading `partcraft/requests.py` (Fixing Diversity & Aspect Ratios)
Replace the current chunky-brick generator and 35 hardcoded targets:
1. **Expand objects to ~45 everyday beginner categories** grouped by geometry archetype:
   * *Vessels & containers:* water bottle, cup/tumbler, funnel, jar/container, pen holder, soap dish, tray, organizer, planter, enclosure, electronics case.
   * *Mounts & supports:* wall bracket, shelf bracket, monitor riser, phone/tablet stand, pipe clamp, cable clip, headphone hook, VESA/rail mount, tool rack, cradle.
   * *Mechanical & mating:* screw cap/lid, knob/dial, spacer/bushing, shaft coupler, pipe adaptor/reducer, hinge, latch, sliding drawer rail, cable chain link, spool, pulley/gear, jig/drill guide.
2. **Archetype-conditioned aspect ratios** (replaces `sample_dimensions`'s `middle >= longest // 2` rule):
   * *Cylindrical vessels:* `(diameter, height)` with realistic `H/D` in `[0.8, 3.5]` (e.g., `75 × 220 mm` bottle, `90 × 100 mm` cup).
   * *Flat panels / plates / dividers:* thin `T` in `[2, 10] mm` independent of `L × W`.
   * *Elongated rails / brackets / handles:* aspect ratios up to `8:1`.
   * *Compact fittings (knobs, clips, caps):* `15–70 mm`.
3. **Parameterized targets instead of 35 static strings:** Sample target dimensions continuously from realistic ranges (pipes `10–60 mm`, cables `3–18 mm`, boards `40–180 mm`, bottles `55–95 mm`, desks `15–45 mm` thick, fasteners `M2.5–M8` / `#6–#10`) so 3,000+ requests don't repeat the same 35 phrases.
4. **Add ~5% deliberately impossible / self-contradictory requests** (e.g., *"a 20 mm wide bar with a 30 mm hole through it"*, *"a 0.3 mm thick PLA hook that holds 15 kg"*) for Line E.
5. **Coherence table cleanup:** Enforce `object → allowed_target_archetype → allowed_mechanisms → compatible_constraints` so nonsensical combinations (like a ratcheting light-switch latch or a press-fit phone sleeve) cannot be sampled.

### 4.2 Fixing Interview Curation (`partcraft/interview.py` & `scripts/curate_interviews.py`)
Replace the brittle regex/template `SimulatedUser` with an **LLM-backed simulated user** driven by a structured `UserCard`:
* **`UserCard` schema:**
  * `opening_prompt`: realistically underspecified beginner message (typos, casual units, missing dimensions).
  * `already_stated`: dimensions already in `opening_prompt` (excluded from hidden recall so the interviewer is penalized, not rewarded, for re-asking them).
  * `hidden_missing`: 2–5 **genuinely missing** functional dimensions (e.g., for *"build me a water bottle 75 mm wide, 220 mm tall with screw-on cap and straw"*, the hidden missing fields are `straw_diameter: 8 mm`, `mouth_opening: 45 mm`, `material: PETG`, `wall_thickness: "not sure — pick something sturdy"`).
  * `policy`:
    * `cooperative` (50%): answers naturally in plain English.
    * `vague_units` (15%): gives inches/cm (`"about 3 inches"` or `"3/8 inch straw"`) — **and stays in inches when asked**, testing real unit conversion rather than switching to mm.
    * `evasive_delegator` (20%): says *"I don't know, pick a normal size"* for 1–2 engineering parameters (like wall thickness or thread clearance) — testing **explicit default announcement** (§8.16) while still providing user-owned dimensions (like straw size).
    * `contextual_contradiction` (15%): gives a value that **actually contradicts the context** (e.g., *"make the straw hole 80 mm"* on a 75 mm bottle, or changes their mind when confirming), giving the interviewer a real signal to catch.
* **Transcript hygiene gates:**
  * Drop or regenerate any transcript that contains premature `DONE`, re-asks an already-stated dimension, leaks schema names, or exceeds 5 interview turns.
  * Append the **actual verified CadQuery build** (and any Turn-2 revision) directly onto the same conversation messages—never flatten the interview into `"Confirmed: ..."` as `partcraft/routing.py` currently does.

### 4.3 Multi-Part Sequential Curation (e.g., Water Bottle + Cap + Straw)
For `assembly in {"mated_pair", "lid_and_body", "multi_part_mechanism"}`:
1. **Turn 1–N (Interview + Decomposition):** Model clarifies missing dimensions, states defaults, and announces the ordered part plan (e.g., Part 1: bottle body with external neck thread; Part 2: screw-on cap with matching internal thread + straw hole; Part 3: straw retention collar/stopper).
2. **Part 1 Build:** Model emits CadQuery for Part 1 → executed, measured (`neck_outer_dia`, `neck_height`, `thread_pitch`, `bbox`), Tier 1–3 checked, sliced.
3. **Verbalized Carry-Over (no raw JSON):** Harness inserts a natural-language user/system handoff carrying Part 1's *measured* interface (*"Part 1 measured 75.0 mm OD, 220.0 mm tall, with a 48.0 mm neck OD and 14.0 mm threaded neck height. Now build Part 2: the matching screw-on cap with the 8 mm straw port."*).
4. **Part 2 Build + Assembly Check:** Model emits CadQuery for Part 2 → executed, sliced, **and checked against Part 1 via `assembly_check.py`** (no intersection, clearance in `0.25–0.50 mm`).
5. **Cascade rule:** If Part 1 is revised in a later turn, downstream parts invalidate and re-run with updated measured carry-over.

### 4.4 Turn-2 / Turn-3 Revision Curation (~800 rows)
Start from any verified single-part or multi-part build in Lines A–C:
* Sample a realistic beginner revision:
  * Dimensional edit (*"actually my straw is 10 mm wide"*, *"make it 30 mm taller"*)
  * Fit/clearance tweak (*"the cap was too tight on my printer, give it 0.2 mm more clearance"*)
  * Feature addition/removal (*"add a carrying loop on the cap"*, *"remove the countersinks"*)
* Run the teacher on the **full prior transcript + prior CadQuery code + revision request**.
* **Deterministic Revision Delta Gate:** Verify via `measure.py` that:
  1. The edited program executes and slices clean,
  2. The targeted dimension/feature moved in the requested direction within tolerance, and
  3. Unchanged dimensions stayed within tolerance (catches silent regressions where an edit scrambles the rest of the part).

**Corpus-run readiness (2026-12-04).** The generation side is ready: 1,000 cases build in six
seconds, repair and refusals and two-turn revisions are all validated against the provider, and
`max_tokens` now defaults to 65,536 because the A/B showed 16k truncates over half the mechanism
cases at the same cost. The training side is now built too: `build_manifest` carries turns,
follow-ups, history programs and refusals, `partcraft/sft.py` writes masked chat transcripts, and
`scripts/build_eval_bank.py` holds 175 sampled eval cases from a seed the corpus never uses. The two
blocking bugs found while preparing it — turn-one prompt paired with turn-two program, and the
follow-up text missing from the evidence — are fixed. See design §8.22.

**Built (2026-12-04) — single-axis dimension edits only.** `RequestSpec` carries `change`
(`shorter/taller/longer/narrower/wider`) and `change_mm`, `revised_dimensions` applies the delta to
the axis the words name, and a revision renders as two turns: the request, then *"Same as before,
but 15 mm taller."* `curate_case` runs turn 2 in the same conversation, handing the teacher its own
accepted program, with a fresh per-turn attempt budget; a follow-up on a part that was never built
is never asked. The gate is `revised_size`: the harness knows the expected triple, the prompt states
only the delta, and every axis must land within 25% (the teacher only had to add). Still open:
fit/clearance tweaks and feature add/remove, and the invariance half of rule 3 — a revision that
scrambles an unchanged dimension is not yet compared against the previous attempt.

---

## 5. Teacher Configuration & CadQuery Mechanism Idioms

### Teacher diversity (avoiding `temp=0.2` monoculture)
* Run `k=4` candidates per hard/mechanism prompt at **`temperature=0.6`**, or split candidates across **2 teachers** (e.g., `deepseek-v4.1-flash` + `glm-5.3-flash`, or a stronger frontier teacher on the ~1,600 Line-C mechanism prompts).
* Keep `max_attempts=3` with typed execution + Tier 2/3 assertion + PrusaSlicer feedback.
* Allow `split="train"` in `partcraft/curation.py` (while continuing to hard-reject `split="eval"`).

### Vetted CadQuery Idioms for `teacher.SYSTEM`
Add a concise, tested idiom block (verified to run in `< 5 s` in CadQuery 2.8.0) so the teacher doesn't time out or hallucinate OpenCascade sweeps:
1. **Parametric header:** Declare all dimensions, wall thicknesses, and clearances at the top of the script.
2. **Revolved vessels/bottles:** Build a closed 2D half-profile on `XZ` (outer + inner wall with ≥2 mm wall and ≥2.5 mm base) and `.revolve(360, (0,0,0), (0,1,0))` — far faster and cleaner than `shell()` on complex solids.
3. **Fast printable coarse threads:** Avoid slow high-pitch `sweep()` splines that time out OCCT; use a clean trapezoidal/triangular helical profile via `cq.Wire.makeHelix(...)` with coarse pitch (`3–4 mm`), 45° flank angle (prints support-free), low turn count (`2–4 turns`), and explicit radial clearance (`0.35 mm` on female thread). Test and benchmark a reference snippet in `tests/fixtures/good/` first.
4. **Snap-fits & compliant clips:** Cantilever beam length `≥ 8×` beam thickness, base fillet, 45° lead-in chamfer.
5. **Print-in-place joints:** `0.30–0.40 mm` radial clearance, 45° conical/chamfered interfaces so nothing floats.

---

## 6. Multimodal / Image Strategy (Load-Bearing, Not Quota-Driven)

Drop the artificial **≥40% image token quota** from Task 9/12 until real visual grounding is verified. Instead, prioritize images that supply **information absent from the text**:

1. **Channel 1 — Hand-Style Sketches (~60% of vision rows, CPU-only):**
   * Rendered from verified CadQuery hidden-line SVGs (`render.py`) with line wobble, overshoot, paper grain, perspective homography, and optional jittered OFL handwriting labels.
   * **Crucial rule:** The accompanying text prompt **must omit** topological details shown in the sketch (*"Make this bracket from my sketch {{image:s-001}}, total width 90 mm, 4 mm thick"*), forcing the model to actually read the image.
2. **Channel 2 — Unlabelled Multi-View Renders for Self-Review (~25% of vision rows):**
   * Paired with Task 10's seeded single-defect perturbations (`review_fixtures.jsonl`), teaching/testing whether the model spots a wrong hole count, missing cavity, or wrong aspect ratio.
3. **Channel 3 — `problem` & `existing_part` Photos (~15% of vision rows, gated):**
   * Keep small and strictly gated on **real desk photo eval with the 3-condition control** (`full` vs `no-image` vs `swapped-image` from `design.md` §8.4). Do not scale synthetic txt2img problem photos unless the swap control proves the model is using image geometry rather than text priors.
* **Target vision share:** **~15–25% of training samples**, all load-bearing, with a mixed final epoch (never a text-only tail). Vision tower + `mmproj` remain frozen (per `design.md` §8.3 and your survey).

---

## 7. Evaluation Plan (3 Frozen Strata)

Keep every metric in `design.md` §8.4.1 (no dropped failures, first-attempt vs repaired separated, Wilson 95% CIs, paired McNemar flips, 8 baseline arms), organized into **three strata**:

| Stratum | Size | What It Tests | Ground Truth |
|---|---:|---|---|
| **Stratum A — Prismatic Anchor** | 60 | Exact dimensional & positional obedience (`plate`, `block`, `l_bracket`, `u_bracket`) | Existing hand-authored `PartSpec` (`data/cases/eval.jsonl`) |
| **Stratum B — Beginner Transcripts** | 60 | Underspecified requests, interviewing (`missing-recall` + `over-ask`), unit conversion, default announcement | Transcript provenance tiers (`user_typed`, `user_confirmed`, `looked_up`, `vision_read`; `model_default` reported as `defaulted-share`, never in pass rate) |
| **Stratum C — Open-Ended, Mechanisms & Multi-Part** | 40 | Real-world functional CAD: **water bottle + screw cap + straw mechanism**, snap-fit enclosures, print-in-place hinges, cable clamps, funnels, organizers, shafts/gears, **plus 15 Turn-2 revisions** & **5 impossible requests** | Hand-authored Tier 1–3 OCCT unit-test scripts + assembly clearance checks + revision delta checks |

Plus:
* **Vision Eval:** 20 real caliper-measured desk photos + 15 real hand-drawn sketches with the 3-condition swap control.
* **Review Eval:** ≥250 seeded-perturbation twins measuring paired `review-false-approve` / `review-false-reject` / `repair-regression` / `review-silent-failure`.

---

## 8. Training & Post-SFT Verification Stage (Fits Your A16 Budget)

Your survey (`3d-coder-training-survey.md`) showed that SFT teaches syntax/patterns while a **verification-driven second stage** drives invalid/wrong rates down sharply. Both fit comfortably inside your $100 (~212 GPU-hr) A16 budget:

1. **GPU Preflight Gate (1 GPU-hr):** `sm_86` check, pinned stack (`fla==0.6.0`, never `0.5.2`), GDN layer-0 BF16 gradient parity cosine ≥ 0.99 vs PyTorch reference at seq 4096 (fallback: pure-PyTorch GDN or `Qwen3-4B`), 20-step SFT smoke test ≤14 GB VRAM.
2. **Stage 1 — Unified Transcript SFT (~20–26 GPU-hrs, ~$10–12):**
   * `Qwen3.5-4B`, vision tower + projector frozen.
   * BF16 LoRA `r=32, alpha=64, dropout=0.05` on attention (`q/k/v/o_proj`), MLP (`gate/up/down_proj`), **and GDN (`linear_attn.in_proj_qkv`, `in_proj_z`, `out_proj`)**.
   * `seq_len=4096`, packing **off**, `adamw_8bit`, gradient checkpointing, chunked CE, lr `1e-4` cosine, 2 epochs.
   * Checkpoint selection strictly on **held-out CadQuery execution + Tier 2/3 pass rate**, never train loss.
3. **Stage 2 — Cheap Verification-Driven Refinement (~6–10 GPU-hrs, ~$3–5, $0 teacher spend):**
   * **Branch A (Offline DPO on curated negatives):** Train a short DPO pass (`beta=0.1`, 1 epoch) on the ~1,500–3,000 `(gold, valid_but_wrong / failed)` pairs already collected during curation.
   * **Branch B (PLLM-style Rejection-Sampled Self-Training):** Sample `k=4` completions from the Stage-1 student on 1,500 fresh prompts (including Stratum-C-like mechanisms), filter strictly through Tiers 1–3 deterministic oracles, and run 1–2 short LoRA rounds on newly verified passes (~2 GPU-hrs/round).
   * Compare Stage 1 vs Stage 2A vs Stage 2B on the same frozen eval; ship whichever wins.

---

## 8.5 Review amendments (2026-11-30)

This plan was checked against the code and the committed run artifacts. Its three Phase-0 bug
claims were reproduced; four of its designs need changing before they are built.

### Confirmed bugs, now fixed in the tree

1. **`PROMPT_VERIFIED` short-circuited the print checks** — reproduced: prompt checks that passed
   plus `slice_error` classified as `prompt_verified`. Fixed by reordering `classify_attempts` to
   report the weakest property known, rather than adding two buckets: verified geometry that did
   not slice is `spec_correct_unprintable`, whichever tier verified it.
2. **A repair erased the gold label** — reproduced: a case that failed the spec check and then
   produced a printable part classified as `teacher_repaired`, losing `printable_gold`. Fixed by
   making repair provenance, not quality: `Classification.repair_used` / `repair_kind` /
   `failed_index`, carried into `ManifestRecord`. `teacher_repaired` and `runtime_repair_pair`
   remain valid bucket names for records already written; nothing produces them now.
3. **`split="train"` was rejected** — reproduced: curation accepted only `dev`. Now accepts
   `{"dev", "train"}` and still refuses `eval`, because a curated eval case is contaminated
   permanently and undetectably.

### Amendments

**A. Tier 2 asserts per archetype, not per solid.** The probes are cheap and should be computed
on every solid, but their assertions are object-conditional: a bracket is legitimately solid
(`fill_ratio` ≈ 1.0), a tray is open-topped, a bottle is closed and hollow. Asserting
`has_internal_cavity` or `fill_ratio < 0.45` globally would reject most of Line A and much of
Line B. Measure always; assert from an archetype table.

**B. The assembly check needs a declared mating frame.** `part_a.intersect(part_b) <= 1e-3 mm³`
is meaningless without placement: parts built independently are both centred on the origin, so
every pair intersects and every multi-part case fails. The teacher must emit, or the harness must
derive from measured neck/flange geometry, the transform that seats part B in part A. Until that
exists, Line C's multi-part half cannot be verified.

**C. An LLM-backed simulated user must be constrained deterministically.** The scripted user's
entire value is that it cannot state a number it was not given — that is what made the 1.5×
fabrication detectable and removable. A `UserCard`-driven LLM user can invent a number, and the
corruption would be far harder to see. Required: a post-turn gate that every number in a user
turn equals a card value within tolerance, or the transcript is rejected. Cards also store
canonical millimetres plus a display unit, so `"3/8 inch"` is recorded as 9.525 mm and recall
compares like with like.

**D. Routing stays.** The plan does not mention it. `partcraft/routing.py` sends `full` requests
straight to build and `partial`/`bare` through an interview first, and the build prompt carries
only the dimensions the user actually stated. Without it, Line B's understated half cannot produce
a verified row.

**E. Retirement of the `"Confirmed: …"` bridge needs a signature change, not a rewrite.** Keeping
the full conversation into the build turn requires `curate_case` to accept a message list rather
than a prompt string. That is the right change; it is also wider than it looks, because checkpoint
identity, prompt hashing and the manifest all key off the prompt text.

**F. Untested claims, to be measured in the pilot rather than assumed:** `temperature=0.6` with
`k=4` as a diversity fix (the analogous `reasoning_effort` lever turned out to be a no-op), and
the 20–26 GPU-hour Stage-1 estimate at 7k samples × 2 epochs × 4k tokens on an A16 with LoRA and
gradient checkpointing.

**G. Missing from the plan, still open:** best-so-far retention (a case whose later attempt
regressed keeps only the last program), corpus-level near-duplicate filtering before the manifest
is written, and a test-cost budget — OCCT probes on every solid will push the 7-minute suite well
past 15 unless they are fixture-gated.

## 9. Concrete Implementation Roadmap & Gates

### Phase 0: Fix Existing Bugs & Add Core Oracles (CPU, $0)
1. **Fix `partcraft/dataset.py` & `partcraft/curation.py`:**
   * Gate `PROMPT_VERIFIED` on slicing/`print_ready`.
   * Separate `repair_used` metadata from final quality bucket.
   * Permit `split="train"` in `curate_case` while blocking `split="eval"`.
2. **Extend `partcraft/measure.py` & add `partcraft/assembly_check.py`:**
   * Add cavity/hollowness section probe, external cylinder inventory, cross-section wall probe, and 2-part OCCT intersection + clearance check.
   * Add checked-in reference fixtures in `tests/fixtures/good/` for: **revolved hollow bottle**, **fast coarse printable screw thread + mating cap**, **snap-fit enclosure**, and **living/pin hinge** — verifying `< 5 s` execution and clean PrusaSlicer output.
3. **Add `partcraft/assertions.py`:** Declarative Tier-3 assertion schema + evaluator + provenance tracking.

### Phase 1: Upgrade Samplers, Interview Simulator & Eval Stratum C (CPU + small teacher spend)
4. **Upgrade `partcraft/requests.py`:** 54 everyday objects, archetype-conditioned aspect ratios, continuous target dimensions, multi-part flags, and 5% impossible requests.
   * **Done (2026-12-04):** 45 objects, four archetype proportion tables, continuous whole-millimetre sizes (166 distinct longest dimensions at n=1,000), 5% impossible requests of two kinds. An impossible request breaks exactly one thing and says which. A stated dimension is floored by what else the request asks for: 3 mm with a `3 mm minimum wall` constraint, 4 mm with any mechanism, because asking for a 2 mm cap with a 3 mm wall is a contradiction and not a hard request. `flavour` and `revision` exist; the revision delta does not yet.
5. **Rebuild `partcraft/interview.py` & `partcraft/routing.py`:**
   * Unified system prompt + LLM-backed simulated user (`UserCard`), fixing unit conversion, contradictions, default announcement, and transcript hygiene.
   * Keep the full conversation intact into build + revision turns (retire the flattened `"Confirmed: ..."` bridge).
6. **Author Stratum C eval (40 cases, incl. water bottle + cap + straw) + Vision preflight (20 real desk photos + 15 sketches on base `Qwen3.5-4B`).**
   * **Gate 1:** 100% of Stratum C reference scripts/assertions run cleanly; interview simulator passes hygiene audit (0 premature `DONE` in passed transcripts, 0 re-asked stated dims, ≥90% recall on 50-case pilot).

### Phase 2: 200-Case Multi-Line Pilot (Gate Before Scaling)
7. Run a stratified 200-case pilot across Lines A–E (40 per line, including 40 multi-part sequential builds and 40 Turn-2 revisions) with the updated teacher prompt (`temp=0.6`, `k=2`).
   * **Partial (2026-12-04):** the request half of Lines A–C and E ran at n=22 through DeepSeek flash, twice, $0.63 total; a print-repair probe on the 8 mechanism cases added $0.62 over two runs and moved printable from 1 of 8 to 4-5 of 8 with walls repaired across attempts (0.30 → 0.65 → pass), inside the noise at n=8. The loop now names every defect seen so far in a repair and does not spend a repair attempt on a truncated reply. See `docs/research/request-pilot.md`. Headline: 18/22 executed and met their stated size, 8/22 printable, mechanism tier 1 of 8 printable with walls at 0.04–0.80 mm, and both impossible requests were built rather than questioned. The corpus carries 169 cases, 132 with a claim the dimension checker can hold them to, 61 with print repair enabled. Lines D and the multi-part builds wait on the revision delta and the assembly link.
   * **Gate 2 (Go/No-Go to Scale):**
     * Line A (prismatic) final pass ≥ 85%
     * Line B (general functional) Tier 1–3 pass ≥ 65%, printable ≥ 60%
     * Line C (mechanisms/multi-part) Tier 1–3 + OCCT mating clearance pass ≥ 45% (if lower, fix teacher idioms before scaling!)
     * Line D (revisions) delta-check pass ≥ 75%
     * Manual spot-check of 30 random passed builds confirms <10% semantic false positives.

### Phase 3: Scale Curation to ~7,000 Verified Transcripts + Vision & Review Assets
8. Scale Lines A–E with checkpointing, `max_workers` concurrency, and automatic split-leakage guards against Strata A, B, and C.
9. Generate Channel-1 sketch images (CPU-only SVG stylization) and Task-10 seeded-perturbation review fixtures (≥250 twins).
10. Build deterministic final manifests (`train.jsonl`, `hard_negatives.jsonl`, `review_fixtures.jsonl`) with SHA-256 provenance and token-accounted stats.

### Phase 4: GPU Training, Stage-2 Refinement & Frozen Eval
11. Run A16 preflight gate → Stage 1 SFT → Stage 2 DPO / PLLM self-training → full 8-arm frozen eval across Strata A/B/C + Vision swap controls + Review fixture grading → BF16/Q8_0/Q5_K_M GGUF export & parity gates + 5–10 physical prints.

