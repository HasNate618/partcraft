---
license: apache-2.0
tags:
  - cad
  - cadquery
  - 3d-printing
  - code-generation
language:
  - en
---

# PartCraft v2 dataset

Canonical dataset card: <https://huggingface.co/datasets/hasnate/partcraft-cad>.
This file is kept in sync with the Hub dataset README. The full record is
[`docs/reviews/partcraft-v2-full-record.md`](docs/reviews/partcraft-v2-full-record.md).

## Contents

| file | what it is |
|---|---|
| `train/corpus.jsonl` | Earlier corpus revision (v2 as first assembled). |
| `corpus-v2-clean.jsonl` | The corpus the shipped epoch-2 model trained on: 2,578 rows, 6,641 training targets, sha256 `f67f5463ce9a5e52e079f602ff2efa30d26968c88df2106c44c70bc540b03abf`. Differs from `train/corpus.jsonl` only by three internal curation fields stripped during cleaning. |
| `corpus-v2-clean.manifest.json` | Row/target counts, input hashes, cleaner settings. |
| `stage2-rft.jsonl` + manifest | Stage-2 on-policy RFT set: 430 rows (155 epoch-2 rollout winners + 275 anchors). |
| `eval-v3/` | Frozen held-out bank: 218 cases with frozen 150- and 50-case subsets, manifests and hashes. |
| `SHA256SUMS.txt` | SHA-256 for every file above. |

Eval-v2 slices (363 prompts) and earlier manifests remain in `eval-v2/`
and at the repo root; the v3 bank is the one behind the headline results.

## How the corpus was made

No scraped CAD code. A teacher model worked the same `build`/`edit` agent
loop the student is trained on, on sampled requests; every trace was
executed by OpenCascade, measured, checked against its prompt, and sliced
with a pinned PrusaSlicer profile. Only turns that produced
gate-accepted parts became training targets, so corpus quality does not
depend on trusting the teacher. Every row carries provenance (endpoint,
model, seed). Two labelling bugs were caught by auditing records against
raw receipts and fixed before v2: failures recorded as successes, and
refusals recorded as successes.

Cleaning (`scripts/clean_corpus.py`): trailing messages dropped, reasoning
stripped from non-target turns, most aborted-turn/nudge-retry pairs removed
(they had reached about 63% of corpus bytes at 0% supervision) with a
deterministic 15% hash sample kept so post-truncation recovery stays in
context. A byte-identity gate refuses to write unless every training
target survives dict-identical.

## Known limits

One connected solid per request; no assemblies. Printability is a slicer
verdict under one pinned profile, not a physical print. Geometry checks
exist only for a minority of eval cases (19 of 71 dimensioned cases carry
checks in the tuned arm), so geometry rates rest on small denominators;
execution and print-ready cover the full bank. Corpus files are
model-generated output collected through third-party teacher APIs, kept
for reproducibility and research use; they are not relicensed by this
repository (Apache-2.0 applies to the harness code; see the repo LICENSE).
