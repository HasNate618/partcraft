# PartCraft v2 — Full Record

> **Compiled:** 2026-12-12 16:39:00 UTC (teacher-arm recount time; see §6.6 — the teacher top-up was still running at compile time, so teacher counts are a labelled snapshot, not a final arm result).
> **Sources (read in full):** `docs/reviews/v2-record/01-code-and-training.md` (code & training), `02-evals-and-results.md` (evals & results), `03-data.md` (data), `04-process-and-costs.md` (process, timeline, costs, incidents). Primary sources consulted for conflicts: `box-pull/eval-v3/compare.txt`, arm `arm.json` files, `data/sft/corpus-v2-clean.manifest.json`, `box-pull/stage2/stage2-rft.manifest.json`, `data/cases/eval-v3/manifest.json`, `box-pull/meta/provenance-epoch2.txt` et al..
> **Rules of this compile:** verified numbers are preserved exactly; no figure is invented. **UNVERIFIED** markers from the sources are kept. Where the four source files or their secondary sources conflict, the primary source (pulled records / `compare.txt` / manifests) is preferred and the conflict is flagged in a `> **Conflict note:**` block. The teacher arm is still running its top-up: §6 teacher numbers are the fresh recount at the labelled time below, superseding the 83-case snapshot in source 02.

## Contents

1. Title + TL;DR executive summary
2. Process, timeline, decisions, and costs
3. Data
4. Code and training path (including incident/fix history)
5. Stage 2 RFT — rollouts, dataset, and training
6. Evals and results
7. Downfalls, open risks, and unfinished items
8. Appendix: artifact inventory, key commits, frozen-bank hashes

---

## 1. TL;DR executive summary

**Headline results — eval-v3-150, Q8_0, agent loop, I5 sampling** (150 frozen cases: 79 casual / 71 dimensioned):

| arm | exec | print-ready e2e | geometry e2e (scored only) |
|---|---:|---:|---:|
| base (`base-q8`, Qwen3.5-4B base) | **2.7% (4/150)** | 2.7% (4/150) | 0.0% (0/146) |
| epoch-2 tuned (`tuned-q8`, local) | **53.3% (80/150)** | 48.3% (72/149) | 10.1% (9/89) |
| stage-2 (`stage2-q8`, box) | **44.0% (66/150)** | 43.3% (65/150) | 10.9% (11/101) |

- **Stage-2 verdict: nominal regression, not statistically separated, and confounded.** Stage-2 is −9.3 pts on exec vs epoch-2 (44.0% vs 53.3%; 28 stage-2-only wins vs 42 tuned-only losses; McNemar exact p = 0.1196; paired-bootstrap 95% CI [−20.0, +1.3] pts — recomputed in source 02, **not** present in `box-pull/eval-v3/compare.txt`). E2E print-ready is −4.7 pts (p = 0.4704) and e2e geometry is +3.0 pts on the shared-scored subset (p = 0.7905). The 150-case bank cannot separate stage-2 from epoch-2, and the stage-2 arm ran on the box (2 servers, 12 workers, q8_0 KV, reasoning budget 6144) while epoch-2/base ran locally behind a single recorded endpoint with **UNVERIFIED** server flags — so no part of the delta can be attributed to model vs harness from these records (§6, §7). Epoch-2 (`tuned-q8`) remains the best verified student artifact on this bank.
- **Both tuned arms crush base** (vs-base paired deltas match `compare.txt` exactly: stage-2 exec +41.3 pts, tuned exec +50.7 pts, both p ≤ 3.8e-16 recomputed). The dominant tuned/stage-2 failure is now `invalid_solid@measure` (32/35 cases: programs ran but produced zero/≥2 solids or non-watertight results), replacing base's dominant `api_hallucination@execute` (85).
- **Teacher reference (partial, still topping up):** see the labelled fresh recount in §6.6 (at compile time: 96 of 150 attempted, 82/96 = 85.4% exec) — an upper-bound reference on an incomplete, non-random subset, not a completed 150-case arm.
- **Box status: pending destruction, cost accruing.** The rented Vultr box (`vcg-a16-12c-120g-32vram`, instance `fdd6099c-9ca2-4468-839d-f7385c8c828e`, $0.942/h) had **not been destroyed** at record time because the Vultr API key in `~/.vultr-cli.yaml` expired; destruction is pending key renewal (expiry itself UNVERIFIED from repo sources). Every further hour adds $0.942 (§2, §7).
- **What was shipped:** epoch-2 LoRA (r32, 2 epochs, 24,576 context, checkpoint parking) trained on the cleaned 2,578-row corpus (6,641 targets), merged text-only and exported to GGUF Q8_0; stage-2 was on-policy RFT (1,056 rollouts → 155 winners + 275 anchors = 430 rows; §5) trained 2 epochs further. Epoch 3 was deliberately deferred (loss already flat; §2.4).
- **Identified box cost ≈ $36.87** (residency lower bound $40.03), inside the $60 planning frame; the undestroyed box is the only open-ended term (§2.2).

> **Conflict note (headline):** `box-pull/eval-v3/compare.txt`'s header claims "same decoding settings; only the model differs." Sampling settings do match (§6.5), but serving harness does not (box vs local). Prefer the `arm.json` files + `box-pull/meta/scripts/eval_v3_box.sh` over that header sentence.
## 2. Process, timeline, decisions, and costs

> Lightly condensed from source 04. Incident narratives are in §4.5; decisions are §2.3.
### 1. Timeline: the git log as spine

278 commits on `main`, 2026-11-26 through 2026-12-12 (counted from
`git log --date=short --format='%ad'`). Per-date commit counts:

| date | commits | what the log shows that day (representative subjects) |
|---|---:|---|
| 2026-11-26 | 20 | Harness foundation: pinned CPU environment (`5fe34717`), CadQuery execute/measure (`18831cc9`), pinned PrusaSlicer judging (`aab610f5`), typed spec contract (`4f82d8a7`), dashboard (`0c6693e8`–`68698f2e`) |
| 2026-11-27 | 18 | Web/SSE dashboard hardening (`a938b689`, `824a03d8`, `358069b9`) |
| 2026-11-28 | 25 | Dataset curation loop (`b082d2d0`), teacher client (`d8d68491`, `4cb72df3`), offline spec checker (`73b66cd3`), frozen eval cases (`f9f354c4`) |
| 2026-11-29 | 6 | Teacher-pilot evidence (`dbb54713`), print-repair rules (`36087dba`) |
| 2026-11-30 | 4 | Simulated-user interview curation (`c8f01bad`, `34779668`) |
| 2026-12-01 | 10 | Request sampling deepened (`61e23a4b`, `1f0cd864`); curation recording failures as successes fixed (`e434b297`) |
| 2026-12-03 | 5 | Mechanism fixtures and mating frame (`bf793fec`, `16f7bb80`) |
| 2026-12-04 | 18 | Revisions as two-turn conversations (`5cb6cdac`), refusal-as-success (`1ea8d373`), per-case pilot verdicts (`c69937f0`) |
| 2026-12-05 | 3 | Training side so a corpus run produces rows (`bc681345`); judge-a-revision fix (`540a6ff1`) |
| 2026-12-06 | 16 | First fine-tune measured (`e48dd937`); DPO/repair stages and denominator fixes (`3e033d8d`); dataset-curation merged to main (`42c5cafe`) |
| 2026-12-07 | 26 | Second eval bank (`1b7f269f`); results recorded: "repair pays, DPO does not" (`6acc7c1c`); model/dataset cards (`7bbdb9d4`) |
| 2026-12-08 | 49 | Agent-loop contract (`dc053aa0`, `070c0469`); mask asserted against the real Qwen template (`5cf0d089`, `7bf94168`); rental runbook written (`34223b9c`); probe-before-paying gate (`84347d59`); DDP rank-per-card (`c0ab1e2b`) |
| 2026-12-09 | 11 | Checkpoint offload to host (`41a2edbd`, `a999d93f`); run artefacts untracked from git (`f1d4723e`) |
| 2026-12-10 | 41 | Corpus finalised and cleaned (below); loss/mask/offload fixes; box provisioning, preflight, and epoch-2 training start (below) |
| 2026-12-11 | 18 | Dynamic eval dispatch (`cd802074`); merge/export made runnable on the box (`86dda9ec`); web agent loop (`9147e687`–`21d05d7b`); stage-2 runbook dated 2026-12-12 written against it |
| 2026-12-12 | 8 | Stage-2 scripts (`95c1b40c`, `681fb35b`, `96678408`); rollout ordering fixes (`6cfd0ae2`, `533d3d33`, `c9c4f332`); refusal-11 loader shape (`5a57181a`, HEAD at time of writing) |

Key waypoints in prose:

- **2026-12-06 — first fine-tune (run 1).** `docs/research/finetune-run-1.md`
  records execution rising 6.0% → 58.7% on 235 frozen cases, trained in
  2 h 13 min on one A16 (≈$2.10 at that plan's rate, ibid.).
- **2026-12-08 — v2 agent contract.** The corpus shifts to a two-tool
  (`build`/`edit`) agent loop with a harness-owned gate (`dc053aa0`,
  `cb5ca835`, `e038384e`), the shape all later training/eval scoring uses.
- **2026-12-10 — corpus rebuilt clean, then the box.** `e034d754` records the
  v2 corpus as finished (2,434 rows, 144 split past 64k); the same day's
  commits clean it to 2,578 rows / 26.7M tokens (`bd3af1bd`, `ab7ca1fb`) and
  the rental box is provisioned and preflighted (timestamps in §2).
- **2026-12-10 → 12-12 — epoch-2 training, export, stage-2 RFT, eval arms.**
  Detailed in §2; stage-2 chain completed 2026-12-12T14:08:30Z
  (`box-pull/stage2/chain-status.txt`) and the `stage2-q8` eval arm finished
  2026-12-12T16:10:52Z (`box-pull/logs/eval-status.txt`).

#### On alleged filter-branch rewrites

The task brief asked to note filter-branch rewrites "if the log shows it".
It does not: there is no `.git/refs/original/`, no filter-branch reflog
entries, and no commit whose author date differs from its committer date
(checked over the full log). What the log *does* show is untracking, not
rewriting: `f1d4723e` (2026-12-09, "Stop tracking run artefacts and logs",
removing the 4,742 files a blanket add had swept in) and `25f3f855`
(2026-12-10, `.gitignore` for the raw curation). Whether a history rewrite
happened mid-session outside what this clone records is therefore
**UNVERIFIED** from the sources available here; no claim below depends on it.
### 2. The rented box run

Box: Vultr `vcg-a16-12c-120g-32vram`, 2× A16 16 GB, instance
`fdd6099c-9ca2-4468-839d-f7385c8c828e`, region ewr
(`box-pull/meta/provenance-epoch2.txt:5`; plan and $0.942/h rate in
`docs/runbooks/train-on-rental.md` §1). The box is billed per wall-clock hour
whether or not a job is running (runbook §12).

#### Phase durations (from pulled logs/manifests)

| phase | duration (source) | start → end | cost @ $0.942/h |
|---|---|---|---:|
| Provision → setup complete | **UNVERIFIED** duration; `box-pull/logs/setup.log` ends "SETUP-DONE" (torch 2.14.1+cu126, transformers 5.27.0, fla 0.6.0, 2 GPUs) | ≤ 2026-12-10T21:41Z (setup.log mtime 16:41 −05:00) | **UNVERIFIED** |
| Preflight sweeps | file mtimes 2026-12-10 16:45–17:50 −05:00 (`box-pull/meta/preflight*.json`, `park-49k.json`, `park-24k.json`) | 2026-12-10T21:45Z → 22:50Z approx. | ~1.1 h ≈ $1.00 (mtime-derived) |
| Epoch-2 (stage-1) train | `train_runtime` 101,800 s = **28.28 h** (`box-pull/logs/train.log` final line; corroborated in `provenance-epoch2.txt`: "Runtime 101,800 s (~28.3 h)", 276/276 steps, train_loss 0.48) | ≈2026-12-10T22:56Z → 2026-12-12T03:12Z (start derived: train.log mtime minus runtime; log itself carries elapsed-time only) | **$26.64** |
| Merge + manual GGUF export (epoch 2) | minutes (`box-pull/logs/post-train.log`: MERGE-DONE, EXPORT-DONE; mtime 2026-12-11T22:13 −05:00) — manual because the export script then lacked `--no-mtp`/dump parsing (§3) | 2026-12-12T03:12Z → ~03:13Z, plus base-textonly prep (`box-pull/logs/prep-base.log`, mtime 2026-12-11T23:07 −05:00) | < $0.10 |
| `tuned-f16` pilot + 150-case arm (started, then stopped) | pacing "≈8.3 min/case (~21 h / ~$20 for one arm)" per `docs/runbooks/stage2-rft-and-eval.md` Step 0 (2026-12-12); pilot log `box-pull/logs/pilot-tuned.log` (10 cases, mtime 2026-12-11T23:04 −05:00), `eval-tuned.log` (mtime 23:17 −05:00) | from 2026-12-12T04:17Z approx. until stopped per runbook Step 0 — exact stop timestamp **UNVERIFIED** | **UNVERIFIED** (between pilot at ~$0.03–0.10 scale and the ~$20 full-arm projection) |
| Rollout collection (stage-2) | `CHAIN-START` ×6 then `ROLLOUTS-DONE … records=1056` at 2026-12-12T12:34:10Z (`box-pull/stage2/chain-status.txt`); `box-pull/logs/rollouts.log` tallies 249 passed / 659 failed / 148 skipped of 1,056 (264 prompts × k=4) | last CHAIN-START 06:27:06Z → 12:34:10Z = **6.12 h**; first CHAIN-START 05:47:18Z → done = 6.78 h (six restarts; restart causes **UNVERIFIED** from chain-status alone) | **$5.77** (last-start) to $6.39 (first-start) |
| Stage-2 dataset build + dry-run gate | seconds: `DATASET-BUILT rc=0 2026-12-12T12:34:12Z`, `DRYRUN rc=0 12:34:27Z` (155 winners + 275 anchors = 430 rows; `box-pull/stage2/build-stage2.log`, `stage2-rft.manifest.json`) | 2026-12-12T12:34:10Z → 12:34:27Z | ≈ $0.00 |
| Stage-2 LoRA train | `train_runtime` **5,498 s = 1.53 h**, train_loss 0.3682, 52/52 steps, 2 epochs (`box-pull/stage2/stage2-train.log` final line: `{'train_runtime': '5498', … 'epoch': '2'}`); `TRAIN-DONE rc=0 2026-12-12T14:06:39Z` | ≈2026-12-12T12:35Z → 14:06:39Z (start derived) | **$1.44** |
| Stage-2 merge + export | `MERGE rc=0 14:07:06Z`, `EXPORT rc=0 14:08:30Z`, `CHAIN-DONE 14:08:30Z` (`chain-status.txt`, incl. `box-pull/meta/stage2-export.manifest.json`) | 14:06:39Z → 14:08:30Z = 1.9 min | ≈ $0.03 |
| `stage2-q8` eval arm (150 cases) | `ARM-START stage2-q8 2026-12-12T14:08:47Z` → `ARM-DONE stage2-q8 rc=0 16:10:52Z` (`box-pull/logs/eval-status.txt`); 66 success / 84 failed (`box-pull/logs/eval-v3.log`) | **2.03 h** | **$1.92** |
| `stage2-refusal` arm (11 cases) | `ARM-START stage2-refusal 2026-12-12T16:11:06Z`; no `ARM-DONE` line in the pulled `eval-status.txt` | started 2026-12-12T16:11:06Z; outcome/duration **UNVERIFIED** | ≥ $0.00 and accruing |
| Idle after last recorded activity | box **not destroyed** (see below) | from 2026-12-12T16:11:06Z onward | **$0.942/h, ongoing** |

#### Cost table and budget frames

Rate: $0.942/h (`docs/runbooks/train-on-rental.md` §1; same figure in
`docs/runbooks/stage2-rft-and-eval.md` header). Two budget frames:

- **$60 budget frame** (the planning figure in
  `docs/reviews/v2-finetune-readiness.md`: "$60 buys 63.7 h" at this rate).
- **~$97 account-credit frame** (supplied in the task brief; the $97 figure
  does not appear in the repo sources checked, so it is **UNVERIFIED**
  in-repo — it buys 97 / 0.942 ≈ 103.0 h).

| item | hours | cost | cumulative |
|---|---:|---:|---:|
| Epoch-2 train (28.28 h) | 28.28 | $26.64 | $26.64 |
| Rollout collection (6.12 h, last-restart frame) | 6.12 | $5.77 | $32.41 |
| Stage-2 train (1.53 h) | 1.53 | $1.44 | $33.85 |
| `stage2-q8` eval (2.03 h) | 2.03 | $1.92 | $35.77 |
| Preflight window (mtime-derived, ≈1.1 h) | ~1.1 | ~$1.00 | ~$36.77 |
| Merges/exports/builds (minutes each) | ~0.1 | ~$0.10 | ~$36.87 |
| **Identified-phase subtotal** | **~39.2** | **~$36.87** | |
| Residency lower bound: setup-done 2026-12-10T21:41Z → last known box activity 2026-12-12T16:11:06Z | 42.49 | $40.03 | covers the subtotal plus gaps (provisioning, waits, stopped `tuned-f16` interval) |
| Provisioning before setup-done + stopped-`tuned-f16` runtime + refusal arm + post-16:11Z idle | **UNVERIFIED** | **UNVERIFIED**, accruing at $0.942/h | |

Reading against the frames: identified phases (~$36.87) and even the full
residency lower bound ($40.03) sit **inside the $60 budget** (63.7 h), leaving
≈23.6 h of that frame; against the ~$97 (≈103.0 h) frame there is ≈62 h of
headroom. The stage-2 runbook's own planning figure — "~$30 remaining
(~31.8 h)" as of 2026-12-12 (`docs/runbooks/stage2-rft-and-eval.md` header) —
is consistent with this order of magnitude. The open-ended term is the
undestroyed box: every further hour adds $0.942 until destruction.

#### Box not yet destroyed — idle burn flagged

The instance (`fdd6099c-9ca2-4468-839d-f7385c8c828e`,
`box-pull/meta/provenance-epoch2.txt:5`) had **not been destroyed** at doc
time: per the task brief, the Vultr API key in `~/.vultr-cli.yaml` expired and
destruction is pending key renewal. The file exists (mtime 2026-12-05); its
contents were not read and expiry is **UNVERIFIED** from repo sources. Cost
consequence is not in doubt: $0.942/h continues to accrue with no job running
(the last pulled status line is `ARM-START stage2-refusal
2026-12-12T16:11:06Z`, `box-pull/logs/eval-status.txt`). At doc time this is
pure idle burn until the key is renewed and the destroy call is made; the
runbook's §12 warning — "this is the one step that costs money for nothing" —
applies verbatim.
### 2.3 Key decisions, with dates

| decision | date | source |
|---|---|---|
| Clean corpus out of git; cleaned corpus is the one that ships | 2026-12-10 | `25f3f855` ("Keep the raw 250 MB curation out of git"), `bd3af1bd` (2,578 rows, 83 MB, 26.7M tokens), `1c4d064f` (sha256-pinned manifest) |
| Aborted-turn pairs kept at a deterministic **15%** sample (recovery behaviour stays as conditioning, dead reasoning otherwise removed) | 2026-12-10 | `scripts/clean_corpus.py` `KEEP_PAIR_RATE = 0.15`; `docs/reviews/v2-finetune-readiness.md` Decisions §1; runbook §0 ("lowering that rate would recover them") |
| Train at the **24,576 ceiling** with checkpoint parking; 374/2,578 rows (14.5%) dropped whole, never truncated, `--allow-drops` taken deliberately | 2026-12-10 | `box-pull/meta/park-24k.json` (fits: 11.21 GiB peak, 267.5 tok/s; 32,768/28,672 OOM, `preflight-32k.json`); `docs/runbooks/train-on-rental.md` §0 table; epoch-2 command in `provenance-epoch2.txt` |
| **Dynamic dispatch** for eval: both endpoints in one invocation, next free card takes the next case (replaces static split) | 2026-12-11 | `cd802074` ("Dynamic eval dispatch: next free card takes the next case; tuned f16 first"); runbook §10 |
| **I5 sampling** binds student eval arms: temp 0.6 / top_p 0.95 / top_k 20 / presence_penalty 0.0, thinking on, greedy banned | spec; wired 2026-12-11 | `docs/specs/partcraft-v2-freeform-thinking.md` I5 (and A3 clarifying teacher ≠ arms); `8d9d7913` adds `--top-k`/`--presence-penalty` flags and binds the runbook arms to I5 |
| **Q8 eval switch**: stop the 150-case `tuned-f16` arm (≈8.3 min/case, ≈$20/arm projected) and evaluate the shipped `Q8_0` quant instead (≈half the decode time; benchmarks the exact artifact per spec I8) | 2026-12-12 | `docs/runbooks/stage2-rft-and-eval.md` Steps 0–1; actual arms run were full 150-case `tuned-q8`/`base-q8`/`stage2-q8` (`docs/reviews/v2-record/02-evals-and-results.md`), a widening of the runbook's planned 50-case subset (`96678408`) |
| **Local eval**: epoch-2 and base 150-case arms run on local hardware, not re-run on the box; only stage-2 (+ refusal) arms run on the rental | 2026-12-12 | `box-pull/meta/scripts/eval_v3_box.sh` header ("Epoch2/base 150-case arms already ran locally … and are not repeated"); arm sources in `02-evals-and-results.md` (`tuned-q8`/`base-q8` local, `stage2-q8` box) |
| **Stage-2 = on-policy RFT** (rejection-sampled SFT on epoch-2's own traces + crisp anchors truncated at first PASS) **over DPO/GRPO** | 2026-12-12 | `docs/runbooks/stage2-rft-and-eval.md` "Why Stage 2B": v1 DPO is single-turn/non-thinking and would need a custom chunked-loss trainer at double sequence VRAM; GRPO cannot finish 12k–24k rollouts + backward in budget. Implemented `95c1b40c` + `681fb35b`; executed per §2 (430 rows: 155 winners + 275 anchors) |
| **Epoch-3 deferred** (not run): loss already flat 1.23→1.96 epochs with cosine LR at 0; a third pass over off-policy traces would reinforce post-PASS rebuild loops without penalising 4B-specific failures | 2026-12-12 | `docs/runbooks/stage2-rft-and-eval.md` "Not Epoch 3" |

### 2.4 Cost reading (summary)

Identified phases total **~$36.87**; the residency lower bound (setup-done 2026-12-10T21:41Z → last known box activity 2026-12-12T16:11:06Z, 42.49 h) is **$40.03**. Both sit inside the $60 frame (63.7 h at $0.942/h) and the ~$97 credit frame (~103.0 h; the $97 figure is UNVERIFIED in-repo). The stage-2 runbook's "~$30 remaining (~31.8 h) as of 2026-12-12" is consistent with this order of magnitude. The open term is idle burn on the undestroyed box at $0.942/h.
## 3. Data

> From source 03 (all counts/hashes recomputed there from disk). Stage-2 RFT dataset detail is synthesised in §5; §3.3 below summarises it with a pointer so nothing is lost.
### 1. Training corpus lineage

#### 1.1 Raw inputs → cleaned corpus

| File | Rows | Bytes | SHA-256 | `train_on` targets |
|---|---|---|---|---|
| `data/sft/corpus-v2.jsonl` | 2,434 | 219,365,896 | `fb0a761be36c16fd30d887fb3ee9e1f56e18d371ec7ce6e50fa0a142568213c3` | 6,268 |
| `data/sft/corpus-v2-over64k.jsonl` | 144 | 36,309,933 | `2c213b9343473df6d8dac9c92f81c4431ddab5f6a4d2b9b8167e603415804c2e` | 373 |
| `data/sft/corpus-v2-clean.jsonl` | 2,578 | 123,559,187 | `f67f5463ce9a5e52e079f602ff2efa30d26968c88df2106c44c70bc540b03abf` | 6,641 |

Verified facts:

- The two raw files have **disjoint `case_id` sets** whose union is exactly the 2,578
  clean-corpus ids; 6,268 + 373 = 6,641 targets, matching the clean file.
- The split is consistent with the stored `conversation_tokens_estimate` field:
  `corpus-v2.jsonl` ranges 625–63,847 and `corpus-v2-over64k.jsonl` ranges 64,032–120,939
  (decimal 64k). The code/threshold that produced the split is **UNVERIFIED** — no splitter
  was found in `scripts/`; only the resulting ranges are observable.
- `data/sft/corpus-v2-clean.manifest.json` records exactly the clean row above
  (rows 2,578, bytes 123,559,187, `train_targets` 6,641) and both input hashes; recomputed
  `sha256sum` of all three files matches the manifest byte-for-byte.

#### 1.2 "Variant F" cleaning rules (`scripts/clean_corpus.py`)

The label "Variant F" itself occurs only in
`docs/reviews/v2-finetune-readiness.md:160` (see §01 of this record); what variants A–E
were is **UNVERIFIED**. The shipped rule set, in `clean_row`:

1. **Drop trailing messages** after the last `train_on` index — no gradient depends on them.
2. **Drop an (aborted assistant, nudge) pair** when *all* hold: neither message is a training
   target; the assistant turn has no content and no tool calls (`_is_aborted_assistant`);
   the next turn is a `<tool_response>` user message containing
   `"You ran out of output space"` (`_is_nudge`, `NUDGE`); and the following assistant turn
   carries fresh reasoning ≥ `MIN_FRESH_REASONING = 500` chars (`_fresh_reasoning`).
3. **Strip `reasoning_content`** from assistant turns that are not training targets,
   *except* the aborted turn of a kept pair (kept turns' thinking stays, `keep_reasoning`).

Gate: `_refuse_if_targets_moved` requires every `train_on` message to survive dict-identical
at its new index with the target count unchanged, else the run writes nothing.

**15% aborted-pair sampling.** `KEEP_PAIR_RATE = 0.15`; `sampled_in(case_id, rate)` hashes
`sha256(case_id)`, takes the first 4 bytes big-endian / 2³² < rate — per *row*, so a sampled
row keeps all its pairs. Recomputed on the raw union: **370 / 2,578 rows (14.35%)** are in
the sample (a hash sample, not an exact 15%).

Manifest cleaner counters (recomputed file agrees): `dropped_trailing` 355 messages,
`dropped_aborted_pairs` 1,524 pairs, `stripped_reasoning` 2,152 fields,
`min_fresh_reasoning` 500, `keep_pair_rate` 0.15. The manifest omits the `kept_pairs`
counter the code computes internally, so the kept-pair count is not in the manifest;
recomputed by adjacency scan: 756 aborted+nudge pairs remain in 674 clean rows
(raw union has 2,282 adjacent pairs; 1,524 + 756 = 2,280 — the other 2 fall in
dropped-trailing regions, which `clean_row` removes first).

#### 1.3 Retention at context budgets — recorded vs recomputed

Recorded source: `docs/runbooks/train-on-rental.md` §"What the corpus gives up at each
length" (and §5). The `box-pull/meta/preflight*.json` / `park-*.json` files all carry
`"retention": []` — they record *fit* (OOM/peak GiB), never retention. So 16,384 / 24,576 /
32,768 retention is recorded **only in the runbook**, and **49,152 retention is recorded
nowhere** in those files (**UNVERIFIED** as a recorded figure). Recomputation: tokenizer
from `box-pull/adapters/r32/` (the pulled stage-1 adapter tokenizer), `build_example(...,
max_length=NO_CAP, enable_thinking=True)` per row via `partcraft/training.py`, rows longer
than a budget dropped whole (never truncated).

| max_length | Rows kept (recorded → recomputed) | Share | Trained tokens (recorded → recomputed) |
|---|---|---|---|
| 16,384 | 1,555 → 1,555 | 60.3% | 10.62M → 10,616,212 |
| 20,480 | 1,900 → 1,900 | 73.7% | 14.52M → 14,520,437 |
| 24,576 | 2,204 → 2,204 | 85.5% | 17.17M → 17,172,967 |
| 28,672 | 2,326 → 2,326 | 90.2% | 18.66M → 18,664,672 |
| 32,768 | 2,408 → 2,408 | 93.4% | 20.04M → 20,044,150 |
| 49,152 | **not recorded** → 2,550 | 98.9% (recomputed) | **not recorded** → 22,244,287 |

Every recorded kept-row count and trained-token figure reproduces exactly. Uncapped
recomputed totals: 39,139,238 sequence tokens, 22,802,928 trained tokens, longest row
67,651 tokens, 0 rows failing to render.

**Discrepancy flagged:** the runbook prose (§5) says "2,578 rows, 37.60M tokens, longest
~51.6k". That does not match the recomputed totals (39.14M sequence tokens, longest
67,651). Coincidentally, the recomputed *sequence* tokens retained at 49,152 are
37,602,924 ≈ 37.60M. The cause of the prose figure is **UNVERIFIED**; the per-budget table
above is the part that reproduces.

#### 1.4 Trained-token composition (plain string counting)

Method (no tokenizer): for every `train_on` message in `corpus-v2-clean.jsonl`, count
characters of `reasoning_content`, of `content`, and of the `tool_calls[].function.arguments`
JSON strings. This is a full census (6,641 targets), cross-checked on a systematic
every-7th-row sample (369 rows). Characters are not tokens — for scale, the tokenizer
trained-token total above is 22,802,928 uncapped.

| Component (train_on turns) | Chars (census) | Share | Every-7th sample share |
|---|---|---|---|
| `reasoning_content` | 60,262,562 | 86.37% | 86.36% |
| `content` (prose/summary) | 3,636,161 | 5.21% | 5.35% |
| Tool-call arguments (JSON string) | 5,872,902 | 8.42% | 8.29% |
| **Total** | **69,771,625** | 100% | — |

Code-only variant: parsing the argument JSON and counting only the `program`/`old`/`new`
values gives 4,919,186 + 284,019 + 408,742 = 5,611,947 chars = **8.04%** of the char total
(excludes JSON keys/quotes/escapes). Tool calls in train_on turns: `build` 2,472, `edit` 1,799.
Non-empty `content` in 4,535 / 6,641 train_on turns. For comparison,
`docs/runbooks/stage2-rft-and-eval.md` §0 claims 86.8% reasoning / 8.5% code by an unstated
method — consistent in magnitude with the census above; its exact denominator is
**UNVERIFIED**.
### 2. Eval banks

#### 2.1 v1 — `data/cases` (235)

| File | Rows | SHA-256 |
|---|---|---|
| `data/cases/eval.jsonl` | 48 | `406b52cf8ff6bff137791605a0f06ced893b4a695dc93d0cbcf19ab4549b8c23` |
| `data/cases/eval_open_ended.jsonl` | 12 | `564cee539ee6d7578c5f12ed8093fafe412006d5e7a840ec7b8e5f66c25cc799` |
| `data/cases/eval_sampled.jsonl` | 175 | `bfa37db93246d4627de8924b2a1c2dd4829705bcc85e821aa30f9839349df4f1` |
| **Union** | **235** | ids disjoint across the three files (recomputed) |

48 + 12 = 60 hand-authored + 175 sampled = 235, matching `docs/design.md:1735`
("235 eval cases now exist (60 hand-authored, 175 sampled)"). No bank-level manifest or
seed is recorded for v1 in these files (**UNVERIFIED** beyond the file hashes above).

#### 2.2 eval-v2 — 363 prompts in five slices

Assembled by `scripts/assemble_eval_v2.py` (which refuses duplicate ids) from
`data/cases/v2/` parts; the sampled/refusal generation is `scripts/build_eval_v2.py`
with `V2_SEED = 910001`. Slice rows are full case shape; `prompts.jsonl` is the
prompt-only serving shape (`case_id` + `prompt`).

| Slice (`data/cases/eval-v2/`) | Rows | `spec: null` / assertable | SHA-256 |
|---|---|---|---|
| `eval.jsonl` | 48 | 0 / 48 | `5d665da72732f1fb234631fa3f04bb5fcdcd65dc7ee6105293be8bbf7a7ee0dc` |
| `open.jsonl` | 12 | 12 / 0 | `ecb80064d5d362c3e8123d99308b3f6bd0f3a89fa6a9b4fd90f337ebae3a9ba3` |
| `sampled-template.jsonl` | 171 | 171 / 0 | `1e4d888af8ecab6d765c0a396c2995a70848e8d26877dea75203443bc0f3f91c` |
| `sampled-human.jsonl` | 121 | 121 / 0 | `288fa54a5cca7478239fab7baec699f5188a2709a6313fb33d650cce8e44c865` |
| `refusal.jsonl` | 11 | 11 / 0 | `e73bb55486c87a82d8bca2eb325d0da10556c1a78431b45095bfd6def9c802ef` |
| `prompts.jsonl` (union) | **363** | — | `0acbc7c8cdee1145fce6c42c56114e44263d0a9354bcb486d584d6b20bf34f8b` |

48 + 12 + 171 + 121 + 11 = 363, and recomputed id union of the five slices equals the
`prompts.jsonl` id set exactly. The sampled slices are *fresh* draws (ids disjoint from
v1's `eval_sampled.jsonl`, zero prompt-text overlap recomputed), not copies of the v1
sampled 175. `sampled-human` rows carry `-rw1`-suffixed ids (rewrites); the rewrite
input file is a `/tmp` path in `assemble_eval_v2.py`'s defaults, so its exact provenance
is **UNVERIFIED** from the repo — the resulting bank file above is what is verified.

**Refusal-11 origin.** `data/cases/eval-v2/refusal.jsonl` (11 rows, tier 3,
`assertable: false`, `print_intent: false`, `feasible: false` in each embedded
`request`): generated by `build_eval_v2.py:build()` where `spec.expects_refusal`
routes a sampled `RequestSpec` (seed 910001) to the impossible slice instead of the
answerable one. Recomputed `impossible_kind`: **contradictory 7, exceeds_bed 4**
(mechanisms: an enclosure smaller than its target, or a size over the 250 mm bed limit
minus margin — the two rules in `contradiction()`/`oversized()`). The same 11 rows appear
byte-identical at `data/cases/v2/refusal.jsonl` (same SHA-256, recomputed), and
`data/cases/eval-v2/refusal-cases.jsonl` (11 rows,
`f0f5a0cdde81a41026f57bd3dab790f91f88c0b8c51d8b3b31c946a49cd98677`) is the loader-shaped
projection (tier 2, `category`/`prompt_style` null) weakened for `run_arm.py`;
`box-pull/eval-v3/stage2-refusal/runs/` holds one run dir per refusal id under the same
11 ids (recomputed listing).

#### 2.3 eval-v3 — 218 bank, frozen 150, frozen 50

Generator: `scripts/build_heldout_v3.py`, which reuses `scripts/build_prompt_bank.py`
(`SYSTEM`, `CATEGORIES`, `ask`, `contract_violation`, and `similar`) with model
`deepseek-v4.1-flash-1017:free` at `https://api.vultrinference.com/v1`
(`data/cases/eval-v3/manifest.json`). **Disjointness method:** a candidate is refused if
its normalized text equals a held-out prompt, or if token-set Jaccard
`similar()` ≥ 0.8 against any held-out/already-kept prompt (`tokens()` = `[a-z0-9]+` set,
lowercased), or it mentions a material/printer (whole-word regex), or it violates the
single-solid contract (`contract_violation`: over-bed > 245 mm under `--strict-bed`,
thin wall < 1 mm, multi-body language). The held-out list defaults to
`corpus-v2-clean.jsonl` (first user prompt per row) + `eval-v2/prompts.jsonl` +
`eval.jsonl` + `dev.jsonl` = 2,578 + 363 + 48 + 32 = **3,021** — recomputed exactly,
matching the manifest's `held_out_prompts`. Independently recomputed: 0 of the 218 bank
prompts equal any held-out prompt after normalization, 0 have Jaccard ≥ 0.8 against any
held-out prompt, and 0 internal similar pairs within the bank.

| Bank file (`data/cases/eval-v3/`) | Rows | casual / dimensioned | SHA-256 (recomputed = manifest) |
|---|---|---|---|
| `prompts.jsonl` | 218 | 115 / 103 | `136686be84a3045d133ae7d212eb446b1ae5c5c1a4edd0cc53fab630b4bec96a` |
| `cases.jsonl` (loader shape, `spec: null`, tier 2) | 218 | 115 / 103 | `ce3782fb20ebb5c884e801d0e50e322593c465189e1054134eb7360cad6a8041` |
| `prompts-150.jsonl` (frozen subset) | 150 | 79 / 71 | `25b226b6bd25a64dd545d969b34527a0825c71714590b84fbae5dd3b7c80126c` |
| `cases-150.jsonl` | 150 | 79 / 71 | `3b085f70d477a254b2e72c3d137ebb756e4431278e62648942dc561b9608f0cd` |
| `cases-50.jsonl` (frozen subset of the 150) | 50 | 26 / 24 | `95effe4a965610abb462ab24b5fb925373ff7ce9251caeb216233478778e1df3` |

Manifest/mining facts (all recomputed where a file exists):

- Bank: 218 cases, refused during generation `over_bed` 8, `material` 6, `multi_body` 6
  (manifest `refused`; the generating run itself is not re-derivable — **UNVERIFIED**
  beyond the manifest record).
- Frozen 150: `stratified_subset` in `build_heldout_v3.py` — largest-remainder allocation
  proportional to style share, `random.Random(seed)` shuffle within style, `case_id`
  sort; seed **20261210** (manifest `subset.seed`). Re-running reproduces the exact
  150 ids in order. Covers all 14 categories.
- Frozen 50: `scripts/build_eval_subset.py` over `cases-150.jsonl`, stratified by
  (category × prompt_style) with largest-remainder allocation and per-stratum seeds
  `sha256(f"{seed}:{key!r}")[:8]`; seed **20261212** (`cases-50.manifest.json`, 27 strata
  listed there). Re-running reproduces the exact 50 ids; the 50 are a subset of the 150,
  which are a subset of the 218 (id-set inclusion recomputed).
- `cases*.jsonl` are `open_ended`/`spec: null`/`assertable: false` — geometry is unscored
  by construction (`to_case()` in `build_heldout_v3.py`); per-style reporting joins on
  `prompt_style`/`category`.
### 3.3 Stage-2 RFT dataset — summary (full detail in §5)

430 rows (155 winners + 275 anchors, 847 train targets), built by `scripts/build_stage2_rft.py` from 1,056 epoch-2 rollouts over 264 frozen prompts. File SHA-256 `71957b37606b69449b336303fb0002233269d7fcce2bea695dbc9632287f7456` (recomputed = manifest). Full rollout counts, winner/anchor filters, and rejections are in §5.2–§5.3.

> **Conflict note (corpus token totals):** source 04's timeline records the cleaned corpus as "2,578 rows / 26.7M tokens" (commit `bd3af1bd` message), and the runbook prose (§5) says "2,578 rows, 37.60M tokens, longest ~51.6k". Source 03's recomputation (tokenizer from `box-pull/adapters/r32/`, `enable_thinking=True`) gives 39,139,238 sequence tokens uncapped, 22,802,928 trained tokens, longest row 67,651 tokens. Prefer the recomputed figures; the prose figures' counting basis is UNVERIFIED (37.60M coincidentally equals recomputed sequence tokens retained at 49,152). Per-budget retention in §3.1.3 reproduces the runbook table exactly.
## 4. Code and training path

> From source 01, read against working-tree HEAD `5a57181a` at source-writing time. §4.5 adds the incident/fix history cross-cut from source 04 §3.
### 1. Repository layout

```
partcraft/            the importable package (pyproject.toml: hatch packages=["partcraft"])
  training.py         mask construction (torch-free)          loss.py        chunked CE (torch-only)
  batching.py         padding measurement only                offload.py     checkpoint parking
  agent_loop.py       build/edit protocol, census wording     agent_arms.py  scored conversation driver
  arms.py             eval arms, EndpointPool                 executor.py    bounded CadQuery subprocess
  curation.py         offline corpus-building loop            pipeline.py    execute→slice→receipt glue
  print_judge.py      pinned PrusaSlicer judging              prompts.py     the one CAD_SYSTEM_PROMPT
  worker.py           in-subprocess measure + DfAM            teacher.py / repair.py / checking.py …
  web/  backends/  profiles/partcraft-default.ini
scripts/              CLIs: clean_corpus.py, train_lora.py, run_arm.py, export_gguf.py,
                      build_*.py, curate_*.py, collect_rft_rollouts.py, preflight_gpu.py, …
tests/                71 test files (test_training.py, test_loss.py, test_clean_corpus.py, …)
docs/                 specs/  reviews/  runbooks/  research/
data/                 sft/ (corpus-v2.jsonl, corpus-v2-clean.jsonl + manifest), cases/ (eval banks)
results/ adapters/ gguf/ prototypes/   run evidence and outputs, not source
```

Two structural decisions shape everything below:

- **Pure logic is torch-free; torch is an extra.** `pyproject.toml` puts
  `torch`, `transformers>=5.6.2,<6`, `peft`, `bitsandbytes` behind the
  `[train]` extra "on purpose: the pinned CAD environment must not pay
  three gigabytes of torch on every test run." `partcraft/training.py`
  therefore tokenises and masks without importing torch, and
  `partcraft/loss.py` is "imported only on a machine with torch."
  Consequence recorded in commit `46688eb3`: `test_loss.py` skips via
  `importorskip(torch)`, bare CI never ran it, and a real loss bug
  shipped undetected (see §2.3).
- **The mask is the product.** `training.py`'s module docstring states
  the thesis plainly: "The whole risk of this stage is the mask… Getting
  that wrong does not raise; it quietly teaches the student to write
  broken programs, and the loss curve looks better than the model does."
  Most of the fix history in §2 is a sequence of masks that were wrong
  in ways that did not raise.

#### The v2 training path, end to end

```
data/sft/corpus-v2.jsonl (+ corpus-v2-over64k.jsonl)
   │  scripts/clean_corpus.py            (§2.1  "Variant F")
   ▼
data/sft/corpus-v2-clean.jsonl + .manifest.json (sha256-pinned)
   │  scripts/train_lora.py --dry-run    retention_table / check_drops (§2.6)
   │  partcraft/training.py: load_rows → build_examples (concurrent)
   │     build_example → _render_text (TOOL_SPECS injected)
   │                   → _turn_spans (prefix route ⇒ marker route ⇒ refuse)
   │                   → labels = -100 except train_on spans
   ▼
ChunkedLossTrainer.compute_loss        (scripts/train_lora.py)
   │  _backbone_and_head (DDP-unwrapped) → backbone forward
   │  [--offload-activations / --offload-checkpoints, §2.5]
   │  partcraft/loss.py: chunked_lm_loss normalise by num_items_in_batch (§2.3)
   │  batching: train_sampling_strategy="group_by_length"             (§2.4)
   ▼
adapter (model.save_pretrained) → merge_adapter (--merge-only, CPU)   (§2.6)
   ▼
scripts/export_gguf.py: convert --no-mtp → dump → verify → quantise   (§5)
```

---

### 2. The v2 training path

#### 2.1 Corpus cleaning — `scripts/clean_corpus.py` ("Variant F")

**Naming caveat.** The label "Variant F" occurs in exactly one place in
the tree: `docs/reviews/v2-finetune-readiness.md:160` ("Clean the corpus
(Variant F) — done, 2,578 rows, 37.60M tokens, 93.4% fitting at 32768").
No variant A–E definition exists in code or docs that the author could
find (`grep -rn "Variant"` over `docs/ scripts/ partcraft/` returns only
that line). **UNVERIFIED:** what F was selected *against*. What can be
verified is the rule set the shipped cleaner implements, in
`clean_row` (`scripts/clean_corpus.py:78`):

1. **Drop everything after the last training target** (`clean_row`,
   the `range(last + 1, len(messages))` loop): no gradient depends on it.
2. **Drop an (aborted assistant, nudge) pair** when *all* of: neither
   message is in `train_on`; the assistant message is empty with no
   tool calls (`_is_aborted_assistant:41`); the next message is a
   `<tool_response>` user turn containing `"You ran out of output space"`
   (`NUDGE:33`, `_is_nudge:50`); and the following assistant turn carries
   fresh reasoning ≥ `MIN_FRESH_REASONING = 500` characters
   (`clean_row:34`, `_fresh_reasoning:58`). The rationale: a retry with
   its own reasoning is a fresh thought, so the dead turn is pure
   conditioning cost (~63% of corpus bytes per the docstring, all
   `label=-100`).
3. **Strip `reasoning_content` from non-target assistant turns** —
   except turns kept under rule 2's residue (below). Context, not
   targets; inference does not re-feed earlier thinking either.

**The recovery-behaviour carve-out** (the part that makes this "Variant
F" rather than "delete all dead turns"). Deleting every pair removed
the only context in which post-truncation recovery is learned.
`KEEP_PAIR_RATE = 0.15` (`:38`): 15% of rows keep their aborted pairs
whole, selected by `sampled_in:64` — the first 4 bytes of
`sha256(case_id)`, explicitly *not* Python's salted `hash()`, so reruns
sample identically. A kept pair's aborted turn also keeps its
`reasoning_content` (`keep_reasoning` set in `clean_row`), because
without it the transcript jumps from a dead turn straight to code.
`main:188` accepts multiple `--in` inputs, appends `--keep-pair-rate`
and `--min-fresh-reasoning`, refuses duplicate `case_id`s, and writes a
manifest beside the output (`<out>.manifest.json`, or `--manifest`)
recording output sha256, row/target counts, input hashes, and cleaner
settings. The checked-in manifest
(`data/sft/corpus-v2-clean.manifest.json`) records **2,578 rows, 6,641
train targets, 123,559,187 bytes, 355 trailing messages dropped, 1,524
aborted pairs dropped, 2,152 reasoning fields stripped**, from inputs
`corpus-v2.jsonl` + `corpus-v2-over64k.jsonl`. (Token counts from the
readiness doc are **UNVERIFIED** here — not recomputed.)

**The gate** is `_refuse_if_targets_moved:159`: after cleaning, every
`train_on` message must be byte-identical to the original (dict
equality), at its new index, with the same target count, or the row
raises and nothing is written. This is the property the whole script
exists to protect — rules may changed indices and context, never a
target.

History: `4e14d218` introduced the cleaner (three lossless edits +
byte-identity gate; 150/150 sampled rows verified identical trained
token ids through the real training path); `1c4d064f` kept dead-turn
thinking in kept pairs (614 rows), pinned the corpus by manifest hash
when it outgrew GitHub's limit, and took the corpus out of git;
`64e6e914` added the deterministic 15% keep-sample (860 rows keep the
pair, per its message; 120/120 dropped-tail rows verified identical).

#### 2.2 Mask construction — `partcraft/training.py`

`load_rows:66` is the first gate: JSONL parse errors, missing/empty
`messages` or `train_on`, out-of-range indices, and — critically —
any `train_on` index whose role is not `assistant` all raise. Training
on a user turn "teaches the model to write requests."

**Rendering.** `_render_text:133` calls the tokenizer's chat template
with `tools=TOOL_SPECS` (imported from `partcraft.agent_loop`) and
`enable_thinking`, stepping down through four argument combinations
for templates that accept only some of them. Passing the tools is load-
bearing (commit `070c0469`): without the definitions in the rendered
system prompt the student learns to emit `<tool_call>` blocks for tools
it was never shown. `_template_messages:94` bridges the wire format:
stored transcripts carry `tool_calls[].function.arguments` as a JSON
*string*, which Qwen3.5's template indexes as a mapping and rejects —
every tool row would have silently become a zero-example row (commit
`30c8c849`). Arguments are parsed to dicts; unparseable arguments are
preserved as `{"_unparsed": …}` rather than invented-empty, so the row
stays honest. A prefix the template refuses (e.g. system-only: Qwen
raises "No user query found") yields `None` per-prefix, not per-row —
that distinction is what makes the next step possible.

**Placing turns: two routes, then refusal.** `_turn_spans:334` must
express every message's span in character offsets of the *full*
rendering, then convert to token offsets.

- *Prefix route* (`_prefix_offsets:196`): render `messages[:k]` for
  each k; the spans are valid only if each prefix is a literal string
  prefix of the full text. Qwen3.5 is **not** prefix-consistent — it
  opens a thinking block only for turns after the last query — so this
  route returns `None` for exactly the rows that matter.
- *Marker route* (`_marker_offsets:285`): find `<|im_start|>(role)\n`
  markers in the full text and match the role sequence against
  `rendered_roles(messages):240`, which folds a run of `tool` messages
  into the single `user`/`<tool_response>` turn Qwen actually emits.
  A mismatch returns `None`. If both routes fail, `_turn_spans` raises:
  "refusing to guess where the trainable turn begins."
- *Token conversion* (`_token_bounds:308`): one encode with
  `return_offsets_mapping=True`, then `bisect_right` per boundary —
  replacing one re-encode per boundary (quadratic; commit `355d479d`),
  with the per-boundary encode kept as fallback when a tokenizer
  exposes no offsets, and a test asserting the two agree.

**The `rendered_turns` fix** (`rendered_turns:262`, commit `ea822b21`).
The marker route counts *rendered turns*; `train_on` counts
*messages*. When a tool run collapses to one rendered turn, the marker
route returned fewer spans than messages while `build_example` indexed
spans by message index — 73 corpus rows hit it: 69 raised `IndexError`
and **4 silently trained on the neighbouring turn (the user's next
question) with nothing raising**. `rendered_turns` maps each message
index to its rendered turn, built the same way as `rendered_roles` so
the two cannot drift, and `_turn_spans` expands marker spans back
through it (`offsets = [rendered[turn] for turn in rendered_turns(…)]`).
Out-of-range `train_on` indices are also refused by name rather than
wrapping onto the last turn (negative-index hazard).

**The marker-offset fixes.** Two, and they compound:

1. `070c0469` — a turn's span *started* at its `<|im_start|>` marker,
   so loss covered the role header the template itself emits.
   Starts now skip to just after the header's closing newline
   (`_marker_offsets`, "Loss on `<|im_start|>assistant` teaches the
   model to emit a role header"). The prefix route has the parallel
   guard (`_prefix_offsets`, assistant spans starting at `<` advance
   past the first newline).
2. `6aa7ab46` — a turn *ended* at the next turn's content start, which
   put `<|im_start|>user\n` inside the previous span. Ends now stop
   at the next marker's *start* (`ends = [start for start, _ in
   hits[1:]] + [len(full_text)]`). Commit message: 62 of 2,578 rows
   render by marker and were affected; found by reading trained spans
   back through the real tokenizer.

Current code (`training.py:285–305`) embodies both: starts after the
header newline, ends at the next marker.

**From spans to labels.** `build_example:398` tokenises the full
rendering (`add_special_tokens=False`); rows longer than
`max_length` return `None` — **dropped, never truncated** (cutting the
tail teaches an answer to an unseen question; cutting the head
amputates the system prompt). Labels are `IGNORE_INDEX = -100`
everywhere except inside `train_on` spans; a row with zero trained
tokens also returns `None`. `build_examples:445` tokenises
concurrently (`ThreadPoolExecutor`, ≤8 workers — "the tokenizer is
Rust and releases the GIL"; commit `58751938`, "eleven of twelve cores
were idle"), preserves row order via `pool.map`, and counts drops
under exactly two keys, `"longer than the context"` and `"nothing to
train on"` — the former named to match what `check_drops` tells the
user. `retention_table:498` re-tokenises uncapped (`NO_CAP = 10^9`)
and buckets kept rows by candidate budget, so `--max-length` is
chosen from measured survival, not percentiles.

#### 2.3 Chunked loss — `partcraft/loss.py`, incl. the bf16 history

The problem (`loss.py:1–30` docstring): Qwen3.5-4B's 248,320-token
vocabulary makes a `[batch, 4096, 248320]` fp32 logits tensor ~12 GB.
Chunking the forward is insufficient because autograd retains every
chunk's logits for backward (~4 GB at 4096 positions regardless of
chunk size; measured 5.27 GiB peak then death in backward).
`_ChunkedCrossEntropy:43` is therefore a custom `torch.autograd.Function`
whose forward sums cross-entropy over chunks of *labelled positions
only* (`labels != -100` rows are gathered before the projection), and
whose backward **recomputes one chunk of logits at a time** from the
saved hidden states/weight/labels. Peak memory is bounded by one
chunk, not the sequence. `chunked_lm_loss:109` shifts labels
(`labels[:,1:]` scored by `last_hidden_state[:,:-1]`), requires a
bias-free head, and divides by `num_items_in_batch` when given —
the modern-transformers contract under which the Trainer stops
dividing by `gradient_accumulation_steps` itself. Ignoring that
produced a logged constant 8.383 on a 1.05 loss (exactly 8× at
`grad_accum=8`): "uniformly wrong looks converged" (`3e033d8d`).

**bf16 dtype-bug history** (three distinct bugs, easily conflated):

1. `1eb919d8` "Cast both operands in the chunked matmul" — a bf16
   hidden state against an fp32 head is an error, not a cast. The fix
   casts chunk rows to `weight.dtype` before the projection
   (`chunk_rows = flat_hidden[start:stop][mask].to(weight.dtype)`,
   current `loss.py` forward). Caught on the box, where torch exists.
2. `810f93a3` "The parity check gave up before it started" — the
   *backward* bf16 bug. The backward matmul runs bf16 (`gradient` is
   cast to `weight.dtype`), but its result was assigned into an fp32
   accumulator: `index_put` refuses bf16-into-float. Tests could not
   see it because CPU tests ran fp32 weights on both sides. Current
   code casts explicitly at both landing spots: `(gradient @ weight).float()`
   into `chunk_grad_hidden`, and `gradient.float().t() @ rows.float()`
   into `grad_weight` (`loss.py:89–102`, comments intact).
3. `b726249b` "Keep the vocabulary head in bf16" — not a crash but a
   2× cost: `prepare_model_for_kbit_training` upcasts the head to
   fp32 (248320×2560: 2.54 GiB vs 1.27), and since the loss casts rows
   *to* the weight dtype, the projection degraded from a bf16 Tensor
   Core matmul to slow SIMT. `keep_head_in_bf16` (`train_lora.py:176`,
   gated on `--load-4bit`) casts the head back; its decision half
   (`head_needs_bf16:167`) is torch-free so the test runs without a GPU.

Adjacent history worth recording: `4bb193f3` stopped the loss crashing
on the *second* loss-carrying chunk — a loop counter shadowed by a
tensor accumulator (`scored += rows` where `rows` was a tensor);
the existing fixture had loss on one chunk only, so 0 + tensor was
harmless, and the fix deleted the dead counter (backward scales by
the caller's denominator). `46688eb3` corrects the record: the bug
*does* crash, and CI never ran the test because torch is an extra
(§1). **UNVERIFIED:** gradient-equivalence claims against a
full-logits reference are asserted in commit messages (`1eb919d8`:
"14 loss tests now pass there, including gradient equivalence");
not re-run in this review — the tests here require a torch install.

#### 2.4 Batching — `partcraft/batching.py` + `group_by_length`

`batching.py` (37 lines) contains **no sampler**. It contains one
measurement, `padding_multiplier:19`: paid tokens (each batch padded
to its longest row × rows) over real content, for a given order —
1.0 is perfect. The docstring quantifies the stakes on the v2 corpus:
random batching ≈1.8× real content, length-grouped ≈1.1×, pad-to-max
≈4.9× (commit `39b3c3ba`; the 51,642-token transcript among 800-token
rows is its motivating example).

The grouping itself is transformers' `LengthGroupedSampler`, selected
in `train_lora.py`'s `TrainingArguments` as
`train_sampling_strategy="group_by_length"` (`train_lora.py:563`) —
the transformers-5 spelling; the old `group_by_length` boolean no
longer exists (`pyproject.toml` pins `transformers>=5.6.2` for exactly
this reason). Lengths are inferred from the `input_ids` the dataset
already returns; the distributed case is handled by transformers.
Same commit (`39b3c3ba`) deliberately leaves
`ddp_find_unused_parameters=True`: `target_modules="all-linear"`
adapts the vision tower (`visual.*`), a text-only batch never touches
those parameters, and disabling the check fails the second rank's
all-reduce.

#### 2.5 Checkpoint parking — `partcraft/offload.py`

Two mechanisms with the same goal and different reach; conflating
them is the documented trap.

**`offload_activations:67`** (commits `41a2edbd`, `a999d93f`): wraps
the forward in `torch.autograd.graph.saved_tensors_hooks`. The pack
hook detaches tensors ≥ `min_bytes` (default 1 MiB,
`should_offload:59` — CUDA and large enough to repay PCIe latency)
to pinned host memory; the unpack hook returns each to its device
when backward asks. `OffloadStats:35` records tensors/GiB/pinned so a
run reports what actually moved instead of trusting the flag. It is
wired only around the backbone forward in
`ChunkedLossTrainer.compute_loss`, and `train_lora.py` refuses
`--offload-activations` combined with `--stock-loss` — the stock loss
projects the whole sequence through the vocabulary, "the allocation
offload exists to avoid."

**`offload_checkpoints:115`** (commit `e90878e4`): gradient
checkpointing stores each layer's *input* via `ctx.save_for_backward`
inside the checkpoint Function, which `saved_tensors_hooks` does not
see — measured, the first mechanism recovered 0.7 GiB of a 5 GiB
problem at 32768. `offload_checkpoints` therefore rewires each
module's `_gradient_checkpointing_func` to a custom
`OffloadedCheckpoint` autograd Function: forward parks the layer
input in pinned CPU memory (`pin_memory=True`, `copy_`) and runs
under `no_grad`; backward copies one layer's input back, restores
the forward RNG state (`fork_rng` + saved CPU/CUDA states), recomputes
the layer, and backprops through the recomputation. Small tensors
stay on device (`stays_on_device`). The function returns the rewired
layer count — the runbook expects "rewired 33 layers" (32 decoder
layers + backbone) and treats 0 as a silent no-op
(`docs/runbooks/train-on-rental.md`, step 6). What parking cannot
move is one layer's recompute peak (MLP gate+up+silu ≈1.8 GiB at
32768) — the measured wall that keeps 32768 out of reach on a 16 GiB
card even with parking on; 24,576 fits at 11.21 GiB peak. Those
measurements are from the runbook/commit messages (**UNVERIFIED**
here, not re-measured). The design point both mechanisms share:
where a tensor lives changes, arithmetic does not — "turn it on,
compare gradients, and require them to be identical."

#### 2.6 Training driver — `scripts/train_lora.py`

**Flags** (`build_parser:268`; defaults as coded):

| flag | default | notes |
|---|---|---|
| `--rows` / `--out` | required | SFT JSONL in, adapter dir out |
| `--base` | `Qwen/Qwen3.5-4B` | |
| `--merged` / `--merge-only` | none | also merge / merge-only-and-stop |
| `--rank` / `--alpha` / `--dropout` | 32 / 64 / 0.05 | LoRA |
| `--epochs` / `--learning-rate` | 3.0 / 1e-4 | cosine, warmup-ratio 0.03 |
| `--batch-size` / `--grad-accum` | 1 / 8 | |
| `--max-length` | 32768 | rows dropped whole, never truncated |
| `--allow-drops` | off | override the 10% refusal (below) |
| `--dry-run-lengths` | `8192,12288,16384,20480,24576` | retention budgets |
| `--seed` | 20261205 | |
| `--load-4bit` | off | NF4 QLoRA, bf16 compute, double-quant |
| `--device-map` | `single` | `single` = this rank's card; `auto` shards |
| `--stock-loss` | off | stock loss instead of chunked |
| `--loss-chunk` | 256 | trained positions per projection |
| `--merge-device` | `cpu` | see merge path |
| `--multimodal` | off | merge into vision class (see below) |
| `--offload-activations` / `--offload-checkpoints` | off | §2.5 |
| `--offload-min-mb` | 8 | MiB floor for parking |
| `--dry-run` | off | tokenise/mask/count, no device (`dry_run:658`) |

**Drop refusal** (`check_drops:232`, `DROP_TOLERANCE = 0.10`, commit
`9276afa2`): without `--allow-drops`, losing >10% of rows to
`--max-length` exits before training. Run 1's default 4096 kept 443
of 2,578 rows with only a summary line as symptom. The refusal names
counts per reason, because "raise --max-length" is the right fix only
for too-long rows, not for nothing-to-train rows.

**The DDP-unwrap fix** (`_unwrap:200`, `_backbone_and_head:210`,
commit `e90878e4`). `ChunkedLossTrainer.compute_loss` needs the
backbone and vocabulary head separately (only trained positions are
projected). Under `torchrun`, DDP wraps the model and proxies
`forward()` only — no `get_base_model`, `.model`, or `.lm_head` — so
every rank exited with `TypeError`; single-process runs never
revealed it because there is no wrapper. `_unwrap` strips `.module`
when present; `_backbone_and_head` then unwraps PEFT's `get_base_model`
and reads `.model` / `.lm_head`, raising loudly if either is absent.
Related placement history: `c0ab1e2b` gave each rank its own card via
`LOCAL_RANK` (`_device_index:47`, `_placement:52`) instead of both
ranks hardcoding `cuda:0` (Trainer cannot move a quantised model
afterwards). Checkpointing is enabled *after* PEFT wraps the model,
for the mirror-image reason: peft's rewrap would otherwise leave the
wrapped model recomputing nothing (12 GB of activations, OOM).

**Merge path** (`merge_adapter:597`). `--merge-only` exists because
under `torchrun --nproc_per_node=2` both ranks would merge the same
adapter into the same directory simultaneously, each needing the
whole ~8 GiB bf16 base on its card (commit `70a976c5`). The merge:
loads the base in bf16 on `--merge-device` (CPU by default —
`14e35738`: model + snapshot = 16 GiB on a 15 GiB card; CPU has
120 GB and takes seconds), snapshots `state_dict`, merges via
`PeftModel.merge_and_unload()`, then **counts changed tensors**
(`merge_changed_weights:152`) and **refuses a partial merge**
(`merge_shortfall:137` vs `modules_in_adapter:113` — each adapted
module contributes exactly one changed weight; peft's partial-match
path otherwise "ships the base model plus a fragment"). Zero changed
tensors also refuses, naming the likely cause: class mismatch.

Two compounding merge traps, both in current code:

- *Class trap* (`merge_class:59`, commits `6aa7ab46`, `14e35738`):
  training loads `AutoModelForCausalLM` (layers at `model.layers.*`);
  merging into `Qwen3_5ForConditionalGeneration` (`model.language_model.*`)
  matches no keys, peft does not raise, and the output is the base
  model wearing the adapter's name. Text-only is therefore the default;
  `--multimodal` opts into the declared architecture and is then
  refused if no `visual.*` tensors result.
- *Adapter-device trap* (`adapter_device:102`, commit `86dda9ec`):
  `--merge-device cpu` moves only the base; peft's
  `load_peft_weights` defaults to `infer_device()` = CUDA whenever a
  GPU is visible, so on a mid-training box the merge OOM'd on device 0
  — fixed by deriving the adapter device from the merge placement.
  The runbook additionally hides GPUs entirely during the CPU merge
  (`65f65211`).

Tokenisation in the driver uses `enable_thinking=True` for both the
dry run and training (`main`, `build_examples` call) — the corpus is
trained with thinking on; commit `e04ed23b` records stopping the
script from switching thinking off and dropping the vision tower.

---

### 3. The agent loop

#### 3.1 Protocol — `partcraft/agent_loop.py`

The split is the design: **the model decides what to try and when it
is done; the harness holds the program and owns acceptance.** The
model cannot see a slice failure or a thin wall, so it never decides
whether a part is acceptable (commit `dc053aa0`).

- `TOOL_SPECS` (top of file): two tools. `build(program)` — complete
  CadQuery source assigning one watertight solid to `result`;
  `edit(old, new)` — replace one exact passage and rebuild.
- `ProgramState:85`: the single canonical program plus build/edit
  counters. The program lives in the harness, not the model — a
  retyped program reopens every untouched line to transcription error.
- `resolve:154`: `build` strips an optional markdown fence
  (`strip_fence:97`); `edit` goes through `apply_edit:115`, which
  refuses zero matches ("editing a program it is not looking at") and
  multiple matches (ambiguous) rather than guessing. `parse_arguments:138`
  accepts JSON string or object. All refusals raise `ToolRefused` and
  change nothing.
- `census_text:185` (`CENSUS_VERSION = 2`): the observation the model
  reads back — **verdict first** ("PASS: printable, all gate checks
  clear" / "FAIL wall_printable: 0.40mm … needs >= 0.80mm"), then
  bbox/volume/solid/valid/watertight in fixed order and units.
  `wall_printable`, `holes_printable`, and `fits_bed` are **advisory**:
  measured and reported, but they do not fail the gate (a 520 mm riser
  is a legitimate request). Commit `723f2583` stamps the wording
  version so pre-change rows cannot be pooled with post-change rows
  as if one teaching signal. `failure_text:274` renders kernel errors
  with stage/code/message and the last 15 traceback lines.
- `finished:328`: the loop ends when a reply has no tool calls **and**
  non-empty content — an empty tool-free reply is a truncation, not a
  decision (`4f174a70`; it had ended 20 of 50 pilot cases with no
  build attempted). `nudge_turn:317` wraps harness nudges in
  `<tool_response>` so Qwen keeps prior reasoning (a bare user turn
  would silently drop every thinking block before it). `assistant_turn:287`
  preserves `reasoning_content` and tool calls — "a transcript that
  drops it produces rows with nothing to learn from."

#### 3.2 Scored conversation — `partcraft/agent_arms.py`

`run_conversation:58` drives one case through a caller-supplied
`chat(messages, tools=…)` transport (no transport owned here;
`TeacherClient.chat` in production, fakes in tests).

- **System-prompt sourcing** (`agent_arms.py:37`):
  `AGENT_SYSTEM = CAD_SYSTEM_PROMPT`, *imported* from
  `partcraft.prompts` — never restated. `prompts.py:17` defines the
  five-line prompt (expert CAD engineer; build before answering; one
  fenced program assigning a watertight solid to `result`; finish with
  a summary once the gate passes) and `CAD_SYSTEM_PROMPT_SHA256:30`.
  This is spec invariant I4 ("Teacher distillation, SFT formatting,
  evaluation, and the web app must all quote `CAD_SYSTEM_PROMPT`
  verbatim"). History: `0c686e8f` introduced the loop with the prompt
  as a constant; `80932577` found the constant was two of the corpus's
  five lines — prompt drift against the training distribution — and
  made it byte-identical, with a test.
- **Budget discipline:** every requested call is answered even past
  `max_calls` (default `DEFAULT_MAX_CALLS = 4`): a turn ending with
  tool calls and no results is a shape the model never saw and some
  servers reject outright; over-budget calls get a "not run: budget
  spent" tool result. `ToolRefused` is answered with the refusal text,
  not fatal — the corpus contains those refusals and recovering from
  one is trained behaviour.
- **One execution per call** (`80932577`): `resolve` mutates the
  program, then `_build:161` executes once; both the verdict text and
  the pass decision read that same result (running twice doubled
  eval wall-clock — kernel plus raycast DfAM per build).
- **`stop_on_pass`** (`run_conversation(..., stop_on_pass=False)`,
  commit `b7ee0723`): opt-in; ends the case at the first build that
  clears `_cleared:171` (`result.ok` and `dfam_pass`), answering any
  remaining calls in the turn with "not run: the build already passed"
  so the transcript stays well-formed, `stopped = "passed"`. Off by
  default because eval arms must see the loop exactly as trained,
  rebuilds included; on for rejection-sampled rollout collection, so
  a trace cannot contain a post-PASS rebuild.
- **Scoring the right program** (`80932577`): `result.program` is the
  last *passing* program if one exists (`scored = "passing"`), else
  the last written (`"last"`). Scoring the final edit penalised
  exactly the iterate-and-fix behaviour training teaches.
- **`verdict_for:214` / `gate_from:180`:** what the model is told after
  a call. `verdict_for` returns the note plus `failure_text` (kernel
  error) or `census_text(measurement, gate_from(result))`. `gate_from`
  builds the gate dict `census_text` reads from the executor's DfAM
  result only — this harness runs kernel + DfAM and has **no slicer**,
  so the reported verdict is weaker than the corpus rows carried
  (kernel + DfAM + pinned slicer). Two details: `printable` carries
  `dfam_pass` and is the only non-advisory check in the dict (a gate
  of only advisory checks read "PARTIAL: not gated" on every failure);
  measured wall/hole numbers ride along in `wall_readings_mm` /
  `min_hole_diameter_mm` / `warnings` so a failure says what to change.
  Pre-fix (`80932577`), `verdict_for` read `.gate` off the executor —
  which has `.dfam` — so the model was told "not gated" on every turn.

---

### 4. The eval harness

#### 4.1 Runner — `scripts/run_arm.py`, incl. I5 sampling flags

`run_arm` scores one model configuration over the frozen bank
(`load_cases`, split enforced: `--split eval|dev`, mixed banks are a
parser error). It is deliberately *not* curation: one answer per case
(`--max-attempts 1`; `>1` wires `partcraft.repair.repair_prompt` for a
repair arm, identically for base and tuned — the loop alone is the
control). `--agent-loop` swaps the generator for the §3.2 conversation
(commit `0499f58f`); results land in `results/arms/<name>/` with
`arm.json` recording the full settings (and, multi-endpoint, the
endpoint list and dispatch rule).

**I5 sampling flags** (`_extra_body:32`, parser ~`:75–85`, commit
`8d9d7913`). Spec I5 (`docs/specs/partcraft-v2-freeform-thinking.md:196`)
binds base *and* tuned eval arms to thinking-safe sampling:
`temperature=0.6, top_p=0.95, top_k=20, presence_penalty=0.0`,
`enable_thinking=True`, `max_tokens ≥ 12288` — never greedy, which
loops in thinking mode. The mechanism matters more than the numbers:
`--top-k` and `--presence-penalty` (plus `--repetition-penalty`) are
sent in the request body via `_extra_body` **only when passed**
(defaults `None`, field omitted entirely), alongside always-sent
`top_p` and `chat_template_kwargs.enable_thinking` when
`--disable-thinking` is set. The CLI's own defaults stay greedy
(`temperature=0.0`, `top_p=1.0`) — so an I5-conformant arm is one whose
*command line* carries the I5 values (the runbook now binds them,
`8d9d7913`); an arm that omits the flags runs greedy while `arm.json`
honestly says so. The module docstring in `_extra_body` is the point:
"an arm whose settings are written down but never sent is an arm that
quietly ran under different decoding." That bug class is real in this
history — `teacher_for` (`arms.py:226`, commit `614debb6`) previously
recorded temperature on every result while `TeacherConfig` defaults
sent 0.2 to every arm.

Also in `run_arm`: `--temperature/--top-p/--repetition-penalty`
parser flags were added after being missing (`f336bf57` "Give the arm
runner the arguments it already reads" — the code raised
`AttributeError` before sending a request); `--resume` continues
completed cases; progress prints every 25 cases.

#### 4.2 Endpoint pool — `partcraft/arms.py`

`EndpointPool:319` (commit `cd802074`): least-busy dynamic dispatch
over identical servers. `acquire()` under a lock increments the
minimum in-flight counter and returns that endpoint; `release()`
decrements; `snapshot()` exposes counts. The alternative — a static
split of the bank — idles whichever card drew the shorter cases while
the other finishes its half. Invariants the code enforces by
construction:

- One `run_arm` invocation builds one `TeacherClient` per endpoint
  with *identical* settings (`dataclasses.replace(arm, endpoint=…)`);
  the pool may choose **where** a case runs, never **how** it is
  answered. `arm.json` records `endpoints` + dispatch rule, so the
  routing is auditable from the artifact.
- `generate_with_agent_pool:372` dispatches **per case, at
  conversation start**: a whole agent conversation stays on one
  endpoint. Switching mid-conversation would discard the prefix cache
  and re-prefill every tool turn, and tool state is per-conversation.
- Single-endpoint runs keep the historical path (`generate_with` /
  `generate_with_agent`) byte-for-byte behaviours.

`_run_agent_case:281` bridges the loop back to the scorer's expected
shape: the program is handed back **fenced**
(`` ```python … ``` ``) because `extract_program` rejects raw Python —
unfenced, every case scored as `contract_violation` (`80932577`); a
case with no program returns the model's last words
(`_last_content:259`) so a refusal scores as a refusal, with
`finish_reason="agent_no_program"`.

#### 4.3 The gate chain — `executor.py` + `curation.py` + `print_judge.py`

There are two consumers of the same judges, and they differ in whether
the slicer runs. Precision here matters for reading scores.

**Common stem — `partcraft/executor.py`.** `execute:48` runs model
CadQuery in a bounded subprocess (`worker.py`, isolated env, rlimits
on address space/CPU/file size, wall-clock timeout with process-group
kill). With `model_output=True` it first applies the output contract
(`contract.extract_program`: exactly one fenced block) — failure is
`contract_violation` at stage `contract`, returned, not raised. The
worker (`worker.py:151–168`) executes, measures (`measure.measure_solid`:
valid/watertight/volume/bbox), checks DfAM (`check_dfam`, wall floor
overridable via `PARTCRAFT_MIN_WALL_MM` for living hinges), and writes
a `receipt.json`; the parent parses it into `ExecutionResult`
(`ok`, `measurement`, `dfam`, `error`, paths). No receipt → timeout /
signal classification (`timeout`, `kernel_exception`, protocol
`contract_violation`). **The executor never slices.**

**Path A — agent-loop turns (§3.2): kernel + DfAM only.** `verdict_for`
sees `result.dfam`; there is no slicer in the live loop. A "PASS" seen
by the model during eval is therefore a weaker claim than a PASS in a
training row (which carried the slicer verdict too) — stated in
`gate_from`'s docstring, and the reason eval PASS and corpus PASS are
not the same predicate.

**Path B — scored attempts (arms + curation): kernel → spec → slicer.**
`arms.run_case:74` reuses `curation`'s record shapes wholesale
(`ATTEMPTS_FILE`, `INDEX_FILE`, `execute_attempt`, `index_payload` —
"a report that reads one shape and a runner that writes another is
how a comparison quietly stops comparing"). Per attempt,
`curation.execute_attempt:715`:

1. `pipeline.run_program` → `executor.execute` with
   `slice_part=False` (curation owns the slicing decision).
2. If executed ok and the case has a spec: `checking.check_spec`
   against measured geometry. If the case is open-ended (`spec=None`):
   prompt expectations (`prompt_checks.extract_expectations` /
   `check_expectations`) and archetype shape checks instead.
3. **Only if ok and no spec failure**: `pipeline.slice_existing_run`
   → `print_judge.judge_print:242` — pinned headless PrusaSlicer
   (`profiles/partcraft-default.ini`, one thread per instance,
   isolated config home), G-code parsed by role
   (`parse_gcode:60`: part/support/skirt filament, M82/M83/G92
   handling), summary/warnings/stability warnings extracted.
   `print_ready` = slicer exit 0 **and** G-code produced **and**
   `dfam_pass` **and** no hard warnings. Slicer-unavailable and
   exceeds-bed are distinguished from `slice_error` — "your mesh is
   not manifold" must not be said of a part that is merely large.
4. `_attempt_outcome:492` folds it into one verdict: expected+observed
   refusal ⇒ `success`; transport error, kernel failure, spec fail,
   prompt-claim fail, or archetype fail ⇒ `failed`; where print is
   required (`_print_required`), anything but `print_ready is True`
   ⇒ `failed`. `_feedback_for:400` decides repair eligibility and
   packet kind (execution / spec / claim / shape / print / visual),
   refusing to spend repairs on refusals and withheld (program-less)
   replies. Truncation does not spend a repair
   (`MAX_TRUNCATION_RETRIES = 2`, `curation.py:83`).

Two framing facts: `CURATABLE_SPLITS = {"dev", "train"}` — the eval
split is frozen and *must never be curated* ("the leak is undetectable
after the fact"); and nothing on the runtime path imports `curation`
(module docstring) — corpus building and serving are separate codes
sharing only the judges.

---

### 5. GGUF export — `scripts/export_gguf.py`

The merged text-only bf16 checkpoint → `model-f16.gguf` →
`model-q8_0.gguf` + `model-q4_k_m.gguf` (`QUANTS:30`), with the stock
`mmproj` copied beside them (`--mmproj`, `136f53af`: previously it
recorded a path instead of copying, leaving the reader to find the
sidecar themselves). The exporter's stance: "every check that decides
whether the result is usable is text parsing, so it is testable on a
laptop" — conversion needs a pinned llama.cpp checkout (revision
recorded via `git rev-parse HEAD` into `export.manifest.json`), but
refusing a bad file needs only its dump.

**The two traps** (module docstring; `5ef93d5c` "Make the two GGUF
conversion traps mechanical instead of remembered"):

1. llama.cpp's Qwen3.5 converter can fuse `ssm_beta`/`ssm_alpha` into
   one tensor where the installed runtime looks for them separately.
2. A `Qwen3_5ForConditionalGeneration` config bypasses the converter's
   "text model has no MTP head" guard → `block_count 33` for 32 layers
   → runtime asks for `blk.32`.

**`verify_dump:90`** is the mechanical check (expected: 32 blocks,
24 Gated-Delta-Net layers, `EXPECTED_BLOCKS:28` / `EXPECTED_SSM:29`):

- `parse_block_count:69` — `block_count` from the dump; wrong count
  names the MTP cause and the `--no-mtp` remedy.
- `tensor_names:75` — names are the tokens ending in `.weight`
  *anywhere on the line*. The original anchored to line start, matching
  only the fixture format the tests invented; the real dumper prints
  `index | bytes | shape | dtype | name`, so a healthy file read as
  zero tensors / "not a hybrid model" (`f71eb042`).
- SSM layout: **either** fused (24 × `ssm_beta_alpha`) **or** split
  (48 × `ssm_beta`/`ssm_alpha`) is accepted, provided the count matches
  the layout — which one is right depends on the llama.cpp revision
  that built the loader; HEAD's fused form "verified on a real Q8_0,
  which served coherent output" (`86dda9ec` relaxed the earlier
  split-only rule). No SSM tensors at all ⇒ not a hybrid model.
  Phantom `blk.32.*` tensors are refused.
- `verify_config:129` runs *before* conversion: any
  `ForConditionalGeneration` architecture is refused ("merge without
  `--multimodal`"), as is a missing `architectures` field.

**`--no-mtp` history.** The flag existed as advice in error text
before it existed in the invocation. `f71eb042` finally passes it
unconditionally to `convert_hf_to_gguf.py`: without it the converter
adds the MTP head (`block_count 33`) and `verify_dump` correctly
refused a file the exporter itself had just produced — "how the
epoch-2 export failed on the box."

**`--apply-patches` / `PATCHES:34`** (the legacy split-SSM source edit
to a pinned `conversion/qwen.py`): `apply_patch:143` is idempotent
(already-patched ⇒ no-op) and, since `f71eb042`, `compile()`-checks the
patched text before writing — a patch whose anchor context moved
previously produced an `IndentationError` *inside the converter*,
pointing at the wrong file; now it refuses here and advises
`--no-mtp` instead. `86dda9ec` had left the guard as known-debt
("it needs an ast.parse guard"); `f71eb042` closed it with `compile()`.
If the target file is missing entirely, `--apply-patches` now exits
loudly instead of silently doing nothing (`136f53af`).

**`verify_dump` being called at all** is its own history line:
`136f53af` — the verifier was "written, tested and never called; the
export wrote a manifest listing the checks and left them for a
reader." Now `main:174` dumps the just-converted f16 and refuses to
quantise a file whose layout is wrong. `_dump_command:46` locates
the dumper (`gguf-dump` console script first, legacy
`gguf-py/scripts/gguf_dump.py` second; `86dda9ec` — upstream removed
the script, and hardcoding it made verification fail on conversions
that had worked, "the worst kind of check"). `--dry-run` prints every
command and skips dump/verify/quantise side effects (still writes the
manifest).

**Residual inconsistency (verified in current code):** the manifest's
`verify` list still reads `"24 * 2 split ssm_beta/ssm_alpha tensors, no
fused ones"` (`main`, manifest construction), while `verify_dump`
accepts the fused layout. The manifest text describes the pre-`86dda9ec`
rule. Flagged, not fixed — this section is read-only research.

**UNVERIFIED:** no conversion was run for this review (no pinned
llama.cpp checkout exercised); all export claims rest on code +
`tests/test_export_gguf.py` fixtures + commit-message measurements.

---

### Appendix — fix commits cited

| hash | fix |
|---|---|
| `e038384e` | Train only turns that produced a gate-accepted part |
| `070c0469` | Tool definitions into rendered prompt; loss starts after role header |
| `30c8c849` | Wire-format tool args parsed for Qwen3.5 template; mask proven against it |
| `6aa7ab46` | Marker-route turn ends at next marker (not content start); text-only merge default, zero-change refusal |
| `ea822b21` | `rendered_turns` — mask stays in message indices when tool runs collapse |
| `355d479d` | One-pass token bounds via offset mapping (was quadratic re-encode) |
| `58751938` | Concurrent tokenisation (11 of 12 cores idle) |
| `1eb919d8` | Cast both operands in chunked matmul (bf16 rows vs fp32 head) |
| `3e033d8d` | Loss path fixed; `num_items_in_batch` normalisation (8× loss bug) |
| `4bb193f3` | Chunked loss crash on second loss-carrying chunk (shadowed counter) |
| `46688eb3` | Correction: loss bug does crash; CI never ran the loss tests |
| `810f93a3` | Backward bf16 `index_put` cast (invisible under fp32 CPU tests) |
| `b726249b` | Keep vocab head in bf16 (Tensor Cores; 2.54→1.27 GiB) |
| `39b3c3ba` | `group_by_length` sampling; DDP unused-parameter check left on |
| `41a2edbd` | `offload_activations` — saved tensors to host via hooks |
| `a999d93f` | `--offload-activations` flag (refused with `--stock-loss`) |
| `e90878e4` | `offload_checkpoints` rewires checkpoint fn; DDP unwrap for head/backbone |
| `9276afa2` | Refuse >10% silent row drops (`check_drops`) |
| `4e14d218` | `clean_corpus.py` — three lossless edits + byte-identity gate |
| `1c4d064f` | Kept pairs keep their thinking; corpus hash-pinned, out of git |
| `64e6e914` | Deterministic 15% keep-sample of aborted pairs (recovery behaviour) |
| `14e35738` | CPU merge; refuse partial merges by tensor count |
| `70a976c5` | `--merge-only` on one card after two-rank training |
| `86dda9ec` | Adapter device follows merge device; `gguf-dump` discovery; fused-SSM acceptance |
| `c0ab1e2b` | Per-rank `LOCAL_RANK` device placement |
| `dc053aa0` | Agent loop protocol: harness-held program, gate owns acceptance |
| `0c686e8f` | Scored agent conversation (`agent_arms.py`) |
| `0499f58f` | `--agent-loop` flag on `run_arm` |
| `80932577` | Agent arm scores fenced/passing program; `gate_from` from DfAM; prompt byte-identical to corpus |
| `b7ee0723` | Opt-in `stop_on_pass` for rollout collection |
| `cd802074` | `EndpointPool` dynamic dispatch (least-busy, per-case) |
| `8d9d7913` | `top_k`/`presence_penalty` flags for spec I5 |
| `5ef93d5c` | GGUF traps made mechanical (`verify_dump`/`verify_config`) |
| `136f53af` | Export actually calls `verify_dump`; `--mmproj` copies |
| `f71eb042` | Real dump format parsing; `--no-mtp` in invocation; compile-checked patches |

Hashes verified with `git log --oneline` / `git show` against the
files above. Measurement claims quoted from commit messages and
`docs/runbooks/train-on-rental.md` are **UNVERIFIED** by re-execution.
### 3. Major incidents and their fixes

1. **Mask span bug — 62 rows (2026-12-10).** A trained turn's span *ended* at
   the next turn's content start, putting `<|im_start|>user` inside the
   previous span's loss. Fix (`6aa7ab46`, "Stop two ways of training on
   something other than the answer"): ends now stop at the next marker's
   start. The commit/recorded count is **62 of 2,578 rows** render by marker
   and were affected (summarised in `docs/reviews/v2-record/01-code-and-training.md`
   "The marker-offset fixes"). A companion indexing bug the same day
   (`ea822b21`: template collapses a tool run into one rendered turn; 73 rows
   hit it — 69 `IndexError`, 4 silently trained on the neighbouring turn) was
   fixed with `rendered_turns()` mapping messages to rendered turns.
2. **`loss.py` counter shadowing (2026-12-10).** In `_ChunkedCrossEntropy`,
   `rows` began as a count, was reassigned to a `[n, hidden]` tensor, then
   accumulated into itself (`scored += rows`), raising on the second
   non-empty chunk. The accumulator was never read (backward scales by the
   caller's denominator), so the fix (`4bb193f3`) deletes it and renames the
   tensor `chunk_rows`. It survived because `tests/test_loss.py` skips
   without torch and CI never installed the `[train]` extra (`46688eb3`,
   `docs/reviews/v2-finetune-readiness.md` Correction 3). Two further dtype
   bugs in the same backward path (bf16→fp32 `index_put` refusal, mixed-dtype
   weight gradient), unreachable from CPU fp32 tests, were found on the box
   and fixed in `810f93a3`.
3. **DDP `.model` unwrap (2026-12-10).** `torchrun` wraps the model in
   `DistributedDataParallel`, which proxies `forward()` only, so the chunked
   loss could not find `.model`/`.lm_head` and every rank exited with a
   `TypeError` — on a code path that "had never been run" (`e90878e4`). Fix:
   unwrap one attribute level before reaching for the head, in its own
   torch-free-tested function. Same commit parks checkpointed layer inputs on
   the host (`partcraft/offload.py`), dropping forward peak 13.75 → 7.49 GiB
   and making 24,576 fit (see §4).
4. **peft CUDA merge OOM (2026-12-10 → 12-11).** Merging needs two bf16 copies
   of the base (≈16 GiB), which OOMs a 15 GiB card (`14e35738`: merge on CPU,
   `--merge-device cpu`, refuse partial merges by counting adapted modules).
   Worse, peft's adapter load ignored the CPU placement and inferred CUDA
   whenever a GPU was visible, so a mid-training epoch-1 merge died with a
   CUDA OOM while training ranks held both cards (`86dda9ec`); the runbook
   fix is `CUDA_VISIBLE_DEVICES=""` for the merge (`65f65211`, runbook §7:
   "load-bearing, not decoration").
5. **transformers 5.27 fla binding (found on box, 2026-12-10).** transformers
   5.x does not import fla; it decorates its own
   `torch_chunk_gated_delta_rule` with a hub-fallback wrapper picked at call
   time. `gdn_bindings()` excluded every `torch_`-prefixed name — i.e. the
   only binding there is — so both GDN parity checks reported "no binding to
   swap" (`box-pull/meta/preflight.json`, `preflight-parity.json`: "exposes
   no gated-delta-rule binding to swap"), and the check ran only *after*
   tokenizing all 2,578 rows. Fix (`810f93a3`): include `torch_` names, run
   the cheap check first. Residual: `fla op parity`/`fla grad parity` still
   read `unverified` (head_first deprecation / OOM during parity) in the
   later preflight JSONs — the fast path was instead evidenced by throughput
   (267.5 tok/s > 237 tok/s run-1 anchor, `e90878e4`).
6. **Export `--no-mtp` / `verify_dump` format (2026-12-11).** Without
   `--no-mtp` the converter adds an MTP head (block_count 33) and
   `verify_dump` refuses; and `tensor_names` anchored names to line-start,
   matching only the invented test fixture, so a healthy conversion read as
   zero tensors ("not a hybrid model") under the real dumper's
   `index | bytes | shape | dtype | name` format. The epoch-2 export
   therefore failed on the box and was done manually (`f71eb042` commit
   message; `box-pull/meta/provenance-epoch2.txt` GGUF section). Fix
   (`f71eb042`): parse the real dump format, pass `--no-mtp`, compile-check
   `--apply-patches` output before writing (it had corrupted `conversion/qwen.py`
   with an `IndentationError`; restored via `git checkout`, per provenance).
   `86dda9ec` had earlier fixed the missing `gguf-dump` dumper path and
   relaxed the fused-vs-split `ssm_beta_alpha` rule to match the llama.cpp
   revision in use.
7. **`pkill` self-matches (run 1, recorded 2026-12-06).**
   `pkill -f "vllm serve"` kills the ssh session that runs it because the
   pattern matches its own command line; documented remedy
   `pkill -f "vllm ser[v]e"` (`docs/research/finetune-run-1.md`,
   "Infrastructure facts"). The v2 box scripts use the same bracket trick,
   e.g. `pkill -f "[b]uild-cuda/bin/llama-server"`
   (`box-pull/meta/scripts/stage2_chain.sh`, `eval_v3_box.sh`).
8. **Rollout prompt-ordering bug + sample-major fix (2026-12-12).**
   `collect_rft_rollouts.py` originally submitted prompt-major (all k samples
   of one prompt adjacent), so a 16-worker sweep covered ~4 prompts at a
   time — the commit cites "119 records over 33 distinct prompts" — and
   `select_prompts` concatenated casual-then-dimensioned, so a truncated run
   would be one style only. Fix (`6cfd0ae2`): sample-major `ordered_tasks`
   (one pass over every prompt, then the next sample) plus style interleaving
   shuffle, so any prefix is representative; companion fix `533d3d33` freezes
   the prompt list to `data/rft/prompts.jsonl` and extends by appending only,
   so widening the sweep never disturbs completed rollouts.
9. **Missing `prusa-slicer` → `print_ready=None` period (through
   2026-12-12).** The box had no slicer installed, so `print_ready` recorded
   `None` (`docs/runbooks/stage2-rft-and-eval.md` Step 0, 2026-12-12), with
   the knock-on that `scripts/rejudge_prints.py` skips attempts whose
   recorded `print_verdict` is `None` (ibid.). The runbook prescribes
   installing `prusa-slicer` before rollouts/eval; whether and when it was
   installed on this box is **UNVERIFIED** from the pulled logs (the collector
   records a print verdict "when prusa-slicer is present", `95c1b40c`).
10. **Teacher read-timeouts + top-up (2026-12-12, still open).** The one
    curation-recorded transport timeout is `heldout3-0036`:
    `TeacherTransportError: … The read operation timed out`
    (2026-12-12T15:30:09Z, per `docs/reviews/v2-record/02-evals-and-results.md`
    teacher-arm section). The teacher arm is an in-progress top-up snapshot:
    96/150 cases attempted at compile recount 2026-12-12 16:39:00 UTC, 1 degraded, 53 empty dirs (this supersedes the 83/66 snapshot in the incident text below) whose cause —
    "not yet run (top-up pending)" vs "timed out before any record was
    flushed" — is **UNVERIFIED** from the records (ibid.). Distinct timeouts
    not to conflate: `heldout3-0072` is `timeout@execute` (generated program
    exceeded the 60 s execution wall), and base-q8's 15 no-attempt cases are
    HTTP 500 tool-call JSON parse failures, not read timeouts (ibid.).

> **Conflict note (export manifest text):** the GGUF export manifests still list the verify rule as "48 split ssm_beta/ssm_alpha tensors, no fused ones" (`box-pull/meta/export.manifest.json`, `stage2-export.manifest.json`), while `verify_dump` accepts the fused layout and the epoch-2 provenance records the real export as "fused ssm_beta_alpha x24, split 0 … CLEAN" on llama.cpp `9a0a0c97`. Prefer `verify_dump` + provenance (§4.4/§8); the manifest string is stale pre-`86dda9ec` text (also flagged in source 01 §5).
## 5. Stage 2 RFT — rollouts, dataset, and training

Stage 2 was **on-policy rejection-sampled fine-tuning (RFT)**: sample the epoch-2 model on its own, collect only traces that already pass, and train a short second LoRA stage on those winners plus crisp anchors re-cut from the stage-1 corpus. It was chosen over DPO/GRPO because v1 DPO is single-turn/non-thinking (a custom chunked-loss trainer at double sequence VRAM would be needed) and GRPO cannot finish 12k–24k rollouts + backward in budget (`docs/runbooks/stage2-rft-and-eval.md` "Why Stage 2B"; decision table §2.3, implemented `95c1b40c` + `681fb35b`). Epoch 3 (a third pass over the off-policy corpus) was deferred: loss was already flat from epoch 1.23→1.96 with cosine LR at 0.

### 5.1 Frozen rollout prompts

`box-pull/stage2/prompts.jsonl`: **264 rows** (`case_id` + `prompt` only), 44,031 bytes, SHA-256 `d351fd7836ddd3d1a0ca895a14c220bb8c108f6be5a3cbadfa57c017de9cade9` (recomputed; no manifest records it). Written by `collect_rft_rollouts.py:resolve_prompts` ("froze 264 prompts -> data/rft/prompts.jsonl", `box-pull/logs/rollouts.log:1-2`): `select_prompts` takes a style-stratified (heuristic: `dimensioned` iff a `\d+mm` dimension is present) largest-remainder sample from `corpus-v2-clean.jsonl`, excluding any prompt whose normalized text is in eval-v3/eval-v2. Re-running `select_prompts(count=264, seed=20261212)` reproduces the frozen ids **in order, exactly** — the script default count is 200, overridden to 264 on the box (the box command line itself is **UNVERIFIED**). Frozen-prompt styles by the same heuristic: casual 136, dimensioned 128. Recomputed: 0 normalized-text overlaps with `eval-v3/prompts{,-150}.jsonl` or `eval-v2/prompts.jsonl`.

Rollout ordering fix (incident §4.5.8): the collector originally submitted prompt-major (all k samples of one prompt adjacent), so a 16-worker sweep covered ~4 prompts at a time ("119 records over 33 distinct prompts" per `6cfd0ae2`), and `select_prompts` concatenated casual-then-dimensioned, so a truncated run would be one style only. Fix: sample-major `ordered_tasks` (one pass over every prompt, then the next sample) plus style interleaving (`6cfd0ae2`); companion fix `533d3d33` freezes the prompt list to `data/rft/prompts.jsonl` and extends by appending only.

### 5.2 Rollouts — 1,056 records, 290 raw passes, 155 winners

`box-pull/stage2/epoch2-rollouts.jsonl`: **1,056 records = 264 prompts × samples 0–3** (each `(source_case_id, sample)` exactly once, recomputed), 21,123,103 bytes, SHA-256 `285dd26275189c38c532e27647249c26515b9a0c6a30b46cca9fc85ed144f77a` (recomputed; no manifest hash recorded). Prompt texts/ids match `prompts.jsonl` exactly. `passed` is the collector's stop-on-first-pass flag (`execution + DfAM` at collection, `collect_one` in `scripts/collect_rft_rollouts.py`); collection used the agent loop with opt-in `stop_on_pass` (§4.2, `b7ee0723`) so a trace cannot contain a post-PASS rebuild.

| Slice | Records | Passed | Pass rate |
|---|---:|---:|---:|
| Overall | 1,056 | 290 | 27.46% |
| casual (heuristic: no `\d+mm`) | 544 | 147 | 27.02% |
| dimensioned (heuristic: has `\d+mm`) | 512 | 143 | 27.93% |
| sample 0 / 1 / 2 / 3 | 264 each | 73 / 70 / 77 / 70 | 27.65% / 26.52% / 29.17% / 26.52% |

Calls among passed: 1 call 163, 2 calls 71, 3 calls 56. Per-prompt pass concentration (0–4 passes per prompt): 0→84 prompts, 1→99, 2→53, 3→27, 4→1; i.e. 180/264 prompts (68.2%) produced at least one raw pass.

> **Conflict note (rollout tally):** `box-pull/logs/rollouts.log` ends with a running tally `passed 249 / skipped 148` (and source 04 §2 quotes 249 passed / 659 failed / 148 skipped of 1,056). That is the sweep's resume-skipping counter, not the final file. Prefer the recomputed file counts above: **290 passed**.

Winner selection (`winner_rejection`/`select_winners`, `scripts/build_stage2_rft.py`, recomputed exactly): 230 eligible rollouts (distinct prompts 155; eligible-per-prompt 1→95 prompts, 2→45, 3→15, 4→0), then at most one winner per prompt (ranked: 1–2 calls first, then shortest reasoning, then lowest sample) → **155 winners** (winner sample indices 0:51, 1:38, 2:37, 3:29; styles by heuristic: casual 83, dimensioned 72). So 155/264 prompts (58.7%) yielded a winner; the 1-per-prompt cap bounds concentration — no prompt contributes >1 SFT row despite 230 eligible rollouts.

### 5.3 Dataset — 430 rows (155 winners + 275 anchors)

Built by `scripts/build_stage2_rft.py` (`box-pull/meta/scripts/stage2_chain.sh` runs it with defaults: corpus `corpus-v2-clean.jsonl`, anchors 275, seed 20261212). File `box-pull/stage2/stage2-rft.jsonl`: **430 rows**, 5,114,082 bytes, SHA-256 `71957b37606b69449b336303fb0002233269d7fcce2bea695dbc9632287f7456` — recomputed file hash equals the manifest `sha256`.

| Component | Rows | Train targets | Notes |
|---|---:|---:|---|
| Winners (`{source}-rft{sample}` ids) | 155 | 310 | on-policy epoch-2 rollouts, §5.2 |
| Anchors (clean-corpus ids) | 275 | 537 | re-cut at first `PASS:`, below |
| **Total** | **430** | **847** | manifest `total_rows` 430 |

Winner rejections (manifest = recomputed, total 826; 826 + 230 eligible = 1,056): `did not pass at collection` 766, `container prompt built as a solid brick` 25 (fill > 0.88 on a container-word prompt), `program under 15 code lines` 24, `debug probe in program` 11. No other rejection reasons fired: the solid-count/valid/watertight/DfAM/print-ready/reasoning-cap checks in `winner_rejection` contributed 0 additional rejections beyond these (recomputed Counter has exactly these four keys plus the 230 eligible).

Anchor filter (recomputed over all 2,578 clean rows): 572 rows survive `crisp_anchor` (truncate after first `PASS:` tool verdict + closing summary as only targets; reject output-space artifacts anywhere, continuation openers, passing program < 25 lines, reasoning-to-pass > 10,000 chars). Rejections: `reasoning over 10k chars to first pass` 1,118, `output-space recovery artifact` 793, `passing program under 25 lines` 58, `no PASS verdict` 37 (sum 2,006; 2,578 − 2,006 = 572). Removing the 31 anchors whose prompt duplicates a winner prompt leaves the manifest's `anchors_available` 541; **275** are then drawn style-stratified (largest-remainder, per-style seeds from seed 20261212, styles by the `\d+mm` heuristic: anchors casual 140, dimensioned 135). Recomputed eval leakage: 0 stage-2 prompts normalize-match any eval-v2/v3 prompt text.

### 5.4 Training and chain timing

- Rollout collection: last `CHAIN-START` 2026-12-12T06:27:06Z → `ROLLOUTS-DONE … records=1056` 12:34:10Z = **6.12 h** (**$5.77** @ $0.942/h); first start 05:47:18Z → 6.78 h (six restarts; causes UNVERIFIED from `chain-status.txt` alone).
- Dataset build + dry-run gate: seconds (`DATASET-BUILT rc=0 2026-12-12T12:34:12Z`, `DRYRUN rc=0 12:34:27Z`).
- Stage-2 LoRA train: `train_runtime` **5,498 s = 1.53 h**, train_loss 0.3682, 52/52 steps, 2 epochs (`box-pull/stage2/stage2-train.log`); `TRAIN-DONE rc=0 2026-12-12T14:06:39Z` (**$1.44**).
- Merge + export: `MERGE rc=0 14:07:06Z`, `EXPORT rc=0 14:08:30Z`, `CHAIN-DONE 14:08:30Z` (≈$0.03). GGUFs: `box-pull/stage2/model-q8_0.gguf` (4.2G) + `model-q4_k_m.gguf` (2.6G); adapter `box-pull/stage2/adapter_model.safetensors`.
- Eval: `stage2-q8` arm 14:08:47Z → 16:10:52Z = 2.03 h ($1.92), 66 success / 84 failed (§6).

Training path details (chunked loss, mask, offload, merge guards) are identical to stage 1 and documented in §4; the stage-2 delta is the data above, not a new trainer. The stage-1 epoch-2 run for reference: 101,800 s (28.28 h, $26.64), 276/276 steps, train_loss 0.48, at 24,576 context with checkpoint parking (11.21 GiB peak; 374/2,578 rows dropped whole).
## 6. Evals and results

> From source 02 (recomputed there from raw records; definitions replicate `partcraft/compare.py` / `partcraft/evaluation.py`), cross-checked against `box-pull/eval-v3/compare.txt`. **Teacher-arm numbers in this section are the fresh recount at 2026-12-12 16:39:00 UTC (§6.6), not source 02's earlier 83-case snapshot** — every teacher figure below has been replaced accordingly and labelled. All other arms are finished 150-case arms and are preserved exactly as in source 02.

> **Teacher rows updated to fresh recount:** source 02's teacher rows were computed at 83 attempted cases; the arm kept running. In this compiled §6 every teacher figure has been **replaced with the fresh recount at 2026-12-12 16:39:00 UTC** (96 attempted, 82 exec-ok = 85.4%) and labelled FRESH where it appears. Source 02's 83-case snapshot is preserved only in the provenance note in §6.6. Non-teacher rows are unchanged and authoritative.

### Definitions and denominator caveats (read before the tables)

- **Exec**: `execution.ok is True` on the (only) attempt. A case with `curation.json`
  but no `attempts.jsonl` is a *degraded* record (`exec=None` in
  `load_pilot_records`), which `verdicts_for` counts as `exec_ok=False`. This affects
  base-q8 (15 cases) and teacher-deepseek (1 case).
- **Geometry**: since `spec=null` for all 150 cases, `spec_pass` is always `None` and
  geometry = `checks_pass` = "all `prompt_checks` on the attempt have status `pass`".
  `prompt_checks` exist for only a subset of dimensioned exec-ok cases
  (tuned 19, stage2 17, teacher 17, base 0, pilot 0). Why those cases were checked is
  **UNVERIFIED** — neither `cases-150.jsonl` nor `prompts-150.jsonl` carries a checks
  field. Conditional geometry rates therefore rest on 17–19 selected cases, not 150.
  Base has no checks at all because its 4 exec-ok cases are all casual.
- **Print-ready**: `print_verdict.print_ready` when present. Exec-ok cases with no
  `print_verdict` (attempt top-level `error` instead) are print-unscored:
  tuned `heldout3-0047` (`exceeds_bed`: 264.0 mm part vs 250×210×210 bed),
  teacher `heldout3-0048` (`slice_error`: slicer produced no G-code).
- **End-to-end (e2e)**: scored value if present; else `None` (unscored) if exec-ok,
  else `False`. Hence e2e denominators exclude exec-ok-but-unscored cases and differ
  per arm/metric. The `unscored` column in `compare.txt`'s ladder is the *print-ready*
  unscored count only — geometry-unscored counts (base 4, stage2 49, tuned 61) are
  not shown there.

### Headline tallies per arm

| arm | attempted /150 | exec_ok (of attempted) | exec_ok (bank, degraded=fail) | geometry conditional (prompt-checked) | geometry e2e | print-ready conditional | print-ready e2e |
| --- | --- | --- | --- | --- | --- | --- | --- |
| tuned-q8 (epoch2, local) | 150 | 80/150 = 53.3% | 80/150 = 53.3% | 9/19 = 47.4% | 9/89 = 10.1% | 72/79 = 91.1% | 72/149 = 48.3% |
| stage2-q8 (box) | 150 | 66/150 = 44.0% | 66/150 = 44.0% | 11/17 = 64.7% | 11/101 = 10.9% | 65/66 = 98.5% | 65/150 = 43.3% |
| base-q8 (local) | 135 (+15 degraded) | 4/135 = 3.0% | 4/150 = 2.7% | 0/0 — no checks | 0/146 = 0.0% | 4/4 = 100% | 4/150 = 2.7% |
| teacher-deepseek (partial, FRESH 2026-12-12 16:39:00 UTC) | 96 (+1 degraded, 53 empty) | 82/96 = 85.4% | not defined (35.3% of bank missing) | 13/17 = 76.5% | 13/31 = 41.9% of attempted | 78/81 = 96.3% | 78/95 = 82.1% of attempted |
| pilot-tuned-q8 | 4 of 4 present | 3/4 = 75.0% | n/a (4-case pilot) | 0/0 — no checks | 0/1 scored (3 unscored) | 3/3 = 100% | 3/4 = 75.0% |

Print-unscored exec-ok cases: tuned 1 (`heldout3-0047`), teacher 1
(`heldout3-0048`), stage2 0, base 0, pilot 0. Exec-ok-but-print-false: tuned 7
(0049, 0063, 0071, 0083, 0200, 0205, 0218), stage2 1 (0103), teacher 3 (0066, 0069, 0120).

### Failure-code taxonomy (`execution.error.code@stage`, last attempt)

| failure (code@stage) | tuned-q8 | base-q8 | stage2-q8 | teacher-deepseek | pilot-tuned-q8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| api_hallucination@execute | 5 | 85 | 10 | 3 | 0 |
| invalid_solid@measure | 32 | 5 | 35 | 1 | 0 |
| contract_violation@execute | 11 | 36 | 20 | 0 | 0 |
| kernel_exception@execute | 20 | 4 | 17 | 1 | 1 |
| timeout@execute | 0 | 0 | 0 | 2 | 0 |
| contract_violation@contract | 1 | 1 | 1 | 7 | 0 |
| syntax_error@compile | 1 | 0 | 1 | 0 | 0 |
| **sum of attempt errors** | **70** | **131** | **84** | **14** | **1** |
| exec-fail with no attempt (transport, curation only) | 0 | 15 | 0 | 1 | 0 |
| exec-ok, no error | 80 | 4 | 66 | 77 | 3 |

Every attempted exec-failure has an `execution.error`; there are no error-but-exec-ok
attempts. Base's failure table sums to 131, not 146 exec-failures, because its 15
transport-error cases never produced an attempt (see teacher/base notes below).
The dominant tuned/stage2 failure is now `invalid_solid@measure` (32/35) — programs
that ran but produced zero or ≥2 solids / non-watertight results — whereas base is
dominated by `api_hallucination@execute` (85).

### Per-style rates (join to `cases-150.jsonl`: 79 casual / 71 dimensioned)

| arm | exec casual | exec dimensioned | print e2e casual | print e2e dimensioned | geometry e2e casual | geometry e2e dimensioned |
| --- | --- | --- | --- | --- | --- | --- |
| tuned-q8 | 42/79 = 53.2% | 38/71 = 53.5% | 38/78 = 48.7% | 34/71 = 47.9% | 0/37 | 9/52 = 17.3% |
| stage2-q8 | 34/79 = 43.0% | 32/71 = 45.1% | 33/79 = 41.8% | 32/71 = 45.1% | 0/45 | 11/56 = 19.6% |
| base-q8 | 4/79 bank = 5.1% (4/72 attempted) | 0/71 bank = 0% (0/63 attempted) | 4/79 = 5.1% | 0/71 | 0/75 | 0/71 |
| teacher-deepseek (attempted only, FRESH) | 44/53 = 83.0% | 38/43 = 88.4% | 41/52 scored | 37/43 scored | 0/9 scored (44 unscored) | 13/22 scored |
| pilot-tuned-q8 | 3/4 casual only | — (no dimensioned cases) | 3/4 | — | 0/1 scored (3 unscored) | — |

Geometry-by-style is degenerate for casual prompts: no casual case in any arm has
prompt checks, so casual geometry e2e is 0/(exec-failures) with every exec-ok casual
case unscored. All checked geometry is in the dimensioned subset (19 tuned / 17 stage2 /
17 teacher of 71 dimensioned cases). Exec rates are near-identical across styles for
tuned (53.2 vs 53.5%) and stage2 (43.0 vs 45.1%); base's 4 successes are all casual.

### Token usage per case

`usage` contains only `total_tokens` in every attempt of every arm (535 attempts checked at fresh recount: 150+135+150+96+4) — there is no prompt/completion split in the records, so any
prompt-vs-completion breakdown is **UNVERIFIED**. `total_tokens` is per attempt
(= per case here, one attempt each) and, under `agent_loop`/`max_calls: 4`, aggregates
the case's calls as recorded by the harness. Distributions over attempted cases:

| arm | n | sum | mean | median | p25 | p75 | p90 | max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| tuned-q8 | 150 | 2,625,373 | 17,502 | 17,931 | 12,578 | 21,812 | 25,952 | 33,725 |
| stage2-q8 | 150 | 2,155,956 | 14,373 | 14,124 | 10,189 | 18,098 | 22,628 | 30,709 |
| base-q8 | 135 | 1,386,762 | 10,272 | 9,587 | 8,054 | 11,331 | 15,048 | 27,458 |
| teacher-deepseek | 96 | 2,824,094 | 29,418 | 25,405 | 14,509 | 36,776 | 59,708 | 124,642 |
| pilot-tuned-q8 | 4 | 76,240 | 19,060 | 18,684 | 14,470 | 23,274 | 25,164 | 26,425 |

By outcome (mean/median tokens): tuned pass 16,669/16,499 (n=80) vs fail
18,455/18,345 (n=70); stage2 pass 12,338/10,611 (n=66) vs fail 15,972/15,652 (n=84);
base pass 7,568/7,556 (n=4) vs fail 10,355/9,765 (n=131). Failing cases cost more
tokens than passing ones in all three 150-case arms; stage2 is cheaper than tuned
overall (mean 14,373 vs 17,502) — but see the harness confound: server-side reasoning
caps differ and are not recorded locally, so token gaps cannot be attributed to the
model alone. **UNVERIFIED** as a model effect.

### Paired comparisons

#### Versus base-q8 (cross-check against `box-pull/eval-v3/compare.txt`)

Recomputed values match `compare.txt` exactly (rates, denominators, wins/losses, n):

| comparison | metric | delta | wins | losses | McNemar p (recomputed) | n |
| --- | --- | --- | --- | --- | --- | --- |
| stage2 vs base | exec_ok | +41.3 pts | 65 | 3 | 3.6e-16 (file: 0.0000) | 150 |
| stage2 vs base | e2e print-ready | +40.7 pts | 64 | 3 | 6.8e-16 (file: 0.0000) | 150 |
| stage2 vs base | e2e geometry | +11.2 pts | 11 | 0 | 0.0010 | 98 |
| tuned vs base | exec_ok | +50.7 pts | 79 | 3 | 3.8e-20 (file: 0.0000) | 150 |
| tuned vs base | e2e print-ready | +45.6 pts | 71 | 3 | 7.2e-18 (file: 0.0000) | 149 |
| tuned vs base | e2e geometry | +10.5 pts | 9 | 0 | 0.0039 | 86 |

#### Stage2 vs epoch-2 (tuned-q8) — discordant pairs

This comparison is **not in `box-pull/eval-v3/compare.txt`** (the file contains only
the two vs-base comparisons above; searched — no "stage2 vs tuned" section). The
often-quoted row (exec delta −9.3 pts, CI [−20, +1.3], p=0.1196) is verified here by
direct computation, not by that file:

| metric | tuned (baseline) | stage2 (candidate) | delta | wins (stage2 only) | losses (tuned only) | ties | McNemar exact p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | 53.3% (80/150) | 44.0% (66/150) | −9.3 pts | 28 | 42 | 80 (38 both-pass, 42 both-fail) | **0.1196** | 150 |
| e2e print-ready | 48.3% (72/149) | 43.6% (65/149*) | −4.7 pts | 31 | 38 | 80 | 0.4704 | 149 |
| e2e geometry | 13.4% (9/67*) | 16.4% (11/67*) | +3.0 pts | 8 | 6 | 53 | 0.7905 | 67 |

\* shared-case denominators for the paired rows differ from the single-arm e2e
denominators (tuned print 149 due to `heldout3-0047`; geometry shared-scored 67).

Exec 95% CI recomputed by replicating `compare.py:bootstrap_delta` (10,000 paired
resamples of the 150 cases, seed 20261206): **[−20.0, +1.3] pts** — matches the quoted
[−20, +1.3]. McNemar exact two-sided p on 28-vs-42 discordant pairs = 0.119609… → 0.1196.
Interpretation: stage2 is nominally 9.3 pts below epoch-2 on exec, but the interval
includes small positive values and p≈0.12 — the 150-case bank cannot separate them.
This is before the harness confound (§ below), which further weakens attribution.

### Regression examples: tuned exec-ok, stage2 exec-fail (42 cases)

All 42: 0004, 0006, 0007, 0008, 0009, 0012, 0021, 0026, 0037, 0042, 0044, 0047, 0059,
0066, 0070, 0071, 0072, 0083, 0093, 0096, 0101, 0102, 0112, 0127, 0128, 0139, 0142,
0144, 0145, 0149, 0168, 0170, 0179, 0182, 0187, 0195, 0200, 0206, 0212, 0216, 0217,
0218. (Stage2-only gains, for symmetry: 28 cases.) Examples spanning the failure codes:

| case | style | prompt | stage2 failure (code@stage: message) |
| --- | --- | --- | --- |
| heldout3-0004 | casual | Need a coaster that actually catches the condensation instead of letting it run onto the table. | `contract_violation@execute`: ValueError: Provided value \<Workplane object\> is not a valid work plane |
| heldout3-0006 | casual | I keep losing my keys, want a little hook I can stick up by the front door. | `kernel_exception@execute`: Standard_Failure: There are no suitable edges for chamfer or fillet |
| heldout3-0007 | dimensioned | Wall-mounted coat peg: 60 mm diameter back plate, 6 mm thick, with two 4.5 mm countersunk screw holes 32 mm apart vertically, and a 70 mm long peg tapering from 18 mm to 12 mm diameter with a 22 mm ball end, printed flat with no supports. | `invalid_solid@measure`: ValueError: expected exactly one solid, found 2 |
| heldout3-0008 | dimensioned | Sink sponge caddy that hooks over a 20 mm thick divider: 120 mm long tray, 70 mm wide, 12 mm deep basket with 4 mm drainage slots on 10 mm centres, 3 mm walls, and a 25 mm tall hook arm at the back with a 22 mm gap. | `invalid_solid@measure`: ValueError: result is not a valid watertight solid (valid=False, watertight=False) |
| heldout3-0012 | casual | My desk is drowning in pens and pencils, I want a cup to stand them up in. | `kernel_exception@execute`: StdFail_NotDone: BRep_API: command not done |
| heldout3-0021 | dimensioned | Pen cup 70 mm diameter and 100 mm tall, 3 mm walls, closed bottom, with a 15 mm tall, 12 mm wide slot cut down from the rim on one side so a ruler can lean in it. | `contract_violation@execute`: ValueError: Cannot find a solid on the stack or in the parent chain |
| heldout3-0026 | dimensioned | A tapered round planter for a small succulent: 95 mm outside diameter at the rim, 70 mm at the base, 105 mm tall, 3 mm walls and a 5 mm thick base. Include three 6 mm drainage holes in the bottom and a 10 mm wide rim lip. No saucer, print upright. | `contract_violation@execute`: ValueError: Cannot build face(s): wires not planar |
| heldout3-0066 | casual | Lost the wing nut off my camera rig, need one to replace it that threads onto the bolt. | `api_hallucination@execute`: AttributeError: module 'cadquery.selectors' has no attribute 'LengthSelector' |

Note `heldout3-0047` is in this list for exec (tuned exec-ok) even though tuned's
print-ready is unscored there (`exceeds_bed`). No regression case failed in stage2
with `contract_violation@contract` or `syntax_error@compile` in these examples;
across all 42 the stage2 codes are: invalid_solid@measure ×20,
contract_violation@execute ×11, kernel_exception@execute ×9,
api_hallucination@execute ×2.

### Box-vs-local harness confound

What `arm.json` actually records (identical unless noted): `agent_loop=true`,
`enable_thinking=true`, `max_attempts=1`, `max_calls=4`, `max_tokens=65536`.

| arm | model | endpoint(s) in arm.json | dispatch | temperature / top_p / extra_body |
| --- | --- | --- | --- | --- |
| tuned-q8 | `partcraft` | `http://127.0.0.1:8080/v1` (single) | — (no endpoints/dispatch keys) | 0.6 / 0.95 / top_k=20, presence_penalty=0.0 |
| base-q8 | `base` | `http://127.0.0.1:8080/v1` (single) | — | 0.6 / 0.95 / top_k=20, presence_penalty=0.0 |
| pilot-tuned-q8 | `partcraft` | `http://127.0.0.1:8080/v1` (single) | — | 0.6 / 0.95 / top_k=20, presence_penalty=0.0 |
| stage2-q8 | `partcraft-stage2` | `127.0.0.1:8080/v1`, `127.0.0.1:8081/v1` | "least-busy endpoint per case (next free server takes next case)" | 0.6 / 0.95 / top_k=20, presence_penalty=0.0 |
| teacher-deepseek | `deepseek-v4.1-flash-1017:free` | `https://api.vultrinference.com/v1` | — | 0.0 / 1.0 / top_p=1.0 only |

Server-side flags are **not in any arm.json** and not in attempt metadata (metadata
mirrors arm.json fields only):

- **Stage2 (box), verified** from the pulled launch script
  `box-pull/meta/scripts/eval_v3_box.sh` (`serve()`): two `llama-server` instances
  (GPU0 :8080, GPU1 :8081), `-m out-stage2/model-q8_0.gguf -c 147456 -ngl 99 --jinja
  --parallel 6 -fa on -ctk q8_0 -ctv q8_0 --reasoning-budget 6144
  --reasoning-budget-message '\nEnough planning — call build() or edit() now.\n'`;
  `run_arm.py --workers 12` with both endpoints. That is 6 slots/server × 2 servers
  (24,576 tokens/slot), **q8_0 KV cache**, reasoning budget 6144.
  `box-pull/logs/eval-v3.log` confirms the run: `stage2-q8: 150 cases … tallies:
  {'failed': 84, 'success': 66}`.
- **Local tuned/base/pilot: parallel slots, KV type, reasoning budget, context size
  and worker count are UNVERIFIED.** `arm.json` records a single endpoint and nothing
  else about the server; no local launch script/log is among the sources. In
  particular, local KV=f16 must **not** be asserted from these records (llama.cpp's
  default when `-ctk/-ctv` are absent is not evidence they were absent). Two
  conflicting secondary sources exist and neither is evidence of the local q8 runs:
  `docs/runbooks/stage2-rft-and-eval.md` *planned* box flags (`-c 49152 --parallel 2
  --reasoning-budget 6144`, no `-ctk/-ctv`) for a 50-case baseline, and
  `box-pull/meta/provenance-epoch2.txt` describes f16 serving (`-c 49152 --parallel 2`,
  ports 8080/8081) that contradicts the local single-endpoint q8 `arm.json`.
- **Stage2 routing anomaly**: despite the least-busy dispatch claim, every one of the
  150 stage2 attempts records `metadata.endpoint = http://127.0.0.1:8080/v1` (the
  primary endpoint). The per-case routed server is therefore **UNVERIFIED** from the
  records; either metadata stores the configured primary rather than the routed
  endpoint, or dispatch behaved differently than recorded. The pulled
  `box-pull/logs/server0.log`/`server1.log` are for `out/model-f16.gguf` (epoch-2 f16
  serving, `n_slots=2`), not the stage2 eval servers (`eval-server*.log` not pulled).

Consequence: `compare.txt`'s header claim "same decoding settings; only the model
differs" holds for sampling parameters but **not** for the serving harness in the
stage2-vs-local comparison (2 servers/12 workers/q8-KV/6144 reasoning budget on the
box vs an unrecorded local configuration behind one recorded endpoint). The −9.3-pt
exec delta (p=0.12) confounds model and harness; no part of it can be attributed to
either from these records alone. **UNVERIFIED** which local flags would be needed to
deconfound (re-running one arm under the other's harness).

### Teacher arm state (in-progress top-up — FRESH recount 2026-12-12 16:39:00 UTC, full detail in §6.6)

At the fresh recount (2026-12-12 16:39:00 UTC): **96 of 150** run dirs have `attempts.jsonl`, **1** (`heldout3-0036`) has `curation.json` only (transport read-timeout), **53 are empty** (heldout3-0103, heldout3-0126, heldout3-0129, heldout3-0133, heldout3-0137, heldout3-0144, heldout3-0145, heldout3-0149, heldout3-0152, heldout3-0155, heldout3-0156, heldout3-0161, heldout3-0162, heldout3-0164, heldout3-0166, heldout3-0167, heldout3-0168, heldout3-0170, heldout3-0172, heldout3-0173, heldout3-0175, heldout3-0176, heldout3-0177, heldout3-0178, heldout3-0179, heldout3-0180, heldout3-0181, heldout3-0182, heldout3-0183, heldout3-0185, heldout3-0186, heldout3-0187, heldout3-0189, heldout3-0192, heldout3-0195, heldout3-0196, heldout3-0197, heldout3-0198, heldout3-0200, heldout3-0201, heldout3-0202, heldout3-0204, heldout3-0205, heldout3-0206, heldout3-0207, heldout3-0211, heldout3-0212, heldout3-0213, heldout3-0214, heldout3-0215, heldout3-0216, heldout3-0217, heldout3-0218). Exec on attempted: 82/96 = 85.4%; failures: `api_hallucination@execute` x3, `contract_violation@contract` x7, `invalid_solid@measure` x1, `kernel_exception@execute` x1, `timeout@execute` x2. `compare_arms` still cannot score this arm (`covers_whole_bank` requires `curation.json` for every case). Full fresh tables (geometry/print/tokens/by-style) are in §6.6–§6.7; source 02's earlier 83/66 snapshot is preserved there as a superseded provenance note only. Empty-dir cause (pending top-up vs unrecorded timeout) remains **UNVERIFIED**.

### Cross-check summary vs `box-pull/eval-v3/compare.txt`

Matches (exactly): ladder exec/geometry-e2e/print-e2e counts and denominators for
base/stage2/tuned; failure-shape table (all six code@stage rows); both vs-base paired
tables (deltas, CIs as printed, wins/losses, n; p=0.0000 entries are rounded —
exact recomputed p≤3.8e-16 for exec rows).

Discrepancies / flags:

1. **No stage2-vs-tuned row exists in compare.txt.** The quoted −9.3 pts / [−20, +1.3]
   / p=0.1196 is correct (verified by recomputation above) but cannot be cited to
   that file; it must come from a separate compare run that was not pulled.
2. Ladder "unscored" = print-ready unscored only (tuned 1; base/stage2 0). Geometry
   unscored (tuned 61, stage2 49, base 4) is invisible in that column.
3. Base denominators include its 15 degraded transport-error cases as exec failures
   (exec 4/150, geometry e2e 0/146), while its failure table sums to 131 attempts —
   the 15 appear in neither the failure rows nor as successes.
4. "Same decoding settings; only the model differs" (file header) is inaccurate for
   stage2-vs-local arms w.r.t. endpoints/dispatch and (unrecorded) server flags.
5. Conditional print-ready rows in compare.txt (100% vs 100%, n=1) rest on the single
   shared case where both arms have a print verdict — not a meaningful comparison;
   the e2e rows are the usable ones.

### UNVERIFIED items

- Local (tuned/base/pilot) server flags: parallel slots, KV cache type (q8 vs f16),
  reasoning budget, context size, worker count. Not in `arm.json` or metadata.
- Per-case routed endpoint for stage2 (all attempts record :8080).
- Prompt/completion token split (only `total_tokens` recorded, all arms).
- Why only 17–19 of the dimensioned exec-ok cases carry `prompt_checks`, and why
  base's 4 exec-ok cases carry none (consistent with "checks only on some
  dimensioned cases", selection rule not in any source file).
- Cause of teacher's 53 empty dirs at fresh recount (pending top-up vs unrecorded timeouts), and any
  changes after this snapshot.
- Any harness-vs-model attribution of the stage2-vs-epoch2 delta, and of token-use
  differences, pending a same-harness re-run.

### Source index

- Attempts/curation/arm settings: `results/arms/{tuned-q8,base-q8,stage2-q8,teacher-deepseek,pilot-tuned-q8}/arm.json` and `…/runs/<case_id>/{attempts.jsonl,curation.json}`.
- Bank + styles: `data/cases/eval-v3/cases-150.jsonl` (79 casual / 71 dimensioned); `data/cases/eval-v3/prompts-150.jsonl` (same styles, no checks field).
- Official compare output: `box-pull/eval-v3/compare.txt`; definitions in `partcraft/compare.py`, `partcraft/evaluation.py`, `scripts/compare_arms.py`.
- Box launch + run log: `box-pull/meta/scripts/eval_v3_box.sh`, `box-pull/logs/eval-v3.log`, `box-pull/logs/eval-status.txt`; conflicting secondary descriptions in `docs/runbooks/stage2-rft-and-eval.md` and `box-pull/meta/provenance-epoch2.txt`.

### 6.6 Teacher arm — FRESH RECOUNT at compile time (supersedes source 02 snapshot)

> **Recount time: 2026-12-12 16:39:00 UTC** (UTC), counted directly from `results/arms/teacher-deepseek/runs/*/{curation.json,attempts.jsonl}` by the compiler, because the arm was still running its top-up. **This is the teacher-arm number set to cite from this compiled record.** Source 02's snapshot (83 attempted / 66 empty, computed earlier on 2026-12-12) is preserved in the note at the end of this subsection for provenance only and must not be quoted as current state. Counts will drift upward while the top-up continues.

Fresh recount (150 run dirs):

- **96 dirs with `attempts.jsonl`** (one attempt line each; last-line = only-line semantics as in §6 preamble), **1 with `curation.json` only** (`heldout3-0036`), **53 empty dirs** (neither file): heldout3-0103, heldout3-0126, heldout3-0129, heldout3-0133, heldout3-0137, heldout3-0144, heldout3-0145, heldout3-0149, heldout3-0152, heldout3-0155, heldout3-0156, heldout3-0161, heldout3-0162, heldout3-0164, heldout3-0166, heldout3-0167, heldout3-0168, heldout3-0170, heldout3-0172, heldout3-0173, heldout3-0175, heldout3-0176, heldout3-0177, heldout3-0178, heldout3-0179, heldout3-0180, heldout3-0181, heldout3-0182, heldout3-0183, heldout3-0185, heldout3-0186, heldout3-0187, heldout3-0189, heldout3-0192, heldout3-0195, heldout3-0196, heldout3-0197, heldout3-0198, heldout3-0200, heldout3-0201, heldout3-0202, heldout3-0204, heldout3-0205, heldout3-0206, heldout3-0207, heldout3-0211, heldout3-0212, heldout3-0213, heldout3-0214, heldout3-0215, heldout3-0216, heldout3-0217, heldout3-0218.
- **Exec (attempted): 82/96 = 85.4%.** Failures by `code@stage`: `api_hallucination@execute` ×3, `contract_violation@contract` ×7, `invalid_solid@measure` ×1, `kernel_exception@execute` ×1, `timeout@execute` ×2 (sum 14).
- **Geometry:** prompt-checked 13/17 = 76.5% conditional; e2e (attempted denominators, §6 definitions) 13/31 = 41.9%.
- **Print-ready:** conditional 78/81 = 96.3%; e2e (attempted, exec-ok-but-unscored excluded) 78/95 = 82.1%. Exec-ok print-unscored: `heldout3-0048`; exec-ok print-false count 3.
- **Tokens (attempted, `total_tokens` only — no prompt/completion split exists):** n=96, sum 2,824,094, mean 29,418, median 25,405, p25 14,509, p75 36,776, p90 59,708, max 124,642 (percentiles by linear interpolation; source-02 percentile method unstated — treat cross-snapshot percentile comparisons as approximate).
- **By style (attempted only):** casual 44/53 exec (83.0% of 79 bank), dimensioned 38/43 exec (88.4% of 71 bank); print e2e casual 41/52, dimensioned 37/43; geometry e2e casual 0/9 (exec-ok unscored 44), dimensioned 13/22.
- The one curation-only case remains a transport error (read timeout, `heldout3-0036` in source 02). `compare_arms` still cannot score this arm: `covers_whole_bank` requires `curation.json` for every bank case (empty dirs missing → arm excluded).

> **Superseded source-02 snapshot (provenance only — do not cite as current):** 83 attempted (77 exec-ok = 92.8%; geometry conditional 13/17 = 76.5%; print conditional 74/76 = 97.4%), 1 degraded (`heldout3-0036`), 66 empty; failures api_hallucination ×3, invalid_solid ×1, kernel_exception ×1, timeout@execute ×1; tokens n=83 sum 1,960,363 mean 23,619 median 22,991. The top-up gained 13 attempted cases between source 02's computation and this recount.

> **Conflict note (teacher):** source 02 and source 04 (§3.10) both describe the 83-attempted snapshot. The fresh recount above supersedes both for current state; the mechanism caveats (empty-dir cause UNVERIFIED, tail-heavy missingness, `heldout3-0036` vs `heldout3-0072` vs base HTTP-500 distinctions) are unchanged.

### 6.7 Corrected headline row (teacher, fresh)

| arm | attempted /150 | exec_ok (attempted) | geometry conditional | geometry e2e (attempted) | print-ready conditional | print-ready e2e (attempted) |
|---|---:|---:|---:|---:|---:|---:|
| teacher-deepseek (FRESH recount 2026-12-12 16:39:00 UTC) | 96 (+1 degraded, 53 empty) | 82/96 = 85.4% | 13/17 = 76.5% | 13/31 = 41.9% | 78/81 = 96.3% | 78/95 = 82.1% |

Base/epoch-2/stage-2/pilot rows: see the Headline tallies table above (unchanged from source 02 / `compare.txt`).

> **Conflict note (stage2-vs-tuned citation):** the −9.3 pts / [−20.0, +1.3] / p=0.1196 stage2-vs-epoch2 row is verified by recomputation in source 02 but **does not exist in `box-pull/eval-v3/compare.txt`** (which contains only the two vs-base comparisons). Cite source 02's recomputation, not `compare.txt`, for that row. Conversely, all vs-base rates/deltas/wins/losses in §6.3 match `compare.txt` exactly (its p=0.0000 entries are rounded; exact recomputed p≤3.8e-16 for exec rows).
## 7. Downfalls, open risks, and unfinished items

### 7.1 Stage-2 regression — mechanism and attribution limits

- **Observed:** stage-2 exec 44.0% vs epoch-2 53.3% (−9.3 pts, CI [−20.0, +1.3], McNemar p=0.1196 on 28-vs-42 discordant pairs; §6.3). 42 epoch-2-only exec-ok cases are listed in §6.4 (stage-2 failure codes across them: invalid_solid@measure ×20, contract_violation@execute ×11, kernel_exception@execute ×9, api_hallucination@execute ×2), against 28 stage-2-only gains.
- **Mechanism hypotheses consistent with the records (UNVERIFIED as causes):** (a) RFT on only 155 winners + 275 anchors (430 rows, 2 epochs) is a much narrower distribution than the 2,578-row stage-1 corpus — catastrophic narrowing/forgetting of cases epoch-2 solved off-distribution is plausible; (b) winners are on-policy successes, so training reinforces already-working behaviour and adds no gradient on the 84 prompts with zero raw passes (§5.2) or on invalid-solid failure modes; (c) anchors are truncated at first PASS, which changes the trace distribution vs full corpus traces. None of these is established by the records; the records establish only the outcome and its failure-code shape.
- **Attribution limit:** the harness confound (§6.5) means the −9.3 pts cannot be split model-vs-harness. Deconfounding requires re-running one arm under the other's harness (UNVERIFIED which local flags would be needed).

### 7.2 Harness confounds and measurement gaps

- **Box vs local serving differs and local flags are UNVERIFIED** (slots, KV type q8 vs f16, reasoning budget, context, workers — none in local `arm.json`). Two secondary sources conflict and neither evidences the local Q8 runs: the stage-2 runbook *planned* box flags (`-c 49152 --parallel 2 --reasoning-budget 6144`) for a 50-case baseline, and `provenance-epoch2.txt` describes f16 serving (`-c 49152 --parallel 2`, ports 8080/8081) contradicting the local single-endpoint Q8 `arm.json`.
- **Stage-2 routing anomaly:** all 150 stage-2 attempts record `metadata.endpoint = http://127.0.0.1:8080/v1` despite least-busy dispatch over :8080/:8081 — per-case routed server UNVERIFIED (metadata may store the configured primary). Pulled `server0/1.log` are epoch-2 f16 servers, not the stage-2 eval servers.
- **Geometry is mostly unscored:** `spec=null` for all 150 bank cases; conditional geometry rests on 17–19 selected dimensioned cases per arm (selection rule UNVERIFIED — no checks field in either bank file; base's 4 exec-ok cases are all casual with no checks). `compare.txt`'s "unscored" column hides geometry-unscored counts (tuned 61, stage2 49, base 4).
- **Tokens:** only `total_tokens` recorded (no prompt/completion split) in every arm; token gaps (incl. stage-2 cheaper: mean 14,373 vs tuned 17,502) are UNVERIFIED as model effects given the harness confound.
- **Agent-loop PASS ≠ corpus PASS:** live-loop verdicts are kernel+DfAM only (no slicer); corpus rows carried kernel+DfAM+pinned slicer (§4.2–§4.3). `print_ready=None` periods (missing `prusa-slicer` on box) may affect collector verdicts — install timing UNVERIFIED (§4.5.9 of source 04).

### 7.3 UNVERIFIED items (carried from all four sources)

- Local tuned/base/pilot server flags (slots/KV/reasoning/context/workers); stage-2 per-case routed endpoint; prompt/completion token split.
- Why only 17–19 dimensioned exec-ok cases carry `prompt_checks` (selection rule in no source file).
- "Variant F" selection baseline (label occurs once in the tree; rules verified, alternatives UNVERIFIED); corpus-v2 64k split code/threshold; runbook token-prose basis; sampled-human rewrite input provenance (`/tmp` path in assembler defaults).
- Gradient-equivalence / parity claims in commit messages not re-run in source 01; export conversions not re-run there; offload/park measurements from runbook/commit messages not re-measured; fla op/grad parity still `unverified`, fast path evidenced by throughput only.
- Provision→setup duration and stopped `tuned-f16` interval cost on the box; rollout-restart causes; `stage2-refusal` completion (no `ARM-DONE` in pulled status) and `base-refusal` completion.
- Whether a git history rewrite ever happened (no evidence in this clone; untracking only — `f1d4723e`, `25f3f855`); intent behind uncommitted working-tree state at source-04 doc time.
- Runbook Step 6 local work (RTX 4060 gallery / visual audit) completion.

### 7.4 Unfinished / open items

1. **Destroy the box — OPEN, COST ACCRUING.** Instance `fdd6099c-9ca2-4468-839d-f7385c8c828e` alive at $0.942/h; destruction pending Vultr API key renewal (`~/.vultr-cli.yaml` expired per task brief; expiry UNVERIFIED from repo sources, contents not read). This is the single open cost item and the first action for whoever picks this up.
2. **Teacher top-up — OPEN.** At fresh recount (2026-12-12 16:39:00 UTC): 96/150 attempted, 1 degraded, 53 empty; arm excluded from `compare_arms` until whole. Empty-dir cause (pending vs lost-to-timeout) UNVERIFIED. Re-recount before citing.
3. **Refusal arms — UNVERIFIED completion.** Pulled `eval-status.txt` ends at `ARM-START stage2-refusal 2026-12-12T16:11:06Z`; no completion record for `stage2-refusal` or `base-refusal` in pulled files. (Refusal-11 bank and loader shape exist: §3.2, HEAD `5a57181a`.)
4. **Epoch 3 — deferred by decision** (§2.3); reopening requires new evidence, not just budget.
5. **CI gap:** `tests/test_loss.py` still skipped without the `[train]` extra (`46688eb3`) — the shadowing-bug survival mechanism is not closed.
6. **Same-harness re-run** to deconfound stage-2 vs epoch-2 (and local flag recording) — not done.
7. **Stale manifest text** in GGUF export manifests ("48 split … no fused") vs `verify_dump` fused acceptance — flagged, not fixed in source 01 (read-only research there); fix when next touching the exporter.
## 8. Appendix: artifact inventory, key commits, frozen-bank hashes

### 8.1 Artifact inventory (local paths)

**Weights / GGUF**

| artifact | local path |
|---|---|
| Epoch-2 (stage-1) Q8_0 / Q4_K_M / f16 | `box-pull/out/model-q8_0.gguf` (4.2G), `box-pull/out/model-q4_k_m.gguf` (2.6G), `box-pull/out/model-f16.gguf` (7.9G) |
| Base text-only Q8_0 | `box-pull/out-base/model-q8_0.gguf` (4.2G) |
| Stage-2 Q8_0 / Q4_K_M | `box-pull/stage2/model-q8_0.gguf` (4.2G), `box-pull/stage2/model-q4_k_m.gguf` (2.6G) |
| Epoch-1 Q8_0 (earlier, local) | `gguf/epoch1/model-q8_0.gguf` + `gguf/epoch1/manifest.json` |
| Stage-1 adapter (r32, checkpoints 138/276) | `box-pull/adapters/r32/` (`adapter_model.safetensors`, `checkpoints/checkpoint-138`, `checkpoints/checkpoint-276`) |
| Stage-1 adapter (local copy dir) | `adapters/r32-epoch1/` |
| Stage-2 adapter | `box-pull/stage2/adapter_model.safetensors` (+ `adapter_config.json`) |

**Results / logs / manifests**

| artifact | local path |
|---|---|
| Eval arms (150-case Q8) | `results/arms/tuned-q8/` (epoch-2 local), `results/arms/base-q8/`, `results/arms/stage2-q8/` (box, pulled), `results/arms/pilot-tuned-q8/` (4 cases), `results/arms/teacher-deepseek/` (in-progress top-up; §6.6) |
| Official compare output | `box-pull/eval-v3/compare.txt` (vs-base comparisons only) |
| Box logs | `box-pull/logs/{train,setup,post-train,prep-base,eval-v3,eval-status,eval-tuned,pilot-tuned,rollouts}.log` (+ `server0.log`, `server1.log` — epoch-2 f16 serving) |
| Stage-2 chain | `box-pull/stage2/chain-status.txt`, `box-pull/stage2/{stage2-train,build-stage2}.log` |
| Provenance / preflight | `box-pull/meta/{provenance-epoch2.txt,box-manifest.json,requirements-train.lock.txt,preflight*.json,park-24k.json,park-49k.json}` |
| Export manifests | `box-pull/meta/export.manifest.json` (epoch-2/base), `box-pull/meta/stage2-export.manifest.json` (llama.cpp rev `9a0a0c97b0614a1ac773eb3f7a5e36392bb3fea5` in both) |
| Box scripts (pulled) | `box-pull/meta/scripts/{train.sh,stage2_chain.sh,eval_v3_box.sh}` |
| SFT corpus + manifest | `data/sft/corpus-v2-clean.jsonl` + `data/sft/corpus-v2-clean.manifest.json`; raw inputs `data/sft/corpus-v2.jsonl`, `data/sft/corpus-v2-over64k.jsonl` (all gitignored, local only) |
| Stage-2 data | `box-pull/stage2/{prompts,epoch2-rollouts,stage2-rft}.jsonl` + `box-pull/stage2/stage2-rft.manifest.json` |
| Eval banks | `data/cases/eval-v3/` (218 bank / frozen 150 / frozen 50 + manifests), `data/cases/eval-v2/`, `data/cases/eval.jsonl` etc. (§3.2) |

`box-pull/` is untracked in git and the three `data/sft/corpus-v2*.jsonl` files are gitignored — present on this machine, not in the repo (source 03 caveat). At source-04 doc time the box-pull evidence and stage-2 results were uncommitted (UNVERIFIED as to intent).

### 8.2 Key commit hashes

From source 01 appendix (verified there via `git log`/`git show`) and source 04 timeline (278 commits, 2026-11-26→2026-12-12; HEAD at source writing `5a57181a`):

| hash | fix / milestone |
|---|---|
| `e038384e` | Train only turns that produced a gate-accepted part |
| `070c0469` | Tool definitions into rendered prompt; loss starts after role header |
| `30c8c849` | Wire-format tool args parsed for Qwen3.5 template; mask proven against it |
| `6aa7ab46` | Marker-route turn ends at next marker; text-only merge default, zero-change refusal |
| `ea822b21` | `rendered_turns` — mask stays in message indices when tool runs collapse |
| `355d479d` | One-pass token bounds via offset mapping |
| `58751938` | Concurrent tokenisation |
| `1eb919d8` | Cast both operands in chunked matmul (bf16 rows vs fp32 head) |
| `3e033d8d` | `num_items_in_batch` normalisation (8× loss bug) |
| `4bb193f3` | Chunked-loss crash on second chunk (shadowed counter) |
| `46688eb3` | Correction: loss bug does crash; CI never ran loss tests |
| `810f93a3` | Backward bf16 `index_put` cast; fla `torch_` bindings + cheap-check-first |
| `b726249b` | Keep vocab head in bf16 (2.54→1.27 GiB) |
| `39b3c3ba` | `group_by_length` sampling; DDP unused-param check left on |
| `41a2edbd` / `a999d93f` | `offload_activations` (+ flag, refused with `--stock-loss`) |
| `e90878e4` | `offload_checkpoints` rewires checkpoint fn; DDP unwrap |
| `9276afa2` | Refuse >10% silent row drops (`check_drops`) |
| `4e14d218` / `1c4d064f` / `64e6e914` | `clean_corpus.py` + byte-identity gate; kept pairs keep thinking, corpus hash-pinned/out of git; deterministic 15% keep-sample |
| `14e35738` / `70a976c5` | CPU merge, refuse partial merges; `--merge-only` |
| `86dda9ec` | Adapter device follows merge device; `gguf-dump` discovery; fused-SSM acceptance |
| `c0ab1e2b` | Per-rank `LOCAL_RANK` device placement |
| `dc053aa0` / `0c686e8f` / `0499f58f` | Agent-loop protocol; scored conversation; `--agent-loop` on `run_arm` |
| `80932577` | Agent arm scores fenced/passing program; `gate_from` from DfAM; prompt byte-identical |
| `b7ee0723` | Opt-in `stop_on_pass` for rollout collection |
| `cd802074` | `EndpointPool` dynamic dispatch |
| `8d9d7913` | `top_k`/`presence_penalty` flags for spec I5 |
| `5ef93d5c` / `136f53af` / `f71eb042` | GGUF traps mechanical; export calls `verify_dump`, `--mmproj` copies; real dump parsing, `--no-mtp`, compile-checked patches |
| `95c1b40c` / `681fb35b` / `96678408` | Stage-2 scripts (collect/build/chain) |
| `6cfd0ae2` / `533d3d33` / `c9c4f332` | Rollout ordering / freeze-and-append fixes |
| `5a57181a` | Refusal-11 in loader shape for stage-2 refusal check (HEAD at source-01 writing) |
| `f1d4723e` / `25f3f855` | Untrack run artefacts; `.gitignore` raw curation (untracking, not rewriting) |

### 8.3 Frozen-bank and corpus SHA-256s

**SFT corpus** (recomputed = manifest):

| file | rows | SHA-256 |
|---|---|---|
| `data/sft/corpus-v2.jsonl` | 2,434 | `fb0a761be36c16fd30d887fb3ee9e1f56e18d371ec7ce6e50fa0a142568213c3` |
| `data/sft/corpus-v2-over64k.jsonl` | 144 | `2c213b9343473df6d8dac9c92f81c4431ddab5f6a4d2b9b8167e603415804c2e` |
| `data/sft/corpus-v2-clean.jsonl` | 2,578 | `f67f5463ce9a5e52e079f602ff2efa30d26968c88df2106c44c70bc540b03abf` |
| `box-pull/stage2/stage2-rft.jsonl` | 430 | `71957b37606b69449b336303fb0002233269d7fcce2bea695dbc9632287f7456` |
| `box-pull/stage2/prompts.jsonl` | 264 | `d351fd7836ddd3d1a0ca895a14c220bb8c108f6be5a3cbadfa57c017de9cade9` |
| `box-pull/stage2/epoch2-rollouts.jsonl` | 1,056 | `285dd26275189c38c532e27647249c26515b9a0c6a30b46cca9fc85ed144f77a` |

**Eval-v3** (recomputed = manifest; bank 218 → frozen 150 seed 20261210 → frozen 50 seed 20261212):

| file | rows | SHA-256 |
|---|---|---|
| `data/cases/eval-v3/prompts.jsonl` | 218 | `136686be84a3045d133ae7d212eb446b1ae5c5c1a4edd0cc53fab630b4bec96a` |
| `data/cases/eval-v3/cases.jsonl` | 218 | `ce3782fb20ebb5c884e801d0e50e322593c465189e1054134eb7360cad6a8041` |
| `data/cases/eval-v3/prompts-150.jsonl` | 150 | `25b226b6bd25a64dd545d969b34527a0825c71714590b84fbae5dd3b7c80126c` |
| `data/cases/eval-v3/cases-150.jsonl` | 150 | `3b085f70d477a254b2e72c3d137ebb756e4431278e62648942dc561b9608f0cd` |
| `data/cases/eval-v3/cases-50.jsonl` | 50 | `95effe4a965610abb462ab24b5fb925373ff7ce9251caeb216233478778e1df3` |

**Eval-v2** (363 prompts): `eval.jsonl` 48 `5d665da72732f1fb234631fa3f04bb5fcdcd65dc7ee6105293be8bbf7a7ee0dc`; `open.jsonl` 12 `ecb80064d5d362c3e8123d99308b3f6bd0f3a89fa6a9b4fd90f337ebae3a9ba3`; `sampled-template.jsonl` 171 `1e4d888af8ecab6d765c0a396c2995a70848e8d26877dea75203443bc0f3f91c`; `sampled-human.jsonl` 121 `288fa54a5cca7478239fab7baec699f5188a2709a6313fb33d650cce8e44c865`; `refusal.jsonl` 11 `e73bb55486c87a82d8bca2eb325d0da10556c1a78431b45095bfd6def9c802ef`; `prompts.jsonl` 363 `0acbc7c8cdee1145fce6c42c56114e44263d0a9354bcb486d584d6b20bf34f8b`; `refusal-cases.jsonl` 11 `f0f5a0cdde81a41026f57bd3dab790f91f88c0b8c51d8b3b31c946a49cd98677`.

**Eval v1** (235): `eval.jsonl` 48 `406b52cf8ff6bff137791605a0f06ced893b4a695dc93d0cbcf19ab4549b8c23`; `eval_open_ended.jsonl` 12 `564cee539ee6d7578c5f12ed8093fafe412006d5e7a840ec7b8e5f66c25cc799`; `eval_sampled.jsonl` 175 `bfa37db93246d4627de8924b2a1c2dd4829705bcc85e821aa30f9839349df4f1`.

### 8.4 Source map

| compiled section | source |
|---|---|
| §2 | 04 §§1–2, 4 (lightly condensed; incidents moved to §4.5) |
| §3 | 03 §§1–2 (+ §3 summary) |
| §4 | 01 §§1–5 + appendix; incidents from 04 §3 |
| §5 | 03 §3 + 01 §3.2 (`stop_on_pass`) + 04 §2/§3.8 timings and ordering fix |
| §6 | 02 (non-teacher verbatim) + fresh teacher recount §6.6–§6.7 at compile time |
| §7 | Synthesised from all four |

*End of compiled record.*
