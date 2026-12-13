# Docs index

Everything here is written to be read. Start with the full v2 record if you are evaluating the
project; the rest is the working record behind it.

## The two that matter

| doc | what it answers |
| --- | --- |
| [`reviews/partcraft-v2-full-record.md`](reviews/partcraft-v2-full-record.md) | **The v2 result and the whole process.** 2.7% → 53.3% executable on 150 frozen cases, dataset curation and cleaning, the training path and its silent mask/loss bugs, the stage-2 RFT attempt and its confound, costs, and every unfinished item. |
| [`research/finetune-run-1.md`](research/finetune-run-1.md) | **The v1 run (history).** 6.0% → 58.7% executable on 235 frozen cases, the exact decoding contract both arms ran under, what was trained, the four defects the run exposed, and what the next run must fix. |
| [`design.md`](design.md) | **The whole design.** The model output contract, the subprocess safety boundary, the measurement schema, the print judge, the training recipe, and the phase gates. Long on purpose; every claim has a section number the write-up can cite. |

## Plans

| doc | what it is |
| --- | --- |
| [`revised-plan.md`](revised-plan.md) | The v2 curation and training plan: general functional CAD and mechanisms promoted to first-class scope, the four-tier verification stack, and the SFT/DPO mix. Supersedes the four-family ceiling in `design.md`. |
| [`plan-phase0.md`](plan-phase0.md) | How the CPU-only harness was built: executor, measurement, DfAM checks, slicer, receipts. |
| [`request-taxonomy.md`](request-taxonomy.md) | How open-ended requests are generated: what to build plus what it has to fit, with context as optional flavour. |

## Research (measured and cited, claim-labelled)

| doc | what it covers |
| --- | --- |
| [`research/3d-coder-training-survey.md`](research/3d-coder-training-survey.md) | Twelve published CAD-code systems, what each actually measured, and where this project's method sits against them. Claim labels throughout: measured, paper, card, estimate, inferred. |
| [`research/request-pilot.md`](research/request-pilot.md) | 22 open-ended requests through a teacher model, run twice: before and after the defects the first run exposed. |
| [`research/teacher-pilot.md`](research/teacher-pilot.md) | 32 hand-authored `PartSpec` cases across four families, family-graded. Superseded by the request pilot for open-ended work. |
| [`research/dataset-sourcing.md`](research/dataset-sourcing.md) | What candidate public corpora actually contain, before any teacher prompt or acceptance gate is chosen. |
| [`research/image-gen-research.md`](research/image-gen-research.md) | Image synthesis options for the vision path, with the reason this project decided there are no real photographs. |
| [`research/model-vault-concurrency.md`](research/model-vault-concurrency.md) | Sizing and concurrency for a hosted model endpoint: cost per replica, what the vendor does and does not publish, and the identifiers that actually work. |

## Implementation

| doc | what it is |
| --- | --- |
| [`design-directions/dashboard.html`](design-directions/dashboard.html) | The local dashboard, served by `partcraft.web.app`. It is a real page, not a mockup: `dashboard.js` drives the run API. |
