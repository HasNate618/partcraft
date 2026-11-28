# Dataset sourcing: what the candidate corpora actually contain

Date: 2026-11-26
Status: findings only. No teacher prompt or acceptance gate is specified here.

This note records what was inspected, what was measured locally, and what each resource is good
for. It exists so the later teacher-pilot work starts from evidence rather than from dataset
marketing. Nothing here has been used for training, and no LLM was fine-tuned.

Claim labels: **[measured]** = executed locally with the pinned CadQuery 2.8.0 environment;
**[card]** = publisher's own documentation; **[paper]** = published paper, not independently
reproduced; **[inferred]** = this note's reasoning.

## 1. Inventory and verdict

| Resource | What it is | Verdict |
|---|---|---|
| `gudo7208/CAD-Coder` | Text→CadQuery triplets with an 8,177-row "high" split. The mirror's "250k" headline matches neither published corpus (110k triplets + 1.5k CoT, or 163,671 image–code pairs), while the 8,177 rows match the 8k SFT tier of arXiv 2505.19713 | Auxiliary exposure only, as a tested ablation |
| Text-to-CadQuery paper (arXiv 2505.06507) | The pipeline behind that corpus: teacher, execution feedback, visual check | Pipeline precedent; judge too weak for us |
| `jmwright/cadquery-llm-skill` | Prompting reference for CadQuery idioms and failure modes | Candidate teacher context; not data |
| `cadquery_training_final.jsonl` (Kaggle, 181 rows) | Scraped CQ-editor/community snippets with short prompts | Not usable as a corpus; salvage candidates only |
| `ccore/Qwen3.5-4B-3D-Coder` | Qwen3.5-4B SFT for Three.js scene HTML/JS | Methodology reference only; wrong target |

None of these is the primary training set. All of them are inputs to how a teacher is prompted
and how a candidate is rejected, which is why they are recorded before the pilot rather than
after.

## 2. CAD-Coder, measured

**Two unrelated papers share this name**, which is the source of the inflated corpus figures seen
in circulation: arXiv 2505.14646 (Doris et al., image → CadQuery) releases GenCAD-Code with
163,671 scripts paired with five renders each, and arXiv 2505.19713 (Guan et al., text →
CadQuery) releases 110k text–CadQuery–3D triplets plus 1.5k CoT samples. The latter SFTs on only
8,000 of them, the tier selected by Chamfer distance. See
[`3d-coder-training-survey.md`](3d-coder-training-survey.md) for both, with sources.

The "high" split is the only part used for SFT by its authors. **[card]**

**[measured]** 100 seeded samples (`random.Random(20261126)`), each executed in the pinned
environment after one mechanical change only: appending `result = <final assignment>`.

| Check | Result |
|---|---:|
| Rows in split | 8,177 |
| Completions using our fenced-block contract | 0 |
| Completions assigning `result` | 3 |
| Sampled programs whose final variable was `r` | 100 / 100 |
| Executed after the `result = r` adapter | 74 / 100 |
| Timed out (20 s cap) | 24 |
| Worker protocol failure | 1 |
| Invalid solid | 1 |
| Median execution time | 1.36 s |

Two properties matter more than the 74% figure:

- **Contract mismatch is total, not incidental.** Zero rows are fenced, and the answer variable is
  `r`. Training on the raw rows would teach a contract the harness rejects.
- **The parts are normalised, not practical.** Measured bounding boxes came back as
  `0.0613 × 0.75 × 0.3096` and `0.0017 × 0.0013 × 0.0057`. These are DeepCAD unit-cube
  coordinates, not millimetre-sized printable parts. A model trained on them learns a scale
  convention the product never uses.

Prompts are long construction narrations ("draw the first loop… apply a scale factor of 0.0408"),
not beginner requests. §7.3 already rejected Text2CAD prompt style; this corpus inherits it.

License is Apache-2.0 on the dataset card, but provenance is Text2CAD 1.0, which carries its own
non-commercial terms. The dataset-level license is not the same as clearance of the upstream
geometry. **[card]**

## 3. The 181-row Kaggle JSONL, measured

File: `cadquery_training_final.jsonl`, 328 KB, SHA-256
`94c7ad00631fdc29cf2fb1de040293ff6ad22e01c890f5ef57740826393ae73a`. The dataset card describes
181 "human-written" examples sourced from CadQuery's own examples, `cadquery-contrib`, and
community projects, under MIT. **[card]**

**[measured]** Every row was executed twice: once verbatim, and once with a generous
CQ-editor-style prelude (`cadquery`, `numpy`, `math` star-import).

| Check | Raw | With prelude |
|---|---:|---:|
| Rows | 181 | 181 |
| Clean execution | **0** | 46 (25.4%) |
| Syntax error | 41 | 41 |
| Timeout (15 s) | 0 | 63 |
| Contract violation | 140 | 23 |
| Invalid solid | 0 | 6 |
| CadQuery API error | 0 | 2 |

Structural problems found:

| Property | Value |
|---|---:|
| Unique prompts | 109 |
| Unique completions | 170 |
| Exact duplicate rows | 11 |
| Rows importing CadQuery | 0 |
| Rows assigning `result` | 159 |
| Median prompt length | 37 characters |
| Median completion length | 818 characters |

The raw failures are `NameError: name 'cq' is not defined` and indentation errors. These are
**fragments**, not programs: many are mid-function excerpts, notebook cells, or code that expects
CQ-editor to inject imports and a `show_object` context. Prompts are frequently the source
comment ("Create a box", "The dimensions of the model…") rather than a request.

There is no per-row source URL, no license field, and no verification evidence. The MIT label
covers a compilation of code from several upstream projects whose individual terms were not
audited here.

This is a useful negative result: **scraping a documentation tree produces code that is not
self-contained.** Any candidate row has to be a whole program before it can be judged at all.

## 4. `cadquery-llm-skill`

A prompting reference, not a dataset: `SKILL.md`, four concept files, two pattern files, an
offline copy of the CadQuery RST docs, and **two** runnable examples. Apache-2.0. **[card]**

It documents exactly the failure modes our own smoke tests keep hitting: workplane
`centerOption` defaults, index-based selectors breaking after geometry changes, unclosed wires,
`cutBlind` direction, and fillet radii that exceed the local edge length.

**[measured]** Its two examples against our environment:

| Example | Result |
|---|---|
| `examples/brep_thinking.py` | timed out at 30 s |
| `examples/fillet_and_chamfer_challenges.py` | valid, watertight, 30 × 20 × 20 mm |

The repository has no `docs/VERSION` marker despite `CONTRIBUTING.md` requiring one, so the
snapshot's CadQuery version is unrecorded. **[measured]**

Its "avoid booleans, use feature operations" guidance is idiomatic but not absolute; for the
plate/block/bracket families, explicit unions and cuts are often the clearest correct
construction. Treat the file as context to select from, not a policy to import wholesale.

## 5. Text-to-CadQuery paper

Pipeline **[paper]**: Text2CAD's minimal JSON → teacher writes CadQuery → execute in a
subprocess → on failure, feed the error back → render → compare against the reference → human
spot-check.

The execution-feedback loop raised executable output from 53% to 85%. That is the strongest
single number in favour of generating with a kernel in the loop rather than prompting once.

Its final filter asks a vision model whether two renders look like the same object, and is
explicitly instructed to ignore parameter values. That is cheaper than our assertion layer and
weaker in exactly the place we care about: it cannot distinguish a hole on the wrong axis, a
50 mm spacing from a 27 mm one, or a 3.4 mm bore from a 2 mm one.

Reported model results (Qwen2.5-3B, best arm: 6.5% invalid, 69.3% visual match) are on its own
test split, not ours, and the visual metric is not a dimensional metric. **[paper]**

## 6. Qwen3.5-4B-3D-Coder

An independent SFT of the same `Qwen3.5-4B` family we plan to use, which is why it was checked:
4,146 synthetic examples generated with MiniMax M3.1 Flash, full language-parameter SFT with the
vision tower frozen, one short merged LoRA stage, no RL. Output is reasoning plus a complete
HTML/Three.js page. **[paper]**, **[card]**

Relevance is methodological, not functional:

- Its fixed output contract (one artefact, one import path, no assets) is the right shape for a
  model-facing contract, even though ours is fenced CadQuery.
- Its evidence is eight development prompts with up to five attempts and local repairs: 8/8
  eventually accepted, 2/8 accepted unedited on the first attempt, 8 of 18 calls interrupted by
  reasoning loops. It separates eventual success from first-pass success, which is the reporting
  split §8.4.1 already requires. **[paper]**
- Its judge is visual recognizability. It measures no dimensions, tolerances, hole axes, BRep
  validity, or printability, so it is not evidence of CAD capability. **[inferred]**

It is not training data for us: scene graphs, browser assets, and multi-object composition are a
different target, and there is no published experiment showing transfer from Three.js SFT to
Python CAD. Negative transfer — better code shape, wrong output format and spatial priors — is
the live risk, and it is unmeasured.

## 7. Cross-cutting observations

These are findings, not decisions to implement now.

1. **"Runs" and "slices clean" are both too weak.** Our own smoke tests produced phone stands and
   servo mounts that were valid, watertight, and print-ready while placing features on the wrong
   axes (`results/runs/hy4-flash-free-*`, `results/runs/mimo-v2.6-pro-*`). The failure the product
   must avoid is not caught by either judge.
2. **Contract drift is the dominant defect in external corpora.** Across the two text→code
   corpora, virtually no row matched our fenced-block and `result` requirements. Any borrowed row
   needs mechanical normalisation before it can even be judged.
3. **Prompt style is not transferable.** Both CAD corpora speak in construction narration. §8.11
   requires beginner requests. Mixing the two teaches a register no user writes in.
4. **Execution feedback is the one loop with published evidence.** The 53% → 85% result is the
   reason the teacher pilot should be a repair loop rather than a single shot.
5. **Small models can emit valid CadQuery.** CAD-Coder's own baseline work (zero-shot 7B invalid
   ratio 98.83%, fine-tuned 1.45%) says the capability comes from the data and filtering, not from
   scale alone. This is consistent with the plan to fine-tune a 4B.

## 8. Open issues

| Issue | Why it blocks |
|---|---|
| **Servo reference geometry is unresolved** | The photo is an SG90-class servo; published mounting-tab spacing is ~27.5 mm with ~2 mm holes, while our fixture uses 50 mm and 3.4 mm. The canonical request's "5 cm apart" may refer to something else. Training or eval data built on the fixture would encode a wrong answer key. |
| Upstream licensing of both text→code corpora | Dataset-level Apache-2.0/MIT does not settle Text2CAD or aggregated community-code terms. Needed before any redistribution. |
| Which CadQuery guidance transfers | `cadquery-llm-skill` is useful but partly contradicted by our own scope. Selection happens with the pilot, not before it. |
| Whether generated cadence survives noise | Our own sample prompts are clean; §8.11 requires realistic noise. Untested. |
| Prompt register for the frozen eval | Must be hand-authored in user voice; none exists yet. |

## 9. Sources

- `gudo7208/CAD-Coder` dataset card — https://huggingface.co/datasets/gudo7208/CAD-Coder
- *Text-to-CadQuery* — https://arxiv.org/html/2505.06507v1
- `jmwright/cadquery-llm-skill` — https://github.com/jmwright/cadquery-llm-skill
- Kaggle *CadQuery Training Data* — https://www.kaggle.com/datasets/mohammedusama1/cadquery-training-data
- `ccore/Qwen3.5-4B-3D-Coder` — https://huggingface.co/ccore/Qwen3.5-4B-3D-Coder
- Local audit runs: `results/runs/hy4-flash-free-servo-smoke-002`,
  `results/runs/hy4-flash-free-servo-vision-smoke-001`,
  `results/runs/mimo-v2.6-pro-servo-mount-smoke-001`,
  `results/runs/mimo-v2.6-pro-phone-stand-smoke-002`
