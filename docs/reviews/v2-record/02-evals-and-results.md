# 02 — Evals and results

All statistics below were recomputed from the raw records with Python (not copied from
summaries): last line of each `attempts.jsonl`, each `curation.json`, `arm.json`, and a
`case_id` join to `data/cases/eval-v3/cases-150.jsonl` for `prompt_style`. Definitions
replicate `partcraft/compare.py` (`verdicts_for`, `_end_to_end`, `mcnemar_p`,
`bootstrap_delta`) and `partcraft/evaluation.py` (`score_case`, `load_pilot_records`).
Every arm has exactly one attempt line per attempted case (`max_attempts: 1`,
`attempt_count: 1`), so "last attempt" = the only attempt. Anything not derivable from
these files is marked **UNVERIFIED**.

Sources: `results/arms/tuned-q8` (epoch-2 local), `results/arms/base-q8`,
`results/arms/stage2-q8` (box, pulled), `results/arms/teacher-deepseek` (in-progress
top-up, snapshot as-is), `results/arms/pilot-tuned-q8` (4 cases),
`box-pull/eval-v3/compare.txt` (official `compare_arms` output, cross-check only),
`box-pull/meta/scripts/eval_v3_box.sh` (box server launch),
`data/cases/eval-v3/cases-150.jsonl` (150 cases: 79 casual / 71 dimensioned, all
`family=open_ended`, `assertable=false`, `spec=null`, tier 2).

## Definitions and denominator caveats (read before the tables)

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

## Headline tallies per arm

| arm | attempted /150 | exec_ok (of attempted) | exec_ok (bank, degraded=fail) | geometry conditional (prompt-checked) | geometry e2e | print-ready conditional | print-ready e2e |
| --- | --- | --- | --- | --- | --- | --- | --- |
| tuned-q8 (epoch2, local) | 150 | 80/150 = 53.3% | 80/150 = 53.3% | 9/19 = 47.4% | 9/89 = 10.1% | 72/79 = 91.1% | 72/149 = 48.3% |
| stage2-q8 (box) | 150 | 66/150 = 44.0% | 66/150 = 44.0% | 11/17 = 64.7% | 11/101 = 10.9% | 65/66 = 98.5% | 65/150 = 43.3% |
| base-q8 (local) | 149 (+1 degraded) | 4/149 = 2.7% | 4/150 = 2.7% | 0/0 — no checks | 0/146 = 0.0% | 4/4 = 100% | 4/150 = 2.7% |
| teacher-deepseek | 149 (+1 degraded) | 132/149 = 88.6% | 132/150 = 88.0% | 18/30 = 60.0% | 18/48 = 37.5% | 126/130 = 96.9% | 126/148 = 85.1% |
| pilot-tuned-q8 | 4 of 4 present | 3/4 = 75.0% | n/a (4-case pilot) | 0/0 — no checks | 0/1 scored (3 unscored) | 3/3 = 100% | 3/4 = 75.0% |

Print-unscored exec-ok cases: tuned 1 (`heldout3-0047`), teacher 1
(`heldout3-0048`), stage2 0, base 0, pilot 0. Exec-ok-but-print-false: tuned 7
(0049, 0063, 0071, 0083, 0200, 0205, 0218), stage2 1 (0103), teacher 2 (0066, 0120).

## Failure-code taxonomy (`execution.error.code@stage`, last attempt)

| failure (code@stage) | tuned-q8 | base-q8 | stage2-q8 | teacher-deepseek | pilot-tuned-q8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| api_hallucination@execute | 5 | 96 | 10 | 3 | 0 |
| invalid_solid@measure | 32 | 5 | 35 | 3 | 0 |
| contract_violation@execute | 11 | 39 | 20 | 0 | 0 |
| kernel_exception@execute | 20 | 4 | 17 | 1 | 1 |
| timeout@execute | 0 | 0 | 0 | 2 | 0 |
| contract_violation@contract | 1 | 1 | 1 | 8 | 0 |
| syntax_error@compile | 1 | 0 | 1 | 0 | 0 |
| **sum of attempt errors** | **70** | **145** | **84** | **17** | **1** |
| exec-fail with no attempt (transport, curation only) | 0 | 1 | 0 | 1 | 0 |
| exec-ok, no error | 80 | 4 | 66 | 132 | 3 |

Every attempted exec-failure has an `execution.error`; there are no error-but-exec-ok
attempts. Base's failure table sums to 131, not 146 exec-failures, because its 15
transport-error cases never produced an attempt (see teacher/base notes below).
The dominant tuned/stage2 failure is now `invalid_solid@measure` (32/35) — programs
that ran but produced zero or ≥2 solids / non-watertight results — whereas base is
dominated by `api_hallucination@execute` (96).

## Per-style rates (join to `cases-150.jsonl`: 79 casual / 71 dimensioned)

| arm | exec casual | exec dimensioned | print e2e casual | print e2e dimensioned | geometry e2e casual | geometry e2e dimensioned |
| --- | --- | --- | --- | --- | --- | --- |
| tuned-q8 | 42/79 = 53.2% | 38/71 = 53.5% | 38/78 = 48.7% | 34/71 = 47.9% | 0/37 | 9/52 = 17.3% |
| stage2-q8 | 34/79 = 43.0% | 32/71 = 45.1% | 33/79 = 41.8% | 32/71 = 45.1% | 0/45 | 11/56 = 19.6% |
| base-q8 | 4/79 bank = 5.1% (4/72 attempted) | 0/71 bank = 0% (0/63 attempted) | 4/79 = 5.1% | 0/71 | 0/75 | 0/71 |
| teacher-deepseek (attempted only) | 39/41 = 95.1% | 38/42 = 90.5% | 37/38 scored | 37/38 scored | 0/2 scored (39 unscored) | 13/21 scored |
| pilot-tuned-q8 | 3/4 casual only | — (no dimensioned cases) | 3/4 | — | 0/1 scored (3 unscored) | — |

Geometry-by-style is degenerate for casual prompts: no casual case in any arm has
prompt checks, so casual geometry e2e is 0/(exec-failures) with every exec-ok casual
case unscored. All checked geometry is in the dimensioned subset (19 tuned / 17 stage2 /
17 teacher of 71 dimensioned cases). Exec rates are near-identical across styles for
tuned (53.2 vs 53.5%) and stage2 (43.0 vs 45.1%); base's 4 successes are all casual.

## Token usage per case

`usage` contains only `total_tokens` in every attempt of every arm (602 attempts
checked: 150+149+150+149+4; the 14 base-q8 retry records from 2026-12-12 also carry
prompt/completion splits) — for the pre-retry arms there is no prompt/completion
split in the records, so any
prompt-vs-completion breakdown is **UNVERIFIED**. `total_tokens` is per attempt
(= per case here, one attempt each) and, under `agent_loop`/`max_calls: 4`, aggregates
the case's calls as recorded by the harness. Distributions over attempted cases:

| arm | n | sum | mean | median | p25 | p75 | p90 | max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| tuned-q8 | 150 | 2,625,373 | 17,502 | 17,931 | 12,578 | 21,812 | 25,952 | 33,725 |
| stage2-q8 | 150 | 2,155,956 | 14,373 | 14,124 | 10,189 | 18,098 | 22,628 | 30,709 |
| base-q8 | 149 | 1,539,823 | 10,334 | 9,587 | 8,069 | 11,349 | 15,291 | 27,458 |
| teacher-deepseek | 149 | 4,829,638 | 32,414 | 25,650 | 14,708 | 41,375 | 66,173 | 125,162 |
| pilot-tuned-q8 | 4 | 76,240 | 19,060 | 18,684 | 14,470 | 23,274 | 25,164 | 26,425 |

By outcome (mean/median tokens): tuned pass 16,669/16,499 (n=80) vs fail
18,455/18,345 (n=70); stage2 pass 12,338/10,611 (n=66) vs fail 15,972/15,652 (n=84);
base pass 7,568/7,556 (n=4) vs fail 10,355/9,765 (n=131). Failing cases cost more
tokens than passing ones in all three 150-case arms; stage2 is cheaper than tuned
overall (mean 14,373 vs 17,502) — but see the harness confound: server-side reasoning
caps differ and are not recorded locally, so token gaps cannot be attributed to the
model alone. **UNVERIFIED** as a model effect.

## Paired comparisons

### Versus base-q8 (cross-check against `box-pull/eval-v3/compare.txt`)

Recomputed values match `compare.txt` exactly (rates, denominators, wins/losses, n):

| comparison | metric | delta | wins | losses | McNemar p (recomputed) | n |
| --- | --- | --- | --- | --- | --- | --- |
| stage2 vs base | exec_ok | +41.3 pts | 65 | 3 | 3.6e-16 (file: 0.0000) | 150 |
| stage2 vs base | e2e print-ready | +40.7 pts | 64 | 3 | 6.8e-16 (file: 0.0000) | 150 |
| stage2 vs base | e2e geometry | +11.2 pts | 11 | 0 | 0.0010 | 98 |
| tuned vs base | exec_ok | +50.7 pts | 79 | 3 | 3.8e-20 (file: 0.0000) | 150 |
| tuned vs base | e2e print-ready | +45.6 pts | 71 | 3 | 7.2e-18 (file: 0.0000) | 149 |
| tuned vs base | e2e geometry | +10.5 pts | 9 | 0 | 0.0039 | 86 |

### Stage2 vs epoch-2 (tuned-q8) — discordant pairs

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

## Regression examples: tuned exec-ok, stage2 exec-fail (42 cases)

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

## Box-vs-local harness confound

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

## Teacher arm state (in-progress top-up, snapshot as of computation)

`results/arms/teacher-deepseek/runs/`: 150 case dirs = **83 with attempts.jsonl**
(one line each; curation status success 77 / failed 6), **1 with curation.json only**
(`heldout3-0036`, status `transport_error`), **66 empty dirs** (no `curation.json`,
no `attempts.jsonl`).

- The one recorded transport failure is `heldout3-0036` (casual, "Something to prop
  my tablet up on my knees…"): `TeacherTransportError: transport failure: The read
  operation timed out` (curation `transport_error`/`transport_errors`, 2026-12-12T15:30:09Z).
  That is the only curation-recorded transport timeout. (Distinct: `heldout3-0072`
  has `timeout@execute` — the generated *program* exceeded the 60 s execution
  wall-clock — and `heldout3-0048` exec-ok with top-level `slice_error`.)
- Empty dirs (66): 0037, 0044, 0045, 0050, 0058, 0059, 0069, 0070, 0080, 0082, 0089,
  0093, 0097, 0103, 0126, 0129, 0133, 0137, 0138, 0144, 0145, 0149, 0152, 0155, 0156,
  0161, 0162, 0164, 0166, 0167, 0168, 0170, 0172, 0173, 0175, 0176, 0177, 0178, 0179,
  0180, 0181, 0182, 0183, 0185, 0186, 0187, 0189, 0192, 0195, 0196, 0197, 0198, 0200,
  0202, 0204, 0205, 0206, 0207, 0211, 0212, 0213, 0214, 0215, 0216, 0217, 0218.
  By style: casual attempted 41/79 (37 empty + 1 degraded), dimensioned attempted
  42/71 (29 empty). Dir mtimes span the original run window
  (2026-12-12T06:43Z–13:33Z); attempted files run to 2026-12-12T13:32:51Z. Whether an
  empty dir means "not yet run (top-up pending)" vs "timed out before any record was
  flushed" is **UNVERIFIED** from the records. Counts will change if the top-up
  continues; treat all teacher rates above as a partial, non-random subset
  (tail-heavy missingness from `heldout3-0133` onward).
- `compare_arms` cannot score this arm as-is: `covers_whole_bank` requires
  `curation.json` for every bank case (66 missing → arm excluded), and
  `load_pilot_records` raises on the first missing `curation.json`.
- Teacher attempted-case results (n=83): exec 77/83 = 92.8%; failures are
  api_hallucination@execute ×3, invalid_solid@measure ×1, kernel_exception@execute ×1,
  timeout@execute ×1. This is an upper-bound reference on a partial bank, not a
  completed 150-case arm.

For contrast, base-q8's 15 no-attempt cases are all curation-recorded transport
errors of a different kind — `TeacherHTTPError: HTTP 500 … Failed to parse tool call
arguments as JSON` (llama.cpp tool-call parse failures on very long outputs) — listed
in `curation.json:transport_error`. Tuned, stage2 and pilot have no transport errors.

## Cross-check summary vs `box-pull/eval-v3/compare.txt`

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
3. Base denominators include its 1 remaining degraded transport-error case as an exec
   failure (exec 4/150, geometry e2e 0/146), while its failure table sums to 145
   attempts — the 1 appears in neither the failure rows nor as successes. (The
   original 15 degraded cases were retried 2026-12-12: 14 failed normally, 1
   re-errored with the same oversized-tool-call HTTP 500.)
4. "Same decoding settings; only the model differs" (file header) is inaccurate for
   stage2-vs-local arms w.r.t. endpoints/dispatch and (unrecorded) server flags.
5. Conditional print-ready rows in compare.txt (100% vs 100%, n=1) rest on the single
   shared case where both arms have a print verdict — not a meaningful comparison;
   the e2e rows are the usable ones.

## UNVERIFIED items

- Local (tuned/base/pilot) server flags: parallel slots, KV cache type (q8 vs f16),
  reasoning budget, context size, worker count. Not in `arm.json` or metadata.
- Per-case routed endpoint for stage2 (all attempts record :8080).
- Prompt/completion token split (only `total_tokens` recorded, all arms).
- Why only 17–19 of the dimensioned exec-ok cases carry `prompt_checks`, and why
  base's 4 exec-ok cases carry none (consistent with "checks only on some
  dimensioned cases", selection rule not in any source file).
- Cause of teacher's 66 empty dirs (pending top-up vs unrecorded timeouts), and any
  changes after this snapshot.
- Any harness-vs-model attribution of the stage2-vs-epoch2 delta, and of token-use
  differences, pending a same-harness re-run.

## Source index

- Attempts/curation/arm settings: `results/arms/{tuned-q8,base-q8,stage2-q8,teacher-deepseek,pilot-tuned-q8}/arm.json` and `…/runs/<case_id>/{attempts.jsonl,curation.json}`.
- Bank + styles: `data/cases/eval-v3/cases-150.jsonl` (79 casual / 71 dimensioned); `data/cases/eval-v3/prompts-150.jsonl` (same styles, no checks field).
- Official compare output: `box-pull/eval-v3/compare.txt`; definitions in `partcraft/compare.py`, `partcraft/evaluation.py`, `scripts/compare_arms.py`.
- Box launch + run log: `box-pull/meta/scripts/eval_v3_box.sh`, `box-pull/logs/eval-v3.log`, `box-pull/logs/eval-status.txt`; conflicting secondary descriptions in `docs/runbooks/stage2-rft-and-eval.md` and `box-pull/meta/provenance-epoch2.txt`.
