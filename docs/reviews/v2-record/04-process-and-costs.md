# 04 — Process, timeline, costs, and incidents

Every claim below is grounded in a named source: the git log (`git log
--date=short --format='%h %ad %s'`), files under `box-pull/` (logs pulled from
the rented box, plus `box-pull/meta/` manifests), `docs/runbooks/`, and
`docs/specs/partcraft-v2-freeform-thinking.md`. Anything that could not be
confirmed from those sources is marked **UNVERIFIED**. Dates are commit dates
as recorded in the log (2026-11-26 to 2026-12-12) unless a log timestamp is
quoted, in which case box timestamps are UTC (`Z`) and local file mtimes are
−05:00.

## 1. Timeline: the git log as spine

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

### On alleged filter-branch rewrites

The task brief asked to note filter-branch rewrites "if the log shows it".
It does not: there is no `.git/refs/original/`, no filter-branch reflog
entries, and no commit whose author date differs from its committer date
(checked over the full log). What the log *does* show is untracking, not
rewriting: `f1d4723e` (2026-12-09, "Stop tracking run artefacts and logs",
removing the 4,742 files a blanket add had swept in) and `25f3f855`
(2026-12-10, `.gitignore` for the raw curation). Whether a history rewrite
happened mid-session outside what this clone records is therefore
**UNVERIFIED** from the sources available here; no claim below depends on it.

## 2. The rented box run

Box: Vultr `vcg-a16-12c-120g-32vram`, 2× A16 16 GB, instance
`fdd6099c-9ca2-4468-839d-f7385c8c828e`, region ewr
(`box-pull/meta/provenance-epoch2.txt:5`; plan and $0.942/h rate in
`docs/runbooks/train-on-rental.md` §1). The box is billed per wall-clock hour
whether or not a job is running (runbook §12).

### Phase durations (from pulled logs/manifests)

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

### Cost table and budget frames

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

### Box not yet destroyed — idle burn flagged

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

## 3. Major incidents and their fixes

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
    83/150 cases attempted, 1 degraded, **66 empty case dirs** whose cause —
    "not yet run (top-up pending)" vs "timed out before any record was
    flushed" — is **UNVERIFIED** from the records (ibid.). Distinct timeouts
    not to conflate: `heldout3-0072` is `timeout@execute` (generated program
    exceeded the 60 s execution wall), and base-q8's 15 no-attempt cases are
    HTTP 500 tool-call JSON parse failures, not read timeouts (ibid.).

## 4. Key decisions, with dates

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

## 5. What remains undone / open at doc time

1. **Destroy the box (open, cost accruing).** Instance
   `fdd6099c-…` still alive at $0.942/h; destroy pending Vultr API key
   renewal (`~/.vultr-cli.yaml`, §2). This is the single open cost item.
2. **`stage2-refusal` / `base-refusal` arms.** Pulled `eval-status.txt` ends
   at `ARM-START stage2-refusal 2026-12-12T16:11:06Z` with no `ARM-DONE`;
   the scripted `base-refusal` arm (`eval_v3_box.sh`) has no completion
   record in the pulled files. Completion **UNVERIFIED** (§2).
3. **Teacher arm top-up.** 66/150 case dirs empty, 1 transport-error-only;
   arm excluded from `compare_arms` until the bank is whole
   (`02-evals-and-results.md`). Whether empty means pending vs lost is
   **UNVERIFIED**.
4. **Epoch 3**: deferred by decision (§4), not scheduled — reopening it
   requires new evidence, not just budget.
5. **CI coverage gap for the loss module**: `tests/test_loss.py` still
   skipped in CI (`46688eb3`; readiness doc "still skipped in CI") — the
   shadowing bug's survival mechanism is not yet closed.
6. **fla parity**: `fla op/grad parity` remain `unverified` in the pulled
   preflight JSONs (§3.5); fast-path evidence is throughput-based.
7. **Runbook Step 6 local work** (RTX 4060 gallery, web-app quick wins,
   write-up; `docs/runbooks/stage2-rft-and-eval.md` §2 Step 6): web commits
   landed 2026-12-11 (`9147e687`–`21d05d7b`), but completion of the gallery/
   visual audit step is **UNVERIFIED** from the sources used here.
8. **Uncommitted working-tree state** at doc time: `git status` showed
   modified files (`partcraft/pipeline.py`, `partcraft/web/*`, `results/benchmark.*`,
   tests) and untracked `box-pull/`, `results/arms/*-q8/`, and the stage-2
   runbook — i.e. the box-pull evidence and stage-2 results were not yet
   committed (**UNVERIFIED** as to intent; may be deliberate).

## Sources

- `git log --date=short --format='%h %ad %s'` (278 commits, 2026-11-26–2026-12-12); individual commits cited inline.
- `box-pull/logs/train.log` (epoch-2 `train_runtime` 101,800 s), `box-pull/logs/setup.log`, `post-train.log`, `prep-base.log`, `eval-status.txt`, `eval-v3.log`, `rollouts.log`.
- `box-pull/stage2/chain-status.txt`, `stage2-train.log` (`train_runtime` 5,498 s), `build-stage2.log`, `stage2-rft.manifest.json`; scripts in `box-pull/meta/scripts/` (`train.sh`, `stage2_chain.sh`, `eval_v3_box.sh`).
- `box-pull/meta/box-manifest.json`, `provenance-epoch2.txt`, `preflight*.json`, `park-*.json`, `export.manifest.json`, `stage2-export.manifest.json`, `requirements-train.lock.txt`.
- `docs/runbooks/train-on-rental.md`, `docs/runbooks/stage2-rft-and-eval.md` (2026-12-12), `docs/specs/partcraft-v2-freeform-thinking.md` (I5/A3/I8), `docs/reviews/v2-finetune-readiness.md` (2026-12-10), `docs/research/finetune-run-1.md` (2026-12-06), `docs/reviews/v2-record/01-code-and-training.md`, `docs/reviews/v2-record/02-evals-and-results.md`.
