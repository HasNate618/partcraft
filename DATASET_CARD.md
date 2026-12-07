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

# PartCraft CAD transcripts

647 curated request → CadQuery-program transcripts, judged by OCCT and PrusaSlicer rather than by
another model. Plus 166 preference pairs derived from them.

## What one row is

```json
{
  "case_id": "req-001326716957",
  "tier": 3,
  "bucket": "prompt_verified",
  "train_on": ["assistant"],
  "print_ready": false,
  "turn": 1,
  "messages": [
    {"role": "system", "content": "<contract: one fenced python block or a refusal>"},
    {"role": "user", "content": "I need a cap that seals a 38 mm jar. ..."},
    {"role": "assistant", "content": "```python\nimport cadquery as cq\n...\n```"}
  ]
}
```

A revision row carries four messages (`user`, `assistant`, `user`, `assistant`): the request, the
program, the follow-up ("make it 15 mm taller"), and the revised program. Only assistant turns are
trained on.

## Provenance

Every row came from a real generation-and-judge cycle, not from editing a model output by hand:

1. A request was sampled from a parametric sampler (~1,000 requests) or written by hand.
2. A teacher model wrote a program.
3. **OCCT executed it.** Programs that did not run were retried, then dropped.
4. **Measurements were checked against the request.** Bounding box, holes, walls, features.
5. **PrusaSlicer sliced it** with one fixed PLA/PETG/TPU profile on a 250 x 210 x 210 mm bed.
6. A curator assigned the row to a bucket:
   * `prompt_verified` (518) — the build answers the prompt
   * `spec_correct_unprintable` (101) — the build is right and does not print
   * `refused_correctly` (28) — the request was impossible and the refusal was verified

There are **no** `PartSpec` gold rows: every row is open-ended, judged by measurement and prompt
checks rather than by a hand-written reference program.

## Known defects, disclosed

* **Contradictory requests.** The sampler drew a part's size and its target independently on one
  code path, producing rows like *"a housing that covers a 193 mm pot. About 164 mm across."*
  `scripts/audit_corpus.py` flags **12 of 647** rows with a rule that can prove the contradiction;
  `corpus-coherence.jsonl` lists them by `case_id` with the reason. The sampler is fixed (a spanning
  part may no longer undershoot its target), and a rebuilt bank at a fresh seed produces **0**
  contradictions in 292 sampled prompts (171 template-voice and 121 reworded).
* **One template voice.** Most prompts are rendered by one function, so they share sentence order
  and vocabulary. A reworded subset exists in the evaluation bank, not in this training set; a model
  trained here scored 48.0% execution on template-voice eval prompts and 52.9% on reworded ones, so
  the template is not doing the work.
* **Teacher-written programs.** The assistant turns were written by a stronger model and then
  verified; verification is strong (kernel + slicer + assertions) but it does not make them good
  engineering. A verified part can still be an ugly one.
* **Printability is a label, not a gate.** 101 rows are correct and unprintable on purpose: the
  corpus records what happened rather than imagining a perfect dataset.

## Preference pairs

`corpus-pairs-rejudged.jsonl` holds 166 pairs: a chosen answer that satisfies the kernel and the
request's checks, and a rejected answer that does not, with both arms re-judged under the same
harness. Leakage between the pair's prompt and the frozen eval bank is refused by a test.

## What it is not

* Not an assembly dataset: every program must produce one connected solid.
* Not a design-aesthetics dataset: shape checks are coarse.
* Not a print-and-fit dataset: printability is a slicer verdict, not a physical print.

## Licence

Apache-2.0 for the data and the harness. CadQuery is Apache-2.0; PrusaSlicer is AGPL-3.0 and is used
here only as a local tool, not redistributed.
