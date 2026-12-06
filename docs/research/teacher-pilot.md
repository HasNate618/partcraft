# Teacher pilot results

The family-graded pilot: 32 hand-authored `PartSpec` cases across plate, block, l_bracket, and
u_bracket. The freeform request corpus has its own write-up in `request-pilot.md`, which supersedes
this one for anything about open-ended requests.

Measured tables only. The go/no-go decision is recorded by hand below.

## Overall

| Metric | Value |
|---|---|
| Cases | 32 |
| Execution rate (evidence-weighted) | 100.0% |
| First-attempt spec pass rate | 77.4% |
| Final spec pass rate | 100.0% |
| Repair usage rate | 25.0% |
| Repair success rate | 100.0% |
| Print-ready rate | 100.0% |
| Unasserted fields (total) | 0 |
| Unasserted fields (mean per case) | 0.0 |
| Prompt tokens | 29517 |
| Completion tokens | 132338 |
| Latency p50 (s) | 17.23350164599833 |
| Latency p95 (s) | 119.39714085598825 |
| Transport failures | 0 |

## By family

| Group | Cases | Execution (evidence-weighted) | First spec pass | Final spec pass | Repair used | Repair success | Print-ready |
|---|---|---|---|---|---|---|---|
| block | 8 | 100.0% | 87.5% | 100.0% | 12.5% | 100.0% | 100.0% |
| l_bracket | 8 | 100.0% | 85.7% | 100.0% | 25.0% | 100.0% | 100.0% |
| plate | 8 | 100.0% | 100.0% | 100.0% | 0.0% | n/a | 100.0% |
| u_bracket | 8 | 100.0% | 37.5% | 100.0% | 62.5% | 100.0% | 100.0% |

## By tier

| Group | Cases | Execution (evidence-weighted) | First spec pass | Final spec pass | Repair used | Repair success | Print-ready |
|---|---|---|---|---|---|---|---|
| 1 | 24 | 100.0% | 82.6% | 100.0% | 20.8% | 100.0% | 100.0% |
| 2 | 4 | 100.0% | 50.0% | 100.0% | 50.0% | 100.0% | 100.0% |
| 3 | 4 | 100.0% | 75.0% | 100.0% | 25.0% | 100.0% | 100.0% |

## Error classes

| Error class | Count |
|---|---|
| none | 0 |

## Gate

| Condition | Threshold | Measured | Passed |
|---|---|---|---|
| Tier-1 final spec pass | 70.0% | 100.0% | yes |
| Overall execution | 90.0% | 100.0% | yes |
| Complete receipts | every case | yes | yes |
| Required unasserted fields | 0 | 0 | yes |

**Computed gate_passed:** `true`

## Decision

<!-- GO/NO-GO: record the human decision here. -->
