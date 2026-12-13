---
license: apache-2.0
task_categories:
  - text-generation
language:
  - en
tags:
  - cad
  - cadquery
  - 3d-printing
  - code
---

# PartCraft CAD agent transcripts (v2)

[![Model](https://img.shields.io/badge/Hugging%20Face-Model%20(GGUF)-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/hasnate/qwen3.5-4b-partcraft-cad)
[![GitHub](https://img.shields.io/badge/GitHub-PartCraft%20repo-181717?logo=github&logoColor=white)](https://github.com/HasNate618/partcraft)

2,578 request → CadQuery agent-loop transcripts: a teacher model calls `build` / `edit`, the
harness executes the program in OCCT and answers with the kernel's verdict, and the model
iterates until the part passes the gate or a summary turn closes the conversation. 6,641 assistant
turns carry the training loss.

**This revision replaces the v1 corpus.** The repository was renamed from
`hasnate/partcraft-cad-v1` to `hasnate/partcraft-cad` (the old name still redirects), but the
training data is now v2. The v1 files (647 single-turn transcripts, preference pairs, coherence
flags) remain reachable in git history at revision `b905bb6635f2c7a0f488d7f26f7bdb692b29da56`.
The `eval-v2/` slices are unchanged from v1.

## Files

| Path | Contents |
|---|---|
| `train/corpus.jsonl` | The v2 training corpus: 2,578 rows, 123,183,407 bytes, sha256 `e7231121823297ba555dc374770600bb081793013feb0bcc8f42c190425e16d7` |
| `eval-v2/parametric.jsonl` | 48 dimensioned eval prompts |
| `eval-v2/sampled-template.jsonl` | 171 template-voice eval prompts |
| `eval-v2/sampled-human.jsonl` | 121 human-voice (reworded) eval prompts |
| `eval-v2/open.jsonl` | 12 open-ended eval prompts |
| `eval-v2/refusal.jsonl` | 11 impossible-request prompts, scored on refusal separately |
| `corpus-v2-clean.jsonl` | The exact cleaned corpus the epoch-2 model was trained on: 2,578 rows, 6,641 targets, 123,559,187 bytes, sha256 `f67f5463ce9a5e52e079f602ff2efa30d26968c88df2106c44c70bc540b03abf` (manifest: `corpus-v2-clean.manifest.json`). `train/corpus.jsonl` above is the same corpus with three internal curation fields stripped, hence the different sha. |
| `stage2-rft.jsonl` | Stage-2 on-policy RFT set: 430 rows (155 winners + 275 anchors) from 1,056 epoch-2 rollouts over 264 prompts (manifest: `stage2-rft.manifest.json`). |
| `eval-v3/cases.jsonl`, `eval-v3/prompts.jsonl` | Frozen eval-v3 bank, 218 cases (115 casual / 103 dimensioned), disjoint from training prompts by text and token similarity (manifest: `eval-v3/manifest.json`). |
| `eval-v3/cases-150.jsonl`, `eval-v3/prompts-150.jsonl` | The frozen 150-case subset (79 casual / 71 dimensioned) behind the scored model-card arms. |
| `SHA256SUMS.txt` | SHA-256 pins for `corpus-v2-clean.jsonl`, `stage2-rft.jsonl`, and `eval-v3/cases-150.jsonl`. |

No `eval-v2/` prompt or case id appears in `train/corpus.jsonl` (checked by exact prompt and
case-id match at publication).

## What one row is

```json
{
  "case_id": "v2-0001",
  "prompt": "My coats keep ending up on the floor, I want a hook that goes over the top of my door.",
  "messages": [
    {"role": "system", "content": "<CAD engineer contract: build(program) / edit(old, new)>"},
    {"role": "user", "content": "My coats keep ending up on the floor, ..."},
    {"role": "assistant", "tool_calls": [{"function": {"name": "build", "arguments": "..."}}]},
    {"role": "tool", "content": "build #1 PASS: printable, all gate checks clear bbox=... solid=1 valid=True watertight=..."},
    {"role": "assistant", "tool_calls": [{"function": {"name": "edit", "arguments": "..."}}]},
    {"role": "tool", "content": "edit #1, build #2 PASS: ..."},
    {"role": "assistant", "content": "The part builds clean. Here's what it is: ..."}
  ],
  "train_on": [2, 4, 6, 8],
  "teacher_model": "deepseek-v4.1-flash-1017",
  "conversation_tokens_estimate": 26149,
  "failing_checks": []
}
```

Fields: `case_id`, `prompt`, `messages`, `train_on` (indices into `messages` that carry loss),
`teacher_model`, `conversation_tokens_estimate`, `failing_checks`. Three internal fields from the
curation pipeline (`source_run`, `system_prompt_sha256`, `census_version`) are stripped here; the
source repository's manifest pins the full file.

`train_on` never includes a tool call whose verdict was FAIL (0 of 6,641 targets): failed first
attempts are context, and only the turns that repaired the failure, plus clean finishes, are
trained on. The corpus contains 3,853 `build` and 2,397 `edit` calls overall.

## Provenance

1. Prompts came from the v2 prompt bank: hand-written, template-rendered, and reworded requests
   across everyday printable categories (stands, brackets, enclosures, clips, knobs, mounts, …).
2. A DeepSeek V4.1 Flash teacher (variants recorded per row; 234 rows predate the field and carry
   an empty `teacher_model`) drove the curation loop across 21 source runs.
3. **OCCT executed every program** via the `build`/`edit` tools; the harness returned the verdict
   (bounding box, volume, solid/valid/watertight, gate checks) and the teacher iterated.
4. Gate checks mirror the print contract: one connected solid, fits a 250 × 210 × 210 mm bed,
   minimum walls and holes, and slicer verdicts. Per-row outcomes are recorded in
   `failing_checks`.
5. Runs were merged (2,434 rows plus 144 rows split past 64k tokens), then cleaned
   (`scripts/clean_corpus.py` in the PartCraft repo): everything after the last training target
   dropped, most aborted (out-of-output-space) turns removed with a 15% sample kept whole so the
   recovery behaviour survives, and reasoning stripped from non-target assistant turns. The
   cleaner is loss-preserving: every `train_on` message is byte-identical before and after, and
   its manifest pins the sha256 above.

## Known defects, disclosed

* **`failing_checks` is a label, not a guarantee.** 279 of 2,578 rows carry one
  (`fits_bed` 153, `wall_printable` 106, `sliced` 65, `holes_printable` 12; rows can carry
  several). Check the field before treating a row as print-verified.
* **Teacher-written programs.** Assistant turns were written by a stronger model and then verified
  by execution; verification is strong (kernel + slicer + dimensional checks) but it does not make
  them good engineering. A verified part can still be an ugly one.
* **Not print-tested.** Printability is a slicer/kernel verdict, not a physical print.
* **Three system prompts.** Rows were generated under three revisions of the system contract; the
  differences are wording, not tool semantics. (The per-row hash that distinguished them is
  stripped from this file.)

## What it is not

* Not an assembly dataset: every program must produce one connected solid.
* Not a single-turn dataset: rows are multi-turn tool loops (median 8 messages, max 19), and
  scoring a model trained on this through a one-shot prompt measures a contract it never saw.
* Not a design-aesthetics dataset: shape checks are coarse.

## Licence

Apache-2.0 for the data and the harness. CadQuery is Apache-2.0; PrusaSlicer is AGPL-3.0 and is
used here only as a local tool, not redistributed.
