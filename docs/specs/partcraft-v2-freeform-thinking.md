# PartCraft v2 Specification — Freeform Thinking CAD (`Qwen3.5-4B`)

**Status:** Draft for review (2026-12-07)  
**Target base model:** `Qwen/Qwen3.5-4B`  
**Target deliverable:** A local `Q8_0` GGUF (`llama.cpp` / RTX 4060 8 GB) fine-tuned to turn freeform everyday & mechanical 3D-printing requests into valid, visually accurate, printable single-solid CadQuery 2.8.0 programs using trained-in `<think>` reasoning traces.  
**Target total budget:** `$75–$150` (API + rented cloud GPU; lower if a local teacher wins Stage 0).

---

## 0. Why v1 Failed (Anti-Regression Postmortem)

Every invariant in this spec exists because a concrete agent failure happened in v1:

1. **Teacher thinking traces were paid for and discarded.** DeepSeek V4.1 Flash spent ~11K–24K reasoning tokens per case (`$88.68` billed), but `partcraft/teacher.py::_response()` only read `message.get("content")` and dropped `message.get("reasoning_content")`. `0` of `995` manifest rows saved any thinking trace.
2. **Thinking was silently disabled at train & eval time.** Because a rented 62.5 W A16 ran at ~16 tok/s, agents hardcoded `enable_thinking = False` in `partcraft/training.py` and `partcraft/arms.py`. A 4B model streaming raw 3D coordinates without a scratchpad collapses to trivial boxes and cylinders.
3. **Training data was too small, too narrow, and never visually checked.** SFT trained on only `644` rows (`~467K` assistant tokens, vs CCORE's `3,918` rows / `~70M+` tokens), heavily concentrated in one slot-template bracket/cap/spacer generator. OCCT validity (`valid=True, watertight=True`) accepted garbage geometry (a solid cube with a side tab for a "hinged box"; a vertical pole on a puck for a "coat hanger").
4. **Web app was completely out of sync with the trained model.** `partcraft/web/model.py` replaced the 30-line training system prompt with a 4-line stub, `partcraft/web/chat.py` forced the code-only CAD LoRA to act as a tool-calling interviewer (`CHAT_SYSTEM` + `CHAT_TOOLS`), and `llama-server` requests omitted `chat_template_kwargs`.
5. **Model integrity and quant quality were unverified.** Merging through `Qwen3_5ForCausalLM` stripped all `visual.*` weights, and the `Q8_0` / `Q4_K_M` GGUFs were never benchmarked on any eval bank.

**Rule for all agents working on v2:** You may not weaken, bypass, or silently override any invariant in Section 2 without explicit written user approval and an update to this spec.

---

## 0.1 Amendments after Stage 0 probing (2026-12-08)

Measured on a local OpenAI-compatible deployment of `qwen4-35b-a3b`, on the same box behind a
gateway, and against `deepseek-v4.1-flash` / `subq-savant-1.4-free` teachers. Every amendment
below changes an invariant or an exit gate, so under the §0 rule it is recorded here with its
evidence rather than edited silently.

**A1 — Acceptance is the deterministic gate; the VLM judge is advisory (supersedes I3).**
I3 required a VLM verdict of `overall_score >= 4` on every row. The judge is not calibrated for
that job: given the *same correct* threaded cap it returned 2/5, 3/5 and 4/5 as only the census
wording changed, and on several rows it restated the census instead of comparing it to the
request. `docs/design.md` §8.20 already requires the judge itself to be graded — how often it is
right, and whether it says the same thing with the render withheld — and that has not been done.
Rows are therefore accepted by the kernel, DfAM and the pinned slicer, with the judge's verdict
recorded beside them and never read for the decision. Contamination is bounded by an audited
random sample instead of by a model: 30 audited rows bound it at ≤10%, 60 at ≤5%. The judge keeps
one job — deciding whether another repair turn is worth asking for — which is why the function is
called `judge_satisfied()` and not `accepts_row()`.

**A2 — A thin-wall reading needs two sample densities to agree (tightens I3's deterministic side).**
`minimum_wall` casts rays from sampled points, so its answer depends on how many it takes: on one
correct knurled cap it read 1.45, 1.37, 1.32, 1.30 and **0.13** mm as `samples_per_face` rose from
3 to 21, against a true minimum near 1.3 mm. A single reading under 0.8 mm is not evidence of a
thin wall, and failing on it rejects every threaded or knurled part in the corpus. The gate now
requires two independent densities to agree before `wall_printable` fails, and records the
disagreement as a warning when they do not.

**A3 — Teacher sampling and student evaluation are separate contracts (clarifies I5).**
I5 prescribed `temperature=0.6, top_p=0.95, top_k=20, max_tokens >= 12288` for *both* the teacher
and the evaluation arms. A teacher's sampling is a curation knob chosen to elicit a good trace;
the student's is part of the measurement and must be identical across base and tuned. Merging them
means a curation experiment silently changes the benchmark. I5 keeps its full force for base and
tuned arms; teachers choose their own settings and record them in the manifest.

**A4 — A teacher's visible text is not automatically a thinking trace.**
`subq-savant-1.4-free` returns `reasoning_details[].type == "reasoning.encrypted"`: 96,374
reasoning tokens across 23 attempts, **0 readable characters**. It will, if asked, write 840–1,430
words of readable reasoning in `content` before the code, and that text does contain real
deliberation (`"this is where I had to correct myself… the pocket would break straight through the
side of the knob… so I changed the profile"`, followed by `TOP_K = 0.60, HEIGHT = 22.0` in the
program). But measured against DeepSeek's native CoT on the same prompts it is a different object:
2.3–7.2 revision markers per 1K words against 21–33, a report register (`"I settle on"`) rather
than a self-addressed one (`"wait, but… actually wait"`), and one reply in three was empty. It is
written alongside the answer and cannot contain the search. **A visible plan is a legitimate
target for a plan segment; it is not a CoT substitute, and no row may label it `reasoning_content`.**
Only teachers that return a native, pre-answer trace (DeepSeek) may supply I1 traces.

**A5 — Curation carries one conversation; the harness owns the gate, the model owns iteration.**
Repairs used to be stateless: each round rebuilt a self-contained prompt and the model never saw
the program it wrote or the error it caused, so a "repair" re-derived the part from scratch and
could lose ground. Both `qwen4-35b-a3b` deployments return `finish_reason: "tool_calls"` with a
complete CadQuery program when offered a `run_cadquery` tool, so the loop is now agentic:

* `build(program)` — execute, measure, gate, render. Returns a fixed-order census and the 4-view
  labelled card as the following user turn (tool messages are text-only in the OpenAI shape).
* `edit(old, new)` — replace one exact passage in the harness's copy of the program, then rebuild.
  A full rewrite for a one-line change is what produces transcription defects in untouched code;
  zero matches and multiple matches are reported and change nothing.

The harness holds the program and appends every observation, so nothing desyncs. **Termination is
the model's** (it stops calling tools); **acceptance is never the model's** — a model that stops on
a failed build has not made a row, and the run records its best-scoring build with the gate
verdict beside it. Tools must exist at inference too: anything the app cannot offer is a training
scaffold, not a capability, so no docs search, no judge score and no web access.

*Status (2026-12-08).* Built: `partcraft/agent_loop.py` holds the protocol (tool schemas, the
harness-held program, `apply_edit` with its refusals, the fixed-order census, transcript assembly);
`scripts/pretrial_teacher.py --agent` runs the loop (`build` / `edit`, render returned as a user
turn, `--max-tool-calls` cap, a closing tool-free turn so the transcript ends on an artefact);
`conversation.json` carries `row_shape: "tool_transcript"`, `train_on` over every assistant turn
including tool-call turns, and `final_program`; `build_v2_rows.py --transcripts` emits them.
The carried non-tool conversation remains available (`--stateless` restores the pre-A5 behaviour).

**Still outstanding:** the tool row has only been mask-tested against a stub template
(`tests/test_training.py::test_a_tool_row_trains_the_calls_and_not_the_observations`). Masking a
real tool row requires `Qwen3.5-4B`'s tokenizer and its tool-call formatting, which is not on this
machine — that test must be written and passed before any GPU is rented (I2 as amended).

**A6 — Context is sized from the conversation, not from one attempt.**
Measured prompt sizes were tiny (max 1 266 tokens) because nothing carried; a carried transcript is
the sum of its turns. Per-turn completions: `qwen4-35b-a3b` 10.6/10.8/11.2 K (median/p90/max),
savant 6.4/12.8/14.4 K, DeepSeek with a 400-word budget 1.3/12.8/14.6 K, DeepSeek unbudgeted
15.7/31.9/32.0 K. A slot must therefore hold **40K** for three turns of the first three, or 32K for
two turns; unbudgeted DeepSeek needs 64K+ and is therefore not a transcript teacher. The curation
guard `--max-context-tokens` must be ~0.85 × the window, and **Stage 2's `max_length` must equal the
window**: a row longer than `max_length` is dropped, not truncated, so a 35K conversation trained at
`max_length=8192` silently deletes every agent row.

**A7 — Stage 1's budget is calls, not accepted rows.**
Observed 4.7 attempts per gate-passing row for DeepSeek under a 400-word budget (2,431 reasoning +
916 code tokens per attempt; 11,344 reasoning / 15,618 completion per accepted row). Budgeting
3,000 accepted rows as 3,000 calls understates it by ~5×: it is ~14,100 calls. A teacher's cost
figure is meaningless without its attempts-per-pass and its thinking budget attached.

**A8 — The loop shows the model a real image, and the student is trained on it.**
The 4-view render is a content part in the conversation (`image` / `image_url`, base64), not a file
path. A path is worse than nothing: a text-only template stringifies the content list, so the
student's context contained the literal text `{'type': 'image_path', 'path': '/tmp/a.png'}` —
verified — which is a machine-specific path pretending to be a picture. Rendering is therefore
retuned for a vision model: a 2×2 grid of front/right/top/isometric filling the canvas at ~512 px
per view, one thin caption strip, **no measured-dimension card**. The numbers stay in the tool text
where they are exact; printing them into pixels invites the model to read them off the image instead
of measuring. Images are read-only context and are never targets: loss stays on assistant turns.

Consequences that must be settled before a training run, not after: an image costs ~1–1.5K tokens, so
a three-call transcript grows by 3–4.5K and the window in A6 moves from 40K to ~45K with
`max_length`; and training on renders means **inference must supply renders**, so the web app has to
render and attach one before the student is trained to use it. Existing cases can be re-rendered from
their `.step` files — no regeneration needed.

**A9 — The census is written for the reader, and the trained turns are filtered.** *(corrected)*

The tool result led with a full census, so the model scanned six `PASS` lines to find the one `FAIL`.
It now leads with the verdict and the single offending measurement against its threshold, then bbox,
holes, and the remaining checks.

This amendment originally claimed `edit` was barely used, on the evidence of a single refused call.
That was wrong: counted across the 127-case pilot, the split is **253 `build` / 86 `edit`** — a
quarter of all calls. `edit` stays.

The review in `docs/reviews/v2-dataset-and-plan-review.md` found the larger fault this amendment was
reaching for: `train_on` put loss on **every** assistant turn, including turns that followed a failed
build — measured at **181 of 339 trained turns** across the pilot. A turn that emits a broken program
after a clean prompt is indistinguishable, in its input, from a first-try pass; training it teaches
the student to write that program. Only turns that fix or pass may carry loss.

---
---

## 1. Product & Model Contract

### 1.1 Scope
* **In scope:** Single connected 3D-printable solids across everyday functional objects and mechanical parts (hooks, coat hangers, phone/tablet stands, enclosures, open boxes/trays, cable organizers, brackets, mounts, clamps, knobs, threaded caps, bottles/cups, ducts/adapters, tool holders, clips, organizers, spacers, living-hinge/integrated-clip parts).
* **Out of scope for v2 (explicitly deferred):** Multi-body assemblies (separate detached lid + box, multi-part print-in-place geared/pinned mechanisms). Keep the contract clean: **one program = one valid watertight connected solid in millimetres**.
* **Prompt style:** Freeform natural English — both short casual requests (5–20 words, e.g. *"Make a sturdy closet-rod coat hanger"*) and detailed dimensioned briefs (40–80 words with exact mm specs). No rigid slot templates, no refusal-interview legalism inside the CAD model.
* **Missing dimensions:** If the user omits dimensions, the model chooses sensible, realistic everyday dimensions inside `<think>` and builds the part immediately. Never refuse or ask follow-up questions instead of building.

### 1.2 Single Canonical System Prompt
Create `partcraft/prompts.py` exporting `CAD_SYSTEM_PROMPT` and `CAD_SYSTEM_PROMPT_SHA256`. Every stage — teacher distillation, SFT formatting, evaluation, and `partcraft/web/model.py` — **must** import this exact constant.

```text
You are an expert CAD engineer writing CadQuery 2.8.0 programs for 3D printing.
If build/edit tools are offered, use them: build(program) returns the kernel verdict and printability checks; edit(old, new) changes one exact passage and rebuilds. Fix what they report instead of guessing.
Think about the real form, sub-features, print orientation and exact millimetre dimensions. If omitted, choose sensible everyday ones.
Each program is a single complete fenced python code block (import cadquery as cq) assigning one valid, watertight, connected solid to `result`, in millimetres at true scale, no file I/O, no network, no show_object.
Finish by replying with that block and nothing else.
```

The prompt names the tools because the loop offers them; before A5 it demanded a fenced block and
nothing else, and five pilot cases obeyed it literally, producing code that no tool ever executed
and that the harness counted as a failure. It is 690 characters.

*(Note: Keep it short and clean like CCORE's 399-char contract — do not bloat it with 30 lines of contradictory edge-case rules. The model learns CadQuery idioms and geometric reliability from 3,000+ vetted thinking+code demonstrations, not prompt lectures.)*

### 1.3 Assistant Output Format
Every training row and inference call uses Qwen3.5's native thinking chat template (`enable_thinking=True`):
* `reasoning_content`: structured spatial plan (target **1,500–5,000 tokens**; hard cap at `8,192` during teacher curation so traces stay crisp and fast locally). This field means *native pre-answer thinking* only (A4) — a visible plan written alongside the answer does not qualify.
* `content`: exactly one fenced ````python ... ```` block, with no surrounding prose.
* **Tool turns (A5):** an assistant turn may instead carry `tool_calls` for `build` / `edit`, and the observation returns as a `tool` message followed by the labelled render as a `user` turn. The *final* assistant turn of a case still satisfies the `content` rule above: the artefact the app executes is a complete fenced program, whether the model restated it or the harness applied edits to reach it.

---

## 2. Non-Negotiable Anti-Drift Invariants

Every invariant below **must** be enforced by automated assertions and unit tests in CI/pytest:

| # | Invariant | Enforcement |
|---|---|---|
| **I1** | **Lossless thinking capture** | `TeacherClient._response()` must capture `message.get("reasoning_content")` (with `<think>...</think>` extraction fallback if a local server embeds thinking inside `content`). Curation writer raises if `len(reasoning_content.strip()) < 200`. |
| **I2** | **Thinking trained, not masked out** | SFT token-masking test renders a real row with `Qwen/Qwen3.5-4B`'s tokenizer (`enable_thinking=True`), decodes the unmasked (`label != -100`) token span, and asserts it contains `<think>`, the reasoning body, `</think>`, and the full Python code block — with zero token shift. **Amended (A5):** the same test must cover a tool row (`assistant{tool_calls}` → `tool{...}` → `user{image}`) before any GPU is rented, because the template's tool tokens are where a mask silently shifts. |
| **I3** | **Gate on every training row** *(amended, A1/A2)* | No row enters the v2 SFT dataset without a saved 4-view PNG render and a passing **deterministic** gate (kernel + DfAM + pinned slicer, two-density wall agreement). The VLM verdict is recorded beside the row and is **advisory**: it may request one more repair turn and may never accept or reject a row, because it is uncalibrated (§8.20 grading outstanding). Contamination is bounded by an audited random sample (30 rows ⇒ ≤10%, 60 ⇒ ≤5%) plus human inspection of every smoke-set montage. |
| **I4** | **Prompt parity everywhere** | Unit test asserts `partcraft/web/model.py`, `partcraft/teacher.py`, `partcraft/dataset.py`, and `partcraft/arms.py` all reference the exact same `CAD_SYSTEM_PROMPT_SHA256`. |
| **I5** | **Thinking ON at inference & eval** *(clarified, A3)* | Both base and tuned evaluation arms run with `enable_thinking=True`, `max_tokens >= 12288`, and Qwen3.5 thinking-safe sampling (`temperature=0.6`, `top_p=0.95`, `top_k=20`, `presence_penalty=0.0` — never greedy `temp=0.0`, which causes repetition loops in thinking mode). These settings bind the **arms**; a teacher's sampling is a curation knob that must be recorded in the manifest and must never be inherited by an evaluation arm. |
| **I6** | **Chat UI separated from CAD model** | The fine-tuned CAD model is **never** called with `CHAT_TOOLS` or multi-turn interview transcripts. The web UI either runs direct single-turn prompt → CAD generation, or uses an unmodified general chat model to produce a clean single-turn brief handed to the CAD model. |
| **I7** | **Zero silent truncation** | Any training row exceeding `max_seq_len` is dropped and logged; training aborts if `dropped_fraction > 0.03`. **Amended (A6):** `max_seq_len` must be set to the curation window (40K for three-turn transcripts), not to the old 8192–12288, or every carried-conversation row is dropped and the run looks healthy while learning nothing. The drop rate must be reported per row shape, not only in aggregate. |
| **I8** | **Shipped GGUF must be measured** | No release or "done" claim until the exact `Q8_0` GGUF served via `llama-server` is scored on the frozen v2 eval banks and compared against bf16. |

---

## 3. Salvageable vs Replaced Components

Keep the hard engineering that already works; only replace what caused v1 to fail.

* **Keep as-is:**
  * Deterministic sandbox & measurement (`partcraft/worker.py`, `partcraft/measure.py`, `partcraft/dfam.py`, `partcraft/slicer.py`).
  * Paired statistics & exact McNemar/bootstrap reporting (`partcraft/compare.py`, `scripts/compare_arms.py`).
  * 48-case exact parametric eval slice (`data/cases/eval.jsonl`) as a strict dimensional regression benchmark.
  * Chunked cross-entropy trainer (`partcraft/training.py` loss kernel) and NixOS `llama.cpp` split-tensor + `no_mtp` GGUF conversion recipe (`docs/research/local-serving.md`).
* **Modify / fix:**
  * `partcraft/teacher.py`: capture `reasoning_content` (and `<think>` fallback), persist raw thinking traces into manifests and `attempts.jsonl`.
  * `partcraft/training.py`: enable `enable_thinking=True`, support `max_length` 8192–12288, add full bf16 SFT mode (freezing `visual.*`), preserve `Qwen3_5ForConditionalGeneration` weights on save.
  * `partcraft/web/model.py` & `partcraft/web/chat.py`: import `CAD_SYSTEM_PROMPT`, remove CAD-model tool-calling interview, stream `<think>` to a collapsible UI block, wire optional visual-critique repair button.
* **Add new:**
  * `partcraft/prompts.py`: single source of truth for `CAD_SYSTEM_PROMPT`. *(built)*
  * `partcraft/render.py::render_views_png`: 4-view orthographic + isometric PNG montage with a
    printed `X × Y × Z mm` card, reusing the proven card from `render_labelled_svg` rather than a
    second renderer. *(built — deliberately extends `render.py` instead of a new module)*
  * `partcraft/features.py`: the deterministic feature census (closed end, blind bore and its depth,
    thread evidence, hole inventory, surface census, cross-section). Feature *claims* belong to the
    kernel, not to the VLM: a model that is asked "is this threaded" answers from the picture.
    *(built)*
  * `partcraft/vlm_judge.py`: blind 4-view judge returning structured JSON, **advisory** (A1). *(built)*
  * `scripts/pretrial_teacher.py`: the teacher screen, the deterministic gate and the repair loop. *(built)*
  * `scripts/build_v2_rows.py`: run artefacts → SFT rows, with the gate evidence and the pairing rule
    that a trace may only ship with the program generated beside it. *(built)*
  * `partcraft/prompt_bank_v2.py`: 30–35 category freeform prompt generator + deduplicator + strict
    eval holdout guard. *(**not built** — the current blocker: 15 prompts exist, ~150 are needed)*
  * `partcraft/agent_loop.py`: `build` / `edit` tools and the tool-call transcript (A5). *(**not built**)*
* **Retire / archive (do not mix into v2 SFT):**
  * Unvetted slot-template prompts from `partcraft/prompting.py::render_request`.
  * `data/sft/corpus-vault.jsonl` as a direct SFT input (0 thinking traces, narrow template distribution). *Optional:* existing 518 verified prompts may be kept only as reference/archive, not trained without thinking traces.
  * DPO stage (`partcraft/dpo.py`) — parked until SFT + thinking clears visual & geometric quality gates.

---

## 4. Staged Execution Plan & Exit Gates

Do not start Stage `N+1` until Stage `N`'s exit gate passes.

### Stage 0 — Local vs Cloud Teacher Bake-Off (`~$0–$3`, 1–2 hours)

**Goal:** Determine whether your smart local model can distill v2 at `$0` API cost, or whether a cloud teacher (e.g. DeepSeek V4.1 Flash) is needed — and tune thinking length before spending money at scale.

1. **Build the 4-view renderer (`partcraft/render_views.py`) and blind VLM judge (`partcraft/vlm_judge.py`) first** (small, reusable across curation, eval, and UI).
2. **Fix `partcraft/teacher.py`** to capture and save `reasoning_content` + `<think>` fallback (Invariant I1).
3. **Create a fixed 15-prompt freeform smoke set (`data/cases/v2_smoke15.jsonl`)** covering genuinely varied 3D shapes:
   1. Sturdy closet-rod coat hanger (casual, no dimensions) — *note: a real hanger is ~420 mm wide, so under a 250 mm bed this prompt is only satisfiable as a scaled-down or folding design. It is kept because it is the hardest intent test in the set (v1 shipped a 72×22×90 mm wall hook as a "coat hanger"), but its failures are read as design-difficulty, not teacher quality.*
   2. Open rectangular desktop organizer box with 3 compartments (casual)
   3. 60-degree desk stand for a 10-inch tablet with charging cable slot
   4. Heavy-duty wall hook for a backpack with two countersunk screw holes
   5. Screw-on jar cap (65 mm diameter, knurled grip, internal thread)
   6. Desk cable comb for 5 USB cables, clip-on edge mount (25 mm desk thickness)
   7. L-bracket with triangular reinforcement gussets and four M5 mounting holes (dimensioned)
   8. 40 mm to 60 mm square-to-round cooling fan duct adapter
   9. Ergonomic 4-lobe star knob for an M6 hex bolt head (press-fit hex pocket)
   10. Angled smartphone dock with acoustic channel and bottom cable relief
   11. Cylindrical 500 ml bottle body with smooth tapered neck and flat base
   12. Ribbed C-clamp body with threaded boss (dimensioned)
   13. Countertop spice rack tier (2-step riser, 180 mm wide)
   14. Hexagonal desk pen cup with chamfered base and 2.5 mm walls
   15. Spring-flex compliant cable clip that snaps onto a 20 mm tube
4. **Run candidate teachers** (your local model vs DeepSeek V4.1 Flash) using `CAD_SYSTEM_PROMPT`, thinking ON, up to 2 execution-error retries + 1 optional VLM visual retry.
5. **Measure & compare:**
   * OCCT valid-solid rate (1st attempt and after ≤2 retries)
   * Blind VLM visual pass rate (`score >= 4/5`) + human eyeball check of all 15 4-view PNGs
   * Median & p90 thinking tokens (sweet spot: **1,500–5,500 tokens**; penalize >10K rambling traces)
   * Throughput (parts/hour) and projected cost for 3,000 accepted rows

**Stage 0 Exit Gate:** Pick a teacher (or hybrid: local primary + cloud for hard categories) achieving **≥75% deterministic-gate acceptance** on the 15-prompt smoke set, verified by human inspection of all 15 montages, with readable reasoning captured on 100% of rows **that are intended to supply traces** (A4: a teacher whose reasoning is encrypted cannot supply them, only geometry or repairs). Measured so far on the 5-case hard slice (hanger, organizer, jar-cap, L-bracket, star-knob): savant 4/5, `qwen4-35b-a3b` 3/5, DeepSeek 2/5; on all 15: savant 12/15, DeepSeek 11/15 under a 400-word budget.

---

### Stage 1 — Freeform Prompt Bank & Visually-Vetted Distillation (`2,500–4,000` accepted rows)

**Goal:** Build a diverse, clean, visually verified CadQuery thinking dataset (`~10M–18M` trained tokens — 20–35× larger than v1).

#### 1A. Prompt Taxonomy (30–35 Categories)
Spread prompts roughly evenly (~80–120 prompts/category) across:
* **Everyday & home:** coat hangers, wall hooks, doorstops, bag clips, coasters, soap dishes, toothbrush/razor holders, key hooks, cord winders, phone/tablet stands, bookends, spice racks, utensil trays.
* **Containers & vessels:** open boxes, lidded-style lipped trays (single body), pen cups, planters/vases, funnels, scoops, bowls, drawer dividers, battery caddies (AA/AAA/18650).
* **Mechanical & maker:** L/U/T brackets with gussets, pipe/tube clamps, shaft collars, spacers/bushings, pulleys, spur gears, fan ducts/shrouds, DIN-rail clips, VESA/camera/GoPro mounts, electronics enclosures with standoffs & ports, knobs/dials/handles, threaded caps/plugs, compliant clips/living-hinge latches, jigs/drilling guides, wrench/tool holders.

**Prompt length & style mix:**
* **45% short freeform** (5–20 words, natural everyday language, zero or 1 key dimension).
* **45% detailed dimensioned briefs** (35–80 words, explicit mm dimensions, hole sizes, wall thicknesses, mounting specs).
* **10% single-turn repair/edit turns** — *now produced for free rather than synthesised:* a carried
  conversation (A5) that needed one repair is a repair transcript by construction, so the mix is
  controlled by how many cases are allowed to continue past their first build, not by seeding broken
  code into the prompt bank.

**Strict Eval Holdout:** Before generating any training data, freeze:
* `data/cases/eval_freeform_v2.jsonl`: **60 unseen freeform prompts** (2 per category, 30 casual + 30 dimensioned) — never used in training or prompt-generation few-shots.
* `data/cases/eval.jsonl`: existing **48 exact parametric specs** (unchanged, for hard numeric regression tracking).
* `data/cases/dev_v2.jsonl`: **100 held-out prompts** for checkpoint selection.
* Deduplicate all training prompts against eval/dev (normalized text + n-gram/embedding cosine `< 0.85`).

#### 1B. 3-Stage Curation Gate (Per Prompt)
1. **Generate** with selected Stage 0 teacher (`CAD_SYSTEM_PROMPT`, thinking ON, `max_tokens = 12288`). Assert `len(reasoning_content) >= 200`.
2. **Deterministic Gate (OCCT + DfAM + slicer) — this decides acceptance (A1).**
   * Executes in `<20 s` in sandboxed worker.
   * `solid_count == 1`, `valid == True`, `watertight == True`.
   * Fits `250 × 210 × 210 mm` bed (unless prompt explicitly asks for larger), `volume > 0`.
   * **Wall thickness (A2):** `min_dim >= 0.8 mm` only when two sampling densities agree; a single
     reading is not evidence. Record both readings either way.
   * If failed: continue the conversation (A5) — up to a bounded number of `build` / `edit` calls,
     keeping the best-scoring attempt rather than the last one, because a repair can make a part
     worse. Accepted rows keep the whole conversation; a case whose best build still fails is not a row.
   * Run PrusaSlicer and take `sliced` from the slicer's own return code, not from the judge.
3. **Visual Check (4-View Render + VLM Judge) — advisory (A1).**
   * Render a crisp **2×2 PNG montage** (front, right side, top, isometric) with shaded lighting, edge outlines, and printed `X × Y × Z mm` dimensions on the frame.
   * Send **only the prompt + 4-view PNG + measured bbox** (never the code or thinking!) to a strong VLM judge returning strict JSON:
     ```json
     {
       "matches_object_intent": 1..5,
       "features_complete": 1..5,
       "proportions_and_dimensions": 1..5,
       "overall_score": 1..5,
       "fatal_defects": ["..."],
       "pass": true/false,
       "brief_critique": "..."
     }
     ```
   * **It may request one more repair turn; it may not accept or reject the row.** Its verdict is
     uncalibrated (the same correct cap scored 2/5, 3/5 and 4/5 as only the census wording changed),
     so acceptance stays with the deterministic gate and contamination is bounded by the audit below
     rather than by the model. Do not send it the code or the thinking — it judges the picture against
     the request.
   * **Audit:** 30 randomly sampled accepted rows give a contamination bound of ≤10%, 60 give ≤5%.
     That sample, read by a human, is what certificates the corpus.

#### 1C. Manifest Schema (`data/manifests/v2-freeform.jsonl`)
Every accepted row records:
`case_id`, `category`, `prompt_style`, `prompt`, `system_prompt_sha256`, `teacher_model`,
`row_shape` (`single_turn` | `transcript`), `messages`, `train_on`, `reasoning_content` (native
traces only, A4), `program`, `reasoning_tokens`, `code_tokens`, `attempt_count`,
`conversation_tokens_estimate`, `context_capped`, `measurement`, `measurement_sha256`, `dfam`,
`gate` (with its checks and warnings), `print_verdict`, `render_4view_path`, `vlm_verdict`
(advisory, never read for acceptance).

The row is the conversation, not the last reply: `train_on` names every assistant turn that produced
a program, so a repair transcript trains the first answer and the correction.

**Stage 1 Exit Gate:**
* `>= 2,500` accepted rows (target `3,000–4,000`), `100%` passing the deterministic gate (I3 as
  amended) and I1 for any row whose trace claims to be native, `0` eval/dev overlap.
* Human eyeball audit of **30 random accepted 4-view renders** achieves **≥90% "genuinely looks like
  the requested part"** — this is the quality certificate, not the VLM score.
* Median thinking length verified in the `1,500–5,500` token band **per row shape**; `<3%` of rows
  exceed the training `max_length`, which must itself be the curation window (A6).

---

### Stage 2 — Fine-Tuning `Qwen/Qwen3.5-4B` (`~$15–$40` on rented 1×A100 80 GB / H100)

**Stop using the power-capped 62.5 W A16 for training.** Rent a real 80 GB GPU (A100 80 GB ~$1.50/h or H100 ~$2.50/h on RunPod/Vast/Lambda) for 4–8 hours.

* **Model loading:** Load `Qwen/Qwen3.5-4B` as `Qwen3_5ForConditionalGeneration` in `bf16`. Freeze `visual.*` parameters so multimodal capability is preserved intact.
* **Adaptation:**
  * **Primary (Recommended on 80 GB VRAM):** **Full bf16 SFT** of the 4.2B language parameters (AdamW 8-bit or paged AdamW + gradient checkpointing + chunked CE loss). Cosine LR `1e-5 → 1e-6`, warmup 5%, effective batch size 16–32, **2–3 epochs**.
  * **Fallback (if limited to 24–48 GB VRAM):** **bf16 LoRA** (`r=64, alpha=128`, all linear layers, **not** 4-bit NF4 QLoRA `r=32`), LR `1e-4` cosine, 2–3 epochs, then merge cleanly back into `Qwen3_5ForConditionalGeneration` preserving all `visual.*` tensors.
* **Sequence length:** `max_length` = the curation window from A6 (32K–40K for carried transcripts; p98 per row shape), chosen so `<3%` of rows are dropped; zero truncation allowed. Training at 8192–12288 against 35K conversations drops every agent row (I7).
* **Loss masking:** Assistant-only loss covering `<think>...</think>` + ````python ... ```` (verified by Invariant I2 test before starting GPU run).
* **Checkpoint selection:** Evaluate epoch 1, 2, and 3 on `dev_v2.jsonl` (100 cases, thinking ON) using OCCT execution + VLM visual pass rate. Pick the best checkpoint; do not guess by training loss.

**Stage 2 Exit Gate (bf16 evaluation, thinking ON for both base and tuned):**
* Paired evaluation against base `Qwen/Qwen3.5-4B` (same prompt, same `enable_thinking=True`, same sampling `temp=0.6, top_p=0.95`, `max_tokens=12288`) on:
  1. `eval_freeform_v2.jsonl` (60 unseen freeform cases): **≥75% OCCT execution** and **≥55–65% blind VLM visual pass (`>= 4/5`)**, statistically significant over base (exact McNemar + bootstrap CI).
  2. `eval.jsonl` (48 exact parametric specs): **≥80% OCCT execution** and clear improvement over v1's 30% exact-assertion pass rate.

---

### Stage 3 — GGUF Quantization, Verification & Web UI Parity

1. **Export `Q8_0` GGUF** (and optional `Q4_K_M`) using the verified split-tensor + `no_mtp` conversion recipe (`docs/research/local-serving.md`).
2. **Mandatory GGUF Benchmark (Invariant I8):** Run `llama-server` locally on your RTX 4060 with `Q8_0` (`-c 32768 --jinja`, thinking ON) across the 48-case parametric + 60-case freeform eval banks. Assert `Q8_0` stays within ~3 percentage points of bf16 (if it drops sharply, investigate chat-template/quantization formatting immediately rather than shipping).
3. **Fix Web App (`partcraft/web/`):**
   * Replace `SYSTEM_PROMPT` with `from partcraft.prompts import CAD_SYSTEM_PROMPT`.
   * Remove tool-calling interview from the CAD model path: user types *"make a coat hanger"* → single-turn call to the CAD model with thinking ON → stream `reasoning_content` into a collapsible "Thinking…" panel → execute CadQuery → render STL + measured bbox.
   * Keep `edit_part` as a clean 2-turn code-revision call (`previous_program` + user edit instruction) rather than dumping messy chat history into the CAD prompt.
   * *(Optional UI multiplier)* Add a **"Visual Check & Auto-Fix"** toggle: render the 4-view PNG of the built STL, run `vlm_judge.py`, and if `pass == false`, automatically send `brief_critique` back for 1 targeted revision.

---

## 5. Explicit "Do Not Do" List

* **Do NOT disable thinking** (`enable_thinking=False`) in training, eval, or serving to save latency. Control latency by keeping distilled thinking traces concise (`1.5K–5K` tokens), not by lobotomizing the model.
* **Do NOT use greedy decoding (`temperature=0.0`)** with Qwen3.5 thinking enabled — Qwen3.5 thinking mode requires sampling (`temp ≈ 0.6`, `top_p ≈ 0.95`) to avoid degenerate loops.
* **Do NOT accept training rows on OCCT validity alone**, and do NOT accept them on a VLM verdict either: every row must clear the deterministic gate of A1/A2, and the VLM verdict is advisory.
* **Do NOT label a teacher's visible plan as `reasoning_content`.** A plan written beside the answer is not a native trace (A4) and does not satisfy I1.
* **Do NOT train on `data/sft/corpus-vault.jsonl` as-is** (0 thinking traces, narrow template) or mix non-thinking rows with thinking rows unless explicitly designed as a tagged mode.
* **Do NOT run DPO or RL** until SFT with thinking traces + visual curation has been measured end-to-end and plateaued.
* **Do NOT ask the CAD-tuned 4B model to run multi-turn conversational interviews.** *(Tool calls are now deliberately in scope for the CAD loop — see A5 — but an interview is not: the CAD model never asks the user questions it could answer by building.)*
* **Do NOT hand loop termination to a model without the gate.** A model that stops on a failed build has not produced a row.
* **Do NOT spend cloud API dollars on bulk distillation** before Stage 0 finishes and you visually inspect all 15 smoke-test montages.

---

## 6. Estimated Budget Breakdown (`$75–$150` Cap)

| Stage | If Local Teacher Wins Stage 0 | If Cloud Teacher (DeepSeek Flash) Needed |
|---|---:|---:|
| Stage 0: 15-prompt bake-off + VLM checks | ~$0–$1 | ~$2–$4 |
| Stage 1: Teacher generation (3,000–3,500 accepted) | **$0** (local GPU) | ~$50–$90 (with capped 5K–8K thinking) — **and budgeted in calls, not rows: ~14,100 calls at the observed 4.7 attempts pas** (A7) |
| Stage 1: Blind VLM visual gate (~4,500 4-view PNGs) | ~$5–$15 (cheap strong VLM or local VLM) | ~$5–$15 |
| Stage 2: Full bf16 SFT on 1×A100/H100 (6–10 h) | ~$15–$25 | ~$15–$25 |
| Stage 2–3: Eval + dev checkpoint selection | ~$5–$10 (or $0 local) | ~$5–$10 |
| **Total** | **~$25–$50** | **~$80–$145** |
