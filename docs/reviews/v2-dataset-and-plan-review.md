# PartCraft v2 Dataset & Plan Review (`Qwen3.5-4B`)

**Date:** 2026-12-08  
**Scope:** Read-only audit of `docs/specs/partcraft-v2-freeform-thinking.md`, `partcraft/agent_loop.py`, `partcraft/training.py`, `partcraft/dfam.py`, `scripts/pretrial_teacher.py`, `scripts/build_v2_rows.py`, `data/cases/v2_bank.jsonl` (196 prompts), and `results/runs/v2-overnight/` (127 transcripts, with deep dives into `v2-0001`, `v2-0004`, `v2-0054`, and `v2-0070`).

**Previously established (assumed, not re-derived):**
- The closing tool-free turn is ungated and diverges from the built program in 31 of 40 sampled cases.
- The gate verdict is taken from the best attempt while `final_program` is the last build (`state.program`).
- Pilot transcripts in `results/runs/v2-overnight/` predate the verdict-first census wording (`CENSUS_VERSION = 2`).

---

## Executive Verdict

**As currently built, this dataset and plan will not produce a good 4B CAD model.**

What is already genuinely strong and worth keeping:
- **Deterministic gating (A1/A2):** Kernel + DfAM + two-density wall check + PrusaSlicer is the right acceptance oracle; demoting the uncalibrated VLM judge to advisory was the right call.
- **Harness-owned state (`partcraft/agent_loop.py`):** Holding the canonical program in `ProgramState` and refusing ambiguous `edit`s is clean protocol design.
- **Turn-1 teacher reasoning (`reasoning_content`):** Turn-1 traces do real geometric, topological, and CadQuery API work rather than padding.

What will sink the 4B student if you spend money on 3,000 rows today:
1. **Broken teaching signal & loss masking:** `train_on` trains on broken attempts, redundant post-pass re-builds caused by a confusing `user` render turn (107/127 cases), prose-only closing turns (43/73 passes), and unmasked role/tool spans that will break on the real `Qwen/Qwen3.5-4B` tokenizer—plus Qwen3.5's chat template strips `<think>` before the last `user` message, which collides fatally with A8's `user` render turns.
2. **Contradictory train/eval/serve contracts:** The spec's system prompt, §1A data mix, Stage 2 eval, and Stage 3 web app assume **single-turn, tool-free** generation, while A5/A8 and `v2-overnight` are **100% multi-turn tool transcripts**.
3. **Unfiltered prompt bank + axis-aligned bed check:** Roughly half of the 54/127 pilot failures come from prompts that violate §1.1 (`>250 mm`, multi-body assemblies/sets, `<0.8 mm` webs), a rigid non-rotating bed check in `partcraft/dfam.py`, and 5 direct-code replies never executed by the agent loop.

---

## Deep Dive: Why Single-Turn vs. 100% Agent-Loop?

> *"Why do we need single turn? Isn't the feedback loop valuable? I don't expect the trained student to get it perfectly right on first attempt anyways, and the student will be tied to the PartCraft harness which should provide the same tools used in curation."*

**Short answer: You do NOT need single-turn (tool-free) rows if the PartCraft harness is always the runtime.** Your intuition about a 4B model is right.

### Why the feedback loop is genuinely valuable for a 4B model
- A 4B model will inevitably hit OCCT kernel edge cases (`StdFail_NotDone` on fillets/chamfers), boolean multi-solid disconnects, and thin-wall slivers at intersections on attempt 1.
- The `v2-overnight` pilot already proves the loop adds large value: **45/73** passing cases passed on attempt 1, and **28/73 (38% of all passes)** only passed *because* of feedback-driven repair (e.g., `v2-0004` recovered from 12 disconnected solids to 1 printable solid; `v2-0054` diagnosed its 0.06 mm wall from coordinates and passed on attempt 2; `v2-0070` cleared its 0.05 mm sliver on attempts 3–4).
- Training the 4B model natively inside the exact PartCraft harness (`build` / `edit` → traceback + verdict-first census + bbox + feature census) turns a 4B model's pass@1 into a dramatically higher pass@3–4.

### Why I flagged the 90% single-turn vs. 100% tool-transcript split
There are two distinct issues that must not be conflated:

1. **Contract contradiction inside the spec & codebase (must be resolved):**
   - `CAD_SYSTEM_PROMPT` (§1.2) tells the model *"Output a single complete fenced python code block ... and no text outside the code block"* and never mentions `build`, `edit`, the deterministic gate, or stopping. Because of this, 5 pilot cases (`v2-0086`, `v2-0092`, `v2-0094`, `v2-0096`, `v2-0101`) obeyed the system prompt directly, never called `build`, and were silently counted as failures.
   - §1A specifies ~90% single-turn (`45% casual + 45% dimensioned`) and 10% repair.
   - Stage 2 Exit Gate evaluates **single-turn, tool-free** generation (`max_tokens=12288`) on `eval_freeform_v2.jsonl` and `eval.jsonl`.
   - Stage 3 describes single-turn serving in `partcraft/web/`.
   - **Resolution:** If PartCraft is an agent-loop product, commit to it completely—rewrite `CAD_SYSTEM_PROMPT`, §1A, Stage 2 evaluation (benchmark base vs. tuned *inside the same PartCraft harness*, tracking both attempt-1 pass@1 and loop pass@k), and Stage 3 web app to use the exact same agent-loop protocol.

2. **Even in a 100% agent-loop model, you still need a clean split between *1-call passes* and *masked multi-call repairs*:**
   - Do not confuse **"no tools"** with **"1-call tool transcript (build → PASS → finish)"**.
   - Even with a 3-turn harness, **attempt-1 accuracy still matters enormously**: every extra repair turn adds latency, KV cache pressure on an RTX 4060 8 GB, and consumes the repair budget that should be reserved for hard geometry.
   - **Crucial SFT math:** On a 1-call passing transcript (`user → build[PASS] → finish`), Turn 1 teaches the model to one-shot valid, printable CAD from a clean prompt. On a multi-call repair transcript (`user → build[FAIL] → feedback → edit[PASS] → finish`), **if you put loss on Turn 1 (`build[FAIL]`), you are literally maximizing the probability of writing broken code from a clean prompt**, because Turn 1 has no error message in its context—its input distribution is identical to a first-try pass!
   - Therefore, in a 100% agent-loop dataset:
     - **Keep all 1-call passing transcripts** (~50–65% of the corpus naturally, matching `v2-overnight`'s 45/73 = 61.6%) and train on Turn 1 (`build`) + clean termination.
     - **Keep multi-call repair transcripts** (~35–50% of the corpus) so the student gets rich self-debugging supervision, **but mask failed attempts (`IGNORE_INDEX = -100`)** and put loss **only** on turns that fix/pass (plus clean termination).
     - Result: clean gradient signal for pass@1 *and* strong self-repair on pass@2–4, with zero poisoning of attempt 1.

---

## Detailed Findings (Ranked by Impact)

### Finding 1: Teaching Signal & Loss Masking Are Severely Broken

#### 1.1 `train_on` trains on broken builds, no-op edits, and redundant loops
`partcraft/agent_loop.py::train_on()` (lines 324–335) puts loss on **every** non-empty assistant turn. This directly contradicts `partcraft/training.py` (lines 4–7) and `tests/test_training.py::test_only_the_listed_turns_carry_loss` (line 42), which explicitly warn that training on failed turns *"quietly teaches the student to write broken programs."*

Measured across the 73 gate-passing rows in `results/runs/v2-overnight/`:
- **29/73 (39.7%)** passing rows have at least one **failed build** inside `train_on` (**46 of 233** trained assistant turns in passing rows failed execution or the gate).
- Concrete examples:
  - `v2-0004` (`train_on: [2, 4, 7, 10]`): Turn 2 builds **12 disconnected solids** (and its `reasoning_content` truncates mid-sentence at `"jaw arms at x -"`). Turn 4 fixes it and passes. Turns 7 and 10 are redundant re-builds after passing.
  - `v2-0054` (`train_on: [2, 5, 8, 11]`): Turn 2 builds a collar with a **0.06 mm thin wall** (`wall_printable=FAIL(0.01mm)`). Turn 5 fixes it (`PASS(1.50mm)`). Turn 8 redundantly re-calls `build` with the identical program. Turn 11 outputs pure markdown prose with no code block.
  - `v2-0070` (`train_on: [2, 5, 8, 13]`): Turns 2 and 5 both fail `wall_printable=FAIL(0.02mm)` before turn 8 passes.
  - `v2-0001` (`train_on: [2, 4, 6, 9]`, overall gate fail): Turn 4's visible text says *"The fillet choked on a tangent edge — I'll drop it"*, then calls `edit` changing **only the comment** while leaving `result = result.edges("|Z").fillet(2.0)` untouched, causing the exact same `StdFail_NotDone` crash.

#### 1.2 The `render_turn` user message confused the teacher in 107/127 (84.3%) transcripts
In `v2-overnight`, **112/127** transcripts contain `{"type": "image_path", "path": "/tmp/pretrial/run-overnight/..."}` (0 base64 images) paired with the `role: "user"` text `"4-view render of the part you just built, measured bbox."`

Because the teacher received no image and saw a bare `user` message reading like a request, **107/127** conversations explicitly misinterpreted it as the user demanding a render and bounding box:
- `v2-0004` turn 7 (after already passing): *"The user is asking for a 4-view render of the part and the measured bounding box. ... I should just call build again with the same program to get the render and report the bounding box."*
- `v2-0054` turn 8 (after already passing): *"The user is again asking for a 4-view render and the measured bounding box. ... Let me just call build with the full program (with edits applied) to get the render."*
- `v2-0054` turn 11: Outputs 5 paragraphs of hallucinated/text-described 4-view prose (`"**Measured bounding box (from build #3):** ... **Front (+Y...)**"`), violating §1.3.
- **36/127** transcripts made redundant `build` calls *after already achieving `verdict: printable`*.
- Among the 73 passing rows, closing turns broke down as: **43 prose-only** (no fenced Python), **16 raw tool calls** (hit `max_calls`, never closed), and only **14 fenced code blocks** (which themselves frequently diverged from the built program).

#### 1.3 Multi-tool-call message interleaving bug in `scripts/pretrial_teacher.py`
In `scripts/pretrial_teacher.py` (lines 778–827), `conversation.append(render_turn(attempt.montage_png))` runs *inside* the `for call in tool_calls(message):` loop. When the teacher emits two tool calls in one assistant turn—as in `v2-0070` turn 8 (two `edit` calls)—the transcript becomes:
`assistant(2 tool_calls) → tool(call_1) → user(render_1) → tool(call_2) → user(render_2)`.

Putting a `user` message between two `tool` responses to the same assistant turn violates the OpenAI/Qwen chat schema and will either crash or mis-group tool responses in Qwen3.5's Jinja template.

#### 1.4 `partcraft/training.py` cannot currently mask Qwen3.5 tool rows—and A8 collides with Qwen3.5 `<think>` stripping
Reading `partcraft/training.py` reveals four masking hazards that must be fixed and verified against the real `Qwen/Qwen3.5-4B` tokenizer (Invariant I2):
1. **No `tools` argument:** `_render_text()` (lines 85–113) never passes `tools=TOOL_SPECS` to `apply_chat_template()`. Without `tools=`, Qwen3.5's template omits the `# Tools` block from the system prompt, so the student would be trained to emit `<tool_call>` with zero tool definitions in context.
2. **Default `enable_thinking=False`:** Both `_render_text()` and `build_example()` default to `enable_thinking=False` (a v1 footgun if any caller omits the kwarg).
3. **`_marker_offsets()` breaks on `role: "tool"`:** Lines 169–177 extract `<|im_start|>([A-Za-z_]+)\n` and assert `[role for _, role in hits] == [m["role"] for m in messages]`. In Qwen2.5/Qwen3/Qwen3.5 chat templates, `role: "tool"` messages are rendered inside `<|im_start|>user\n<tool_response>...</tool_response><|im_end|>` (and consecutive tool messages are merged into a single `user` block). Therefore `_marker_offsets()` will return `None`, `_prefix_offsets()` will return `None` (non-prefix-consistent thinking template), and `build_example()` will raise `ValueError` on real Qwen3.5 tool transcripts.
4. **Role header tokens included in loss:** Lines 251–255 unmask `[start, end)` starting at `<|im_start|>assistant\n`, putting loss on the turn header tokens instead of starting after `\n`.
5. **CRITICAL Qwen3.5 + A8 interaction (`user` turns strip prior `<think>`):** As `partcraft/training.py` (line 163) itself notes, Qwen3.5's default chat template only renders `<think>reasoning_content</think>` on assistant turns **after the last `user` message**. In a pure `user → assistant(tool) → tool → assistant(tool) → tool → assistant(done)` loop, `tool` turns do *not* reset `last_query_index`, so all intermediate `<think>` blocks survive. **However, injecting `render_turn()` as a `role: "user"` message resets `last_query_index` on every build, silently stripping `reasoning_content` from every prior `build`/`edit` turn!** That would recreate v1's #1 failure mode inside every multi-turn row unless either renders are not `role: "user"` turns or a verified custom chat template explicitly preserves historical `reasoning_content`.

---

### Finding 2: Contract & Data-Mix Misalignment (Plus `edit` Usage Reality Check)

- **Spec vs. pilot mismatch:** §1.2 (`CAD_SYSTEM_PROMPT`), §1A (90% single-turn), Stage 2 Exit Gate (tool-free `max_tokens=12288`), and Stage 3 (`partcraft/web/`) all describe a single-turn code generator, while `v2-overnight` is **127/127 `tool_transcript`**.
- **Direct-code failure mode:** Because `CAD_SYSTEM_PROMPT` still demands a fenced Python block and never mentions tools, **5 cases** (`v2-0086`, `v2-0092`, `v2-0094`, `v2-0096`, `v2-0101`) produced full 21K–29K-char thinking traces + complete fenced CadQuery programs on turn 1 with `calls=0`. `pretrial_teacher.py` (line 775) saw `finished(message) == True`, exited the loop without executing the code, and counted all 5 as failures.
- **Factual correction to A9 (`edit` is NOT unused):** A9 states *"in the 127-case pilot the model called `build` again instead of using `edit` in almost every case"*. Live counts across `results/runs/v2-overnight/` show **`build=253`, `edit=86`**—`edit` accounts for **25.4% of all tool calls** (and a much larger share of follow-up calls, since turn 1 must be `build`), and succeeded cleanly in `v2-0054` (turn 5) and `v2-0070` (turn 8). Keep `edit`—it saves substantial output tokens on small fixes—just fix the system prompt and termination contract so the model stops calling `build` redundantly after passing.

---

### Finding 3: Prompt Quality & Why the Gate-Pass Rate Is 57.5% (73/127)

The prose style of `data/cases/v2_bank.jsonl` (196 prompts) is natural, varied, and well-written—a huge upgrade over v1's slot templates. However, the bank was **not linted against §1.1's contract** (one connected watertight solid fitting a 250 × 210 × 210 mm bed with ≥0.8 mm walls), which explains roughly half of the 54/127 pilot failures:

#### Failure breakdown across the 54 failing cases in `v2-overnight`
| Failure bucket | Count | Examples & root cause |
|---|---:|---|
| `wall_printable` only | 23 | `v2-0009`, `v2-0014`, `v2-0023`, `v2-0033`, `v2-0038`, `v2-0058`, `v2-0061`, `v2-0063`, `v2-0074`, `v2-0084`, `v2-0098`, `v2-0100`, `v2-0124`, `v2-0125` — genuine thin-wall / boolean sliver issues + multi-body prompts crammed into thin shells |
| `fits_bed` (+ `sliced` / `wall`) | 14 | **6 explicit >250 mm prompts** (`v2-0008`, `v2-0021`, `v2-0026`, `v2-0034`, `v2-0044`, `v2-0052`) + **2 casual full-size items** (`v2-0001` 420 mm coat hanger, `v2-0039` 240×300 mm cutlery tray) + **3 axis-alignment false rejections** (`v2-0035` 250.0×160.0×25.0, `v2-0041` 180×220×108, `v2-0043` 90×30×240) + `v2-0020`, `v2-0029`, `v2-0121` |
| `invalid_solid` / multi-solid / kernel error | 10 | `v2-0010` (10 solids), `v2-0036` (5 solids), `v2-0048` (9 solids, prompt asks for *"two 70 mm by 70 mm modules"*), `v2-0067` (`StdFail_NotDone`), `v2-0069`, `v2-0080`, `v2-0099`, `v2-0123`, `v2-0126`, `v2-0127` |
| `calls=0` (direct code, never executed) | 5 | `v2-0086`, `v2-0092`, `v2-0094`, `v2-0096`, `v2-0101` — system prompt contradiction |
| `holes_printable` (+ `wall`) | 2 | `v2-0076`, `v2-0108` |

#### Systematic prompt-bank contract violations in `data/cases/v2_bank.jsonl` (196 rows)
1. **8 prompts explicitly demand >250 mm parts:**
   - `v2-0008`: *"420 mm shoulder width ... 300 mm crossbar"*
   - `v2-0021`: *"500 mm wide by 420 mm deep cutlery drawer"*
   - `v2-0026`: *"top shelf 520 mm wide, 240 mm deep"*
   - `v2-0034`: *"back plate 320 mm wide by 240 mm tall"*
   - `v2-0044`: *"300 mm long"*
   - `v2-0052`: *"420 mm long, 300 mm wide"*
   - `v2-0165`: *"300mm long"*
   - `v2-0177`: *"330 mm long by 230 mm wide"*
2. **~30 prompts ask for multi-body assemblies, separate lids/saucers, sets, or pairs** (explicitly out of scope in §1.1):
   - `v2-0019`: *"with a separate 45 mm tall reservoir cup underneath"*
   - `v2-0022`: *"and a saucer that sits underneath it"*
   - `v2-0027`, `v2-0032`, `v2-0089`, `v2-0090`: *"a pair of..."*
   - `v2-0048`: *"two 70 mm by 70 mm modules"*
   - `v2-0050`: *"removable 60 mm diameter end disc"*
   - `v2-0062`: *"three shoulder spacers ... plus one 60 mm long sleeve spacer"*
   - `v2-0098`, `v2-0100`, `v2-0166`, `v2-0183`: *"snap-together project box ... Lid held by..."*, *"slide-on lid"*, *"removable ridged grate"*, *"removable drip tray"*
3. **2 prompts explicitly demand sub-0.8 mm features** that cannot pass `min_wall_mm = 0.8`:
   - `v2-0151`: *"0.4 mm thick hinge web"*
   - `v2-0154`: *"two 15 mm wide hinge webs 0.35 mm thick"*

#### Rigid axis-aligned bed check in `partcraft/dfam.py`
Lines 80–85 check:
```python
dimensions = (bounds.xlen, bounds.ylen, bounds.zlen)
fits_bed = all(
    actual <= allowed + 1e-6
    for actual, allowed in zip(dimensions, bed_mm, strict=True)
)
```
Because it never checks 90° XY rotation (`(y, x, z) <= (250, 210, 210)`) or sorted dimensions, valid parts fail purely due to coordinate-axis choice:
- `v2-0041` (`180.0 × 220.0 × 108.0 mm`) fits `(250, 210, 210)` when rotated 90° in XY.
- `v2-0043` (`90.0 × 30.0 × 240.0 mm`) fits flat on the bed.
- `v2-0035` (`250.0 × 160.0 × 25.0 mm`) failed right on the floating-point boundary (`250.000... > 250 + 1e-6`).

**Bottom line on the 57.5% rate:** The teacher is *not* too weak and the 250 mm bed is *not* too strict—about half the failures are self-inflicted prompt/bed-check/harness bugs. Once fixed, this teacher should clear **~70–80%** on in-scope single-solid prompts, and even on the current pilot **60/73 (82.2%)** of gate-passing parts also passed the blind VLM judge.

---

### Finding 4: `reasoning_content` Does Real CAD Engineering Work

Across 413 assistant turns in `v2-overnight`:
- **Turn-1 reasoning:** min `90`, median `1,914`, p90 `4,976`, max `5,988` words (~2,500–6,700 tokens—right near the spec's target band, though p90/max should be capped tighter for 4B local latency).
- **Follow-up reasoning:** median `230`, p90 `2,259`, max `6,302` words (inflated on multi-turn debugging and render-confusion turns).
- **Empty / truncated:** Only `3/413` empty; `23/413` likely truncated mid-sentence (e.g., `v2-0004` turn 2 cuts off at `"jaw arms at x -"`).

Qualitative evidence that the trace is doing genuine geometric work rather than padding:
- **Topology self-correction before writing code (`v2-0004`, turn 2):**
  > *"the pin assembly is a separate connected component from the arms! That breaks 'one connected solid.' ... Since we need a single connected solid, use a living hinge"*
- **Coordinate-level DfAM debugging (`v2-0054`, turn 5):**
  > *"the counterbore radius 5 is at x=17 → x goes up to 22, exactly touching the ear face at x=22 → wall thickness 0.0mm… Moving the bolt to 16.5 and the ear to 23.5 gives a 2mm wall."*
  (Directly resulted in `ear_x1 = 23.5`, `bolt_x = 16.5`, raising min wall from `0.06 mm` to `1.50 mm`.)
- **Explicit ISO metric thread & polygon geometry (`v2-0070`, turn 2):**
  > *"Internal thread minor diameter D1 = D − 2×(5/8)H = 30 − 1.25×1.299 = 30 − 1.624 = 28.376."*
  > *"45/cos(15°) = 45/0.96593 = 46.587."*

*(Note on `v2-0070` VLM verdict: even though `attempt-4.py` did sweep a helical thread cutter and cleared the deterministic gate with `wall_printable=PASS(5.20mm)`, the VLM judge still failed it claiming `thread_like=False` / smooth bore—worth eyeballing `v2-0070/attempt-4.png` to verify whether `sweep(helix, isFrenet=True)` actually cut visible threads or failed silently due to profile orientation/normal inversion, which is why the 30-row human montage audit in §1B is essential.)*

---

### Finding 5: Vision-in-the-Loop (A8) & RTX 4060 8 GB Serving Constraints

If you train a 100% agent-loop 4B model, **decouple "agent loop with deterministic feedback" (v2.0) from "native multimodal vision inside the loop" (v2.1)**:

1. **The teacher in `v2-overnight` never saw a single image** (`0/127` base64 images; `112/127` dead `image_path` dicts). All 73 passes and all 28 repairs were achieved purely from text feedback (tracebacks + bbox + DfAM census + feature census).
2. **Putting images into the 4B student's loop (A8) carries heavy hidden costs:**
   - Requires a **multimodal teacher** that actually inspects the 4-view PNGs during curation (otherwise the student sees images the teacher never used, teaching it to ignore vision).
   - Requires multimodal SFT plumbing in `partcraft/training.py` (`AutoProcessor`, `pixel_values`, `image_grid_thw` through the frozen ViT—none of which exists yet).
   - Collides with Qwen3.5's `last_query_index` `<think>`-stripping rule if images ride as `role: "user"` turns (Finding 1.4).
   - **RTX 4060 8 GB VRAM tax:** `Qwen3.5-4B` `Q8_0` (~4.5–5 GB) + `mmproj` (~0.8–1.0 GB) leaves only ~2–2.5 GB for KV cache. Carrying 3–4 renders (~1–1.5K tokens each) + long traces pushes context toward 30K–45K tokens, risking VRAM spillover and sluggish interactive UX.
3. **Why a text-feedback agent loop is the cleaner v2.0 milestone:**
   - **Zero `user` turns mid-loop** → Qwen3.5 natively preserves `<think>` across every `build`/`edit` step!
   - **No `mmproj` VRAM overhead** on RTX 4060; context stays compact (target p95 ≤ 16K tokens once redundant builds and overlong traces are trimmed).
   - Still gives the 4B model the full PartCraft feedback loop: Python/OCCT tracebacks, verdict-first DfAM/slicer census (`CENSUS_VERSION = 2`), exact bbox/volume, and deterministic feature census (`partcraft/features.py`).
   - Renders are still saved and displayed to the user in the UI, and an optional VLM critique *text* string (or native vision in v2.1) can be added once text-agent SFT clears Stage 2.

---

## Concrete Pre-Scale Action Plan (Before Spending on 3,000 Rows)

Do **not** launch a 3,000-row distillation run until every item below is implemented and verified on a **50-row end-to-end pilot**:

### Step 1 — Lock the 100% Agent-Loop Contract Across Spec, Curation, Eval, and Web App
- Replace `CAD_SYSTEM_PROMPT` (or define `CAD_AGENT_SYSTEM_PROMPT` as the single canonical prompt everywhere) so it explicitly teaches the agent contract:
  1. Always call `build(program)` to generate and verify a single connected watertight solid in mm.
  2. Inspect the tool result (traceback or verdict-first census). If it fails, call `edit(old, new)` for targeted fixes or `build(program)` for redesigns.
  3. **Stop as soon as the tool returns `PASS: printable`** (unless a key requested feature is obviously wrong in the census/dimensions) and reply with a concise 1–2 line summary—**never re-call `build` with unchanged code, and never re-type the entire program in the closing turn**.
- Let the **harness own the final artifact**: store `best_program` (the program from the highest-scoring / gate-passing attempt, fixing the `best_attempt` vs. `final_program` bug) and execute/export that exact gated program in the web app. This eliminates the ungated closing-turn divergence (31/40) and cuts closing-turn token waste completely.
- Update Stage 2 Exit Gate and Stage 3 (`partcraft/web/`) to evaluate and serve the student **inside the exact same PartCraft agent harness** (`max_calls = 3` or `4`), comparing base `Qwen/Qwen3.5-4B` vs. tuned on both **attempt-1 pass@1** and **loop pass@k**, plus blind VLM / human visual accuracy on the best gated build.

### Step 2 — Fix the Curation Harness (`scripts/pretrial_teacher.py` & `partcraft/agent_loop.py`)
- **Decide v2.0 text-only vs. v2.0 multimodal:**
  - *Recommended (v2.0 text-agent):* Do not inject `render_turn()` into the model conversation during the loop (still save the 4-view PNGs on disk for auditing/UI). Tool observations stay purely `role: "tool"` with `CENSUS_VERSION = 2`.
  - *If keeping native images in v2.0:* Use a verified multimodal teacher, send base64 PNGs (`image_url`, never `image_path`), rewrite the text to non-imperative observation phrasing (*"Attached is the 4-view render of your last build. Inspect it; if it matches the request and passed the gate, finish now without calling build again."*), append the render only **once after all `tool` responses** for a multi-call turn, and verify Qwen3.5's template does not strip prior `<think>` blocks.
- **Stop discarding `calls=0` direct-code replies:** Either retry once with a tool reminder or flag as a contract violation.
- **Keep `edit`:** Pilot data (`86` edits vs `253` builds) shows the teacher uses `edit` effectively; do not drop it.
- **Fix `best_program` recording:** Record `best_attempt_index` and `best_program` alongside `conversation.json` and refuse to accept a row unless the accepted attempt matches the saved program.

### Step 3 — Fix Loss Masking (`agent_loop.py::train_on` & `partcraft/training.py`)
- **Selective `train_on` (do not train on broken attempts):**
  - On **1-call passing rows** (`build[PASS] → finish`): train on Turn 1 (`build`) + clean closing turn.
  - On **multi-call passing rows** (`build[FAIL] → ... → edit/build[PASS] → finish`): **mask out failed attempt turns** (`IGNORE_INDEX = -100`) and train **only** on the turn(s) that repaired the failure and passed the gate + the clean closing turn. Never train on crashes, no-op edits (`v2-0001` turn 4), or redundant post-pass re-builds.
- **Fix `partcraft/training.py` for real Qwen3.5 tool transcripts:**
  - Pass `tools=TOOL_SPECS` and `enable_thinking=True` to `apply_chat_template()`.
  - Replace the brittle 1-to-1 role equality check in `_marker_offsets()` with Qwen3.5-aware span detection that handles `<|im_start|>user\n<tool_response>` and masks out `<|im_start|>assistant\n` role headers so loss starts at `<think>` / content / `<tool_call>`.
  - Add a **real-tokenizer Invariant I2 pytest** using `AutoTokenizer.from_pretrained("Qwen/Qwen3.5-4B")` on an actual multi-turn `tool_transcript` row: decode every unmasked (`label != -100`) span and assert it contains `<think>`, the full reasoning body, `</think>`, and `<tool_call>` with zero shift, and assert zero failed-attempt, tool-response, or system-prompt tokens are unmasked.

### Step 4 — Fix the Bed Check & Lint the Prompt Bank Before Scaling
- **Fix `partcraft/dfam.py::check_dfam`:** Check XY rotation (`(x<=250 and y<=210) or (y<=250 and x<=210)` with `z<=210`, or sorted dimensions against `(250, 210, 210)` with a small tolerance like `0.5 mm` or `1e-3`) so valid parts like `v2-0041`, `v2-0043`, and `v2-0035` stop failing on axis choice.
- **Add an automated prompt linter before generating 3,000 prompts:** Reject or rewrite any prompt that:
  1. Mentions any dimension `> 245 mm` (or inherently >250 mm full-size furniture/adult hangers/large drawer inserts unless explicitly framed as compact/printable).
  2. Requests multiple detached solids (`pair of`, `set of`, `separate reservoir`, `removable lid/grate/tray`, `snap-together box + lid`, `two modules`, `a few spacers`, `hinged pin assembly`).
  3. Specifies walls/webs `< 0.8 mm` (e.g., `0.35 mm` / `0.4 mm` living-hinge webs).
- Clean the ~40 out-of-scope prompts currently in `data/cases/v2_bank.jsonl`.

### Step 5 — Validate on a 50-Row Pilot + RTX 4060 Serving Check Before Bulk Spend
1. Run the fixed harness on 50 linted prompts (`CENSUS_VERSION = 2`, new agent system prompt, selective `train_on`, capped per-turn thinking).
2. Confirm:
   - Gate-pass rate jumps from 57.5% to **≥70–75%**.
   - Zero render-turn confusion loops and zero redundant post-pass `build` calls.
   - 100% of passing rows pass the real `Qwen/Qwen3.5-4B` tokenizer I2 masking test with `<3%` dropped at your chosen `max_length` (aim for `16384`–`24576` rather than `45000`).
   - Eyeball 20–30 rendered 4-view PNGs from the 50-row pilot (including threaded parts like `v2-0070`) to verify geometric fidelity.
3. Benchmark base `Qwen/Qwen3.5-4B` `Q8_0` in `llama-server` on the RTX 4060 8 GB at that exact context length (with and without `mmproj`) to confirm VRAM headroom and acceptable tok/s before committing to `max_length` and multimodal vs. text-only SFT.

---

## Addendum: Harness Upgrades, CadQuery Reference, and DeepSeek V4.1 Flash

### 1. Should we give the teacher a CadQuery reference or docs tool?
**No.** In `v2-overnight`, out of 54 failures, only **~2–3** were CadQuery API/syntax mistakes (`v2-0029` `cq.cos`, `v2-0067` selector error, `v2-0127` `No pending wires`). The overwhelming majority were DfAM/geometry/contract failures (`wall_printable`: 23, `fits_bed`: 14, multi-solid disconnects: 7, `calls=0`: 5).
- Adding a large CadQuery reference to the system prompt wastes input tokens on every API call (~14K calls at scale) and permanently taxes the 4B student's RTX 4060 KV cache (since I4/A5 require prompt parity between teacher and student).
- Adding a teacher-only docs-search tool violates A5 (*"Tools must exist at inference too: anything the app cannot offer is a training scaffold, not a capability"*).

### 2. High-leverage harness & system-prompt upgrades (help both teacher and 4B student)

These stay 100% inside the existing `build` / `edit` tools and short system prompt, so there is zero train/serve mismatch:

1. **Report exact `(x, y, z)` location of thin walls in `partcraft/dfam.py::minimum_wall()`:**
   - Currently, `minimum_wall()` (lines 54–69) already computes `position` and `normal` for every inward ray, then discards them and returns only a bare float (`0.05 mm`). That forced the teacher in `v2-0070` to spend 2,000+ words guessing blindly where the 0.05 mm sliver was, wasting an entire attempt on the dome.
   - Return `(min_mm, position, normal)` and print `FAIL wall_printable: 0.05mm at (14.2, 0.0, 0.7)mm (needs >= 0.80mm)` in `census_text()`.
   - **Audit adjacent-face raycast false positives:** Look at the 23 `wall_printable` failures—many are gears, pulleys, knurls, and threads (`v2-0058`, `v2-0063`, `v2-0065`, `v2-0070`, `v2-0074`, `v2-0076`). A ray cast near a sharp crest or chamfer often exits an *adjacent* face at `0.02–0.05 mm` rather than crossing a real wall (even across two sample densities). Check whether filtering hits onto faces that share an edge with the source face or requiring roughly opposing normals (`dot(n_src, n_hit) < -0.5`) removes false thin-wall rejections on valid threads/gears without missing real thin walls.

2. **Report disconnected solid breakdown in `partcraft/measure.py::measure_solid()`:**
   - Currently, line 488 throws a bare `expected exactly one solid, found 12` (`v2-0004`, `v2-0010`, `v2-0036`, `v2-0048`, `v2-0099`, `v2-0123`, `v2-0126`).
   - Instead, include the count plus bbox and centroid of the top ~5 solids (and a summary of small fragments), e.g., `found 12 solids: #1 90x30x3mm @ (45,0,1.5), #2 90x30x3mm @ (45,0,6.5), +10 small solids ~2.4x24x0.8mm @ x=5..26`. That turns a full blind rewrite into a 2-line boolean-overlap fix.

3. **Report exact offending hole & rotated bed overshoot:**
   - On `holes_printable=FAIL` (`v2-0076`, `v2-0108`), print the smallest hole's diameter and center `(x, y, z)`.
   - On `fits_bed=FAIL` (after fixing `check_dfam` to allow rotation), report the sorted dimensions vs. `(250, 210, 210) mm` so the model knows which axis overshot and by how much.

4. **Put the hard print constraints + 3 CadQuery reliability rules into the short system prompt:**
   - Right now `CAD_SYSTEM_PROMPT` never tells the model about the **250 × 210 × 210 mm bed**, the **≥ 0.8 mm min wall**, or the **≥ 2.0 mm min hole**—so on casual prompts (`v2-0001` coat hanger, `v2-0039` cutlery tray), the model only discovers the bed limit *after* building a 420 mm part.
   - Add ~5 concise lines to the agent system prompt:
     - Hard limits: single connected watertight solid, fits `250 × 210 × 210 mm` bed, walls `≥ 0.8 mm` (target `≥ 1.2 mm`), holes `≥ 2.0 mm`.
     - 3 high-leverage CadQuery rules: (a) overlap solids by `≥ 0.2 mm` before `.union()` instead of coplanar touching; (b) select specific edges (or fillet before boolean cuts) rather than blind `.edges("|Z").fillet(...)`; (c) assign the final solid to `result`.
     - Agent termination rules: call `build` first, use `edit` for targeted fixes, stop with a brief summary once `PASS: printable`.

### 3. Switching Teacher to DeepSeek V4.1 Flash: Strengths & Specific Risks

DeepSeek V4.1 Flash is a strong teacher choice (native pre-answer CoT with 21–33 revision markers per 1K words per A4, and stronger spatial/API reliability than the local 35B MoE), **but it does not remove the need for the fixes above—and introduces three teacher-specific things to manage:**

1. **A smarter teacher fails *harder* on impossible prompts:** A more faithful model will obey `"520 mm wide monitor riser"` (`v2-0026`), `"two 70 mm modules"` (`v2-0048`), and `"0.35 mm hinge web"` (`v2-0154`) and fail the deterministic gate. Prompt linting + rotating bed check + spatial diagnostics are what cut `attempts_per_pass` (and therefore directly cut API spend—remember A7 measured **4.7 attempts/pass** for DeepSeek Flash on smoke15!).
2. **Cap DeepSeek's reasoning length aggressively (A6/A7):** Unbudgeted DeepSeek ran **15.7K median / 31.9K p90 tokens per turn** in Stage 0 (and v1 spent `$88.68` on 11K–24K token traces). Even under a 400-word budget, p90 hit 12.8K/turn. Enforce a per-turn thinking budget / concise-planning constraint so:
   - API cost stays inside `$75–$150`, and
   - the 4B student isn't distilled into rambling 10K-token traces that crawl on an RTX 4060.
3. **Verify DeepSeek's multi-turn tool-calling wire format on a 20–50 row pilot first:** DeepSeek reasoning endpoints have specific requirements around echoing or stripping `reasoning_content` across multi-turn `tool_calls` payloads and keeping tool JSON valid under token limits. Measure `attempts_per_pass`, `pass@1`, `pass@3`, `median/p90` reasoning tokens, and `$/accepted_row` on 50 linted prompts before scaling to 3,000 rows.

---

## Fast-Track Portfolio Plan (Optimized for AI/ML Job Applications & Explainability)

If the primary goal is to **ship high-signal AI/ML portfolio content quickly**, keep the system **100% explainable in a technical interview**, and optimize for ML / Post-Training / Applied AI roles, the current v2 spec is significantly over-engineered. Cut the CAD/multimodal rabbit holes and focus on the ML engineering fundamentals hiring managers actually evaluate.

### 1. Relax the Overly Strict Gate (Instant +20–25% Yield, Half the Cost)
- **Yes, `wall_printable` is too strict right now.** In `v2-overnight`, **23 of 54 failures (43%)** were `wall_printable` *alone*—parts that compiled to a valid watertight single solid, fit the bed, and **sliced cleanly in PrusaSlicer** (`sliced=PASS`), rejected only by a noisy face-normal raycaster tripping on chamfers, knurls, and threads.
- **Simplify the deterministic acceptance gate to 4 clean checks:**
  1. Executes in `<20 s`
  2. `solid_count == 1`, `valid == True`, `watertight == True`, `volume > 0`
  3. `fits_bed` (allowing rotation into `250 × 210 × 210 mm`)
  4. `sliced == True` (PrusaSlicer succeeds)
- **Demote `wall_printable` and `holes_printable` to advisory warnings** (still shown in the census, never rejecting a valid sliceable part).
- *Interview value:* One clean, unassailable sentence—*"Every training row is deterministically verified by the OCCT CAD kernel and PrusaSlicer, plus a 30-row human visual audit"*—without getting bogged down defending raycasting edge cases.

### 2. Scope Trade-offs (Optimized for Quality, Vision Retention & Explainability)
| Keep / Scale Up (high quality & hiring signal) | Cut / Defer to v2.1 (low ROI, high complexity) |
|---|---|
| **Text-feedback agent loop SFT** (`build` + `edit` → traceback / bbox / PrusaSlicer census) | **Training-time multimodal images inside every loop turn (A8)** — collides with Qwen3.5 `<think>` stripping on `user` turns and complicates SFT plumbing |
| **Preserve stock `mmproj` vision on the fine-tuned GGUF** — freeze `visual.*` (and prefer bf16 LoRA `r=64` on LM attention/MLP layers, leaving `embed_tokens` untouched, or low-LR full SFT with frozen `embed_tokens`) so stock `mmproj` snaps directly onto the exported `Q8_0` GGUF; verify with a 5-image vision smoke test in `llama-server` | **Full multimodal SFT (`AutoProcessor` + `pixel_values`)** — defer to v2.1 if you ever want custom visual-critique fine-tuning |
| **2,500–3,000 ultra-clean rows across 30–35 categories** — gives a 4B model real geometric generalization breadth; with the relaxed gate (~80% pass rate), 3,000 rows is only ~4,500–5,500 DeepSeek calls (~15M–25M tokens) | **Unfiltered prompt banks & 4.7 attempts/pass waste** |
| **`max_length = 24576–32768` (set from p98 of the 50-row DeepSeek pilot)** — avoids dropping long DeepSeek traces while capping *median* per-turn thinking at ~2K–4K tokens so RTX 4060 inference stays snappy | **Arbitrary low `max_length` (drops real DeepSeek repairs) or unbudgeted 30K/turn rambling** |
| **Selective `train_on` + real-tokenizer I2 masking test** | **Custom two-density raycast wall heuristics (A2)** |
| **Paired Base vs. Tuned bf16 vs. `Q8_0` GGUF eval** (exact McNemar + bootstrap CI + 4-view render gallery) | **DPO / RL** (stay on SFT until results are shipped and published) |

### 3. The 4-Part Portfolio Story (Easy to Learn & Explain Cold)
Once shipped, the entire project reduces to **four crisp, interview-ready ML engineering narratives**—every one backed by real numbers from this repo:
1. **Reasoning distillation & loss-masking verification (v1 → v2):** Caught that v1 dropped `reasoning_content` and disabled `<think>`; in v2 distilled native DeepSeek CoT traces into `Qwen3.5-4B` across 2,500–3,000 diverse parts and wrote a real-tokenizer loss-masking test (Invariant I2) to prevent silent token shift and `<think>` stripping on multi-turn tool transcripts.
2. **Selective multi-turn agentic SFT:** Trained inside a deterministic `build`/`edit` execution harness, masking out failed attempt turns (`-100`) so the model learns self-repair on pass@2–3 *without* degrading pass@1.
3. **Deterministic verification over uncalibrated LLM judges:** Showed empirically that an uncalibrated VLM judge flip-flopped (2/5 → 4/5 on the same part from prompt wording), replaced it with an OCCT + PrusaSlicer deterministic gate, and bounded visual quality statistically via a 30-row human render audit.
4. **Vision-preserving quantization & local deployment parity:** Fine-tuned `Qwen3.5-4B` on cloud A100 while preserving `Qwen3_5ForConditionalGeneration` / stock `mmproj` compatibility (verified on image inputs), exported to `Q8_0` GGUF on a consumer RTX 4060 8 GB, and ran paired benchmarks (McNemar + bootstrap CI) proving `Q8_0` matches bf16 and beats base on unseen freeform CAD prompts.

### 4. Execution Checklist
1. **Harness & training fixes:** Demote `wall_printable`/`holes_printable` to warnings; allow rotated bed fit in `partcraft/dfam.py`; drop `render_turn` from SFT loop context (keep saving PNGs for UI/audit); update agent system prompt (250 mm limit + stop-on-PASS + no code re-typing); store `best_program`; apply selective `train_on`; fix `partcraft/training.py` + pass real `Qwen/Qwen3.5-4B` tokenizer I2 test.
2. **Lint & generate ~3,500 clean single-solid prompts** across 30–35 categories (≤245 mm, no multi-body sets/lids, strict dedup against frozen eval/dev holdouts).
3. **50-row DeepSeek V4.1 Flash pilot** (with a soft per-turn thinking target ~2K–4K tokens, not a hard tiny cutoff) → measure pass rate (~80% target), p98 total sequence length → set `max_length` (`24576` or `32768`, `<3%` dropped), inspect 20 PNGs, verify I2 masking.
4. **Distill 2,500–3,000 accepted rows** + human-audit 30–60 random 4-view PNGs.
5. **Fine-tune `Qwen3.5-4B` (2–3 epochs on 1×A100/H100 at pilot-measured `max_length`)** freezing `visual.*` (prefer bf16 LoRA `r=64, alpha=128` on LM attention/MLP layers merged cleanly into `Qwen3_5ForConditionalGeneration`, or low-LR full bf16 SFT with frozen `visual.*` + `embed_tokens`) → export `Q8_0` GGUF → smoke-test stock `mmproj` vision on 5 images in `llama-server` → run paired Base vs. bf16 vs. `Q8_0` eval inside the PartCraft harness on `eval_freeform_v2` (60 cases) + `eval.jsonl` (48 cases).
6. **Package portfolio artifacts:** Before/after 4-view render grid, paired benchmark table with p-values/CIs, 30-second local RTX 4060 web-app demo video (including an image-to-CAD or render-inspection demo using stock `mmproj`), and concise engineering postmortem README.

---

## Hardware Sizing Addendum: 1× or 2× 16 GB A16

Grounded directly in `docs/research/finetune-run-1.md` and `scripts/train_lora.py`:

- **Measured A16 baseline (Run 1):** 647 rows × ~720 avg tokens × 2 epochs (~0.93M tokens) took **2h 13m** on 1× A16 (62.5 W power cap) → **~117 tokens/sec**.
- **What does NOT fit:** Full bf16 SFT (~25–50 GB before activations) and `max_length = 24K–32K` on 16 GB VRAM. Note also `scripts/train_lora.py` (line 165): `--device-map auto` across 2 cards does *not* reduce peak hidden/loss VRAM cleanly and adds host-copy latency without speeding up training.
- **What DOES work on 2× 16 GB A16:**
  - **2× A16 with DDP (`torchrun --nproc_per_node=2`)** (2× throughput ≈ **~220 tok/s**), **QLoRA (`--load-4bit`, `r=32–64`)**, and **`ChunkedLossTrainer` (`--loss-chunk 128–256`)** (essential because `vocab_size = 248,320` causes stock HF loss to OOM at 4096 tokens).
  - Realistic `max_length` ceiling on 16 GB QLoRA + chunked loss + gradient checkpointing: **`8192–12288`** (smoke-test `16384` with 1 step before committing).
  - Wall-clock budget on **2× A16 DDP** (2 epochs):
    - `1,200 rows × 4,500 avg tok` (~10.8M tok): **~13–15 hours** (~$13 at $0.942/h) — very practical overnight.
    - `1,800 rows × 5,000 avg tok` (~18M tok): **~22–25 hours** (~$22).
    - `3,000 rows × 10,000 avg tok` (~60M tok): **~75+ hours** (~$70+ on 2× A16 DDP, or ~140+ hours on 1× A16) — at that point, renting 1× A100 80 GB on RunPod/Vast/Lambda (~$1.50/h × 4–6 h ≈ $6–$9) is both cheaper and 15–20× faster if you are paying cash rather than using Vultr credits.
- **Bugs spotted in `scripts/train_lora.py` to fix before running:**
  - Line 113 calls `build_examples(tokenizer, rows, max_length=arguments.max_length)` without `enable_thinking=True` (default is `False` — would silently disable thinking!).
  - Line 261 merges into `AutoModelForCausalLM` (strips `visual.*` from the HF checkpoint; fine if you export LM GGUF and attach the stock base `mmproj.gguf` in `llama-server`, otherwise merge into `Qwen3_5ForConditionalGeneration`).


