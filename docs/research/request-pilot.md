# Request pilot: 22 cases through DeepSeek flash

Four paid runs of the same requests through `opencode-go/deepseek-v4.1-flash` on the local Bifrost
gateway: the 22-case set twice, before and after the defects the first run exposed were fixed, then
the 8 mechanism cases twice, before and after the repair loop was fixed. The purpose was not a
quality score. It was to find out whether the request pipeline produces cases a teacher can answer,
a kernel can execute, and a judge can hold to something.

Total spend: **$1.25**, over 27, 28, 19, and 19 teacher calls.

## Setup

- Cases: 169 sampled requests (`data/cases/pilot.jsonl`), 22 selected for the pilot: 6 tier 1,
  8 tier 2, 8 tier 3, plus the two impossible requests.
- Tiers: 1 prismatic panels and solids, 2 vessels and assemblies, 3 anything with a mechanism.
- Teacher: temperature 0.2, seed 20261127, `max-tokens 65536`, up to 3 attempts per case.
- Judges: CadQuery kernel for execution, `check_expectations` for the dimensions the prompt states,
  DfAM for printing, PrusaSlicer for slicing. No human grading.

## Run 1 (before fixes)

| tier | ran | checked | geometry | printable |
| --- | --- | --- | --- | --- |
| 1 | 6 | 0 | 6 (100%) | 3 (50%) |
| 2 | 8 | 0 | 6 (75%) | 4 (50%) |
| 3 | 8 | 3 | 6 (75%) | 1 (12.5%) |
| all | 22 | 3 | 18 (81.8%) | 8 (36.4%) |

27 teacher calls, 21,181 prompt tokens, 622,217 completion tokens. Only three of the 22 prompts
stated anything the dimension checker could hold them to, so that 81.8% covered a fifth of the
evidence. The `checked` column exists because of this table.

## Defects the run found, all in the harness

**D1. The sampler asked for a shape that cannot exist.** *"A cap that seals a 25 mm tube end… about
27 x 22 x 2 mm… snap fit… 3 mm minimum wall"*. A 2 mm cap cannot have a 3 mm wall or a snap arm. The
teacher built 22 mm instead and was marked wrong for being right. Fixed: the thinnest dimension a
request may state now rises with what the request also asks for (3 mm with a wall constraint, 4 mm
with any mechanism) and wins over the archetype proportions
(`tests/test_requests.py::test_a_request_never_asks_for_a_thickness_its_own_constraints_forbid`).

**D2. A partial request made a claim nothing checked.** *"About 21 mm across"* is a stated size, and
the dimension checker only read `A x B x C mm` triples. A 100 mm bracket answered a 21 mm request
and the case passed. Fixed: `N mm across` is now a claim on the longest side inside a 0.5–2.0x band,
because a rough size is a gross-miss detector rather than a tolerance. Checkable cases in the corpus
went from 3 to 132 of 169.

**D3. Out of bed was reported as a broken mesh.** A housing for a 400 mm drawer produced *"slicer
produced no G-code"*, and the repair packet told the teacher its mesh was not manifold. It was 407
mm
on a 250 mm bed. Fixed: DfAM's bed check now classifies it (`exceeds_bed`, with the measured size
and
the bed) and the loop does not retry it
(`tests/test_curation.py::test_a_part_bigger_than_the_bed_is_not_called_a_mesh_defect`).

**D4. The print repair was unreachable for exactly the tier that needs it.** A case earns print
feedback only when `print_intent` is set, and setting it also makes print readiness decide the
verdict. Mechanism cases therefore paid for broken walls in silence. Fixed: `print_feedback` asks
for
the repair without gating on it, and mechanism cases get it by default (61 of 169 cases).

## Run 2 (after the four fixes)

| tier | ran | checked | geometry | printable |
| --- | --- | --- | --- | --- |
| 1 | 6 | 3 | 6 (100%) | 3 (50%) |
| 2 | 8 | 5 | 6 (75%) | 4 (50%) |
| 3 | 8 | 7 | 6 (75%) | 1 (12.5%) |
| all | 22 | 15 | 18 (81.8%) | 8 (36.4%) |

The headline rate did not move; the evidence under it did, from 3 checkable cases to 15. Two of the
four failures happened because something checked them: a bracket asked for "about 21 mm across" and
returned 100 mm, and a housing was classified `exceeds_bed` at 407 mm instead of being called a
broken mesh. 28 teacher calls, 22,882 prompt tokens, 832,288 completion tokens.

## What the teacher got wrong

**M1. Cap thickness.** With the contradiction removed (`27 x 22 x 4 mm`) it still built
`31.4 x 22 x 22`: it read the third dimension as cup depth, not wall thickness.

**M2. A 5x oversize bracket.** `about 21 mm across` → 100 mm. Visible only after D2.

**M3. Walls.** Four of the five unprintable parts were walls: 0.04, 0.06, 0.21, and 0.80 mm against
a
0.8 mm threshold, all on thread crests, snap lips, and hinge webs. The teacher can produce CadQuery
that executes and hits an envelope. It does not yet give a compliant feature a thickness.

**M4. Impossible requests are built, not questioned.** Both did the wrong thing, twice, by building.
The contradiction is stated plainly (`one part only, must come apart again`) and the oversized one
sits next to the bed size. At n=2 this does not separate "not salient enough" from "does not
question
premises".

## Run 3: print repair on the mechanism tier

The same 8 tier-3 cases with `print_feedback` on: the teacher is shown the DfAM warning and asked to
fix it, print readiness still does not decide the verdict. $0.30, 21,348 prompt / 686,899 completion
tokens over 19 teacher calls.

| | run 2 | run 3 |
| --- | --- | --- |
| printable | 1 of 8 | 5 of 8 |
| geometry ok | 6 of 8 | 6 of 8 |

Three of the flips are the exact trajectory this corpus exists to collect:

| case | walls per attempt | outcome |
| --- | --- | --- |
| adaptor, screw thread | 0.30 → 0.65 → pass | thread crest thickened across two repairs |
| bracket, sliding rail | 0.69 → pass | one repair |
| bracket, pin hinge | truncated → 0.62 → pass | repair resumed after a truncation |

The three that stayed unprintable did not fail on walls:

- **living hinge** fixed its 0.35 mm wall on attempt 2 and then hit `Collapsing overhang`, then
  `Thin fragile part`. Each repair fixed one defect and exposed the next; three attempts were not
  enough, and nothing indicates it could not be done with more.
- **captive pin** hit stability warnings (`Floating bridge anchors`, `Low bed adhesion`) and then a
  **truncation at the 65,536-token ceiling** on attempt 2, costing a repair slot.
- **snap fit** raised a kernel exception (`StdFail_NotDone`) and produced two attempts with no
  measurable geometry.

Two consequences followed, both now fixed in the loop.

Truncation at 65k is not rare (2 of 22 attempts here) and it was spending a repair attempt. It now
gets the attempt back, with two truncation retries allowed per case before the case is called a
runaway (`MAX_TRUNCATION_RETRIES`).

A case whose defects arrive one at a time was told about one defect per attempt. The repair packet
now lists the defects from every earlier attempt and says to fix them in one program. A living hinge
that thickened its wall and then collapsed an overhang now hears about both on the attempt that
follows.

## Run 4: the same 8 cases with the loop fixed

4 of 8 printable, $0.32, 24,746 prompt / 743,515 completion tokens over 19 teacher calls. That is
inside the noise of 8 cases: two cases flipped each way, and the same fixed seed produced different
answers on the two runs, so the provider is not honouring it exactly. Neither run can separate 50%
from 62%.

What the run does confirm is the machinery. One case took 4 attempts for a 3-attempt budget because
a truncation no longer spends a repair, and two repairs carried the defect history to the teacher.

It also exposed a defect in the fix itself: the history listed every stability warning twice,
because
a warning that fails the part appears in the hard list with the slicer prefix and in the stability
list without one. Two cases were sent nine lines for three problems. Deduped since.

## Fixed after the review (2026-12-04)

Five things this write-up exposed, all in the harness, none yet re-measured:

1. **The contract allows a refusal.** The exception clause is now in `SYSTEM` and in every repair
   reminder, so `declined` is reachable. Re-running the two impossible cases is the test.
2. **Text-only runs carry no attachment.** 65 of 169 prompts said "I've attached a photo" and had
   none; those completions teach a model that attachments carry no information. `build_cases`
   defaults to `images=False`, and `slots_for` only describes a picture whose placeholder is in the
   prompt.
3. **A failed claim earns a repair.** Dimension checks were computed, stored, reported, and never
   fed back, so the 40 mm part answering "about 22 mm across" spent its remaining attempts on
   printing. Failing claims now produce a `claim_mismatch` packet.
4. **Shape checks run and repair.** `archetypes.evaluate` was imported by nothing: a solid block
   answering a tray or housing passed. It now runs on every executed attempt that carries a request,
   fails the verdict, and produces a `shape_mismatch` packet.
5. **The rough-size band is 0.6–1.6, not 0.5–2.0,** which is what let the 1.8x miss pass.

The corpus also broadened: 54 objects including everyday vessels (bottle, cup, funnel, planter,
organizer, enclosure, case, handle, dock) and a `contents` target group, plus target sizes drawn
continuously (540 distinct target strings per 1,000 requests, from 48 templates).

## Run 5 — token budget A/B (2026-12-04)

The question: does a 4x smaller `--max-tokens` keep the pass rate, and therefore make a 7,000-row
corpus affordable. Same 11 cases per arm, `max_attempts=1` per turn so the comparison is about
generation and not about repair: 8 tier-3 mechanism cases, the 2 impossible cases, and 1 revision.

| arm | calls | truncated replies | completion tokens | est. cost | geometry | printable | refusals |
|---|---|---|---|---|---|---|---|
| 16k | 20 | 11 | 256k | ~$0.11 | 3 checked (27.3% of 11) | 1/11 | 1 declined, 1 ignored |
| 65k | 13 | 1 | 295k | ~$0.13 | 7 checked (63.6% of 11) | 3/11 | 1 declined, 1 ignored |

**16k buys nothing.** It costs the same as 65k, because a reply cut off at 16,384 tokens is retried
up to `MAX_TRUNCATION_RETRIES` times at full length: 5 of the 11 cases truncated, 3 of them never
finished. And a truncated reply produces no measurement, so it cannot be scored at all — the arm
does not fail more, it *cannot be judged* on over half the mechanism cases. The checked denominator
falling from 7 to 3 is the honest summary.

**Mechanism geometry did not improve with the bigger budget**: 1 of 8 in each arm, and not the same
case. At n=8 that is noise, which is what the earlier runs said too. The 65k arm's higher geometry
count comes from the refusal and revision cases, not from the mechanisms.

**Refusals: 2 expected, 1 declined, 1 built anyway — in both arms.** This is the first run where a
decline was possible at all. `req-b9e1fd16c027` answered with prose naming the contradiction (a
captive rail with stops at both ends that must also come apart), emitted no code, and was scored
`declined`. Before the contract change this was 0 of 2 in every run, and the contract was the cause.

**A revision costs about 5% of a first turn.** Turn 2 came back in 0.8-1.2k tokens against 10-30k for
turn 1, because it is an edit to a program the teacher just wrote. That makes Line D cheap per row
even though it doubles the number of calls.

**Three harness defects this run exposed, all fixed before committing.**

1. *A housing to cover a 19 mm tube was sampled at 21 x 12 x 12 mm.* The teacher declined it, and was
   right: nothing 12 mm across contains a 19 mm tube. Sampling proportions did not know what the part
   was for. Fixed with a fit floor — a round target needs `anchor + 2 x 2 mm` in both cross-section
   dimensions — while flat targets (a 272 mm drawer front) still need it once.
2. *A living hinge asked to also come apart again.* One continuous piece that also separates is two
   parts; the constraint is now excluded for that mechanism, as "adhesive mounted" already was.
3. *Turn 2 was judged against turn 1's prompt.* A revision was checked against the size it had been
   asked to abandon. The answered turn is now the text its claims come from, and a revision the
   harness asked for is judged at 8% rather than the 0.6-1.6 gross-miss band, which had passed a
   158 mm part answering "about 133 mm across".

**Cost model for scaling.** At the observed ~$0.43 per million completion tokens and ~30k output
tokens per mechanism call, a 400-row corpus with repair is ~$8-12; 1,000 rows is ~$20-25. The token
budget is not the lever — reasoning tokens are (a 30-47k completion for ~800 tokens of code). Cutting
`--max-tokens` does not cut thinking, it only truncates it.

## Reading these numbers

n = 22, one seed, one temperature, and the provider does not reproduce a seeded answer exactly. The
distance between 18/22 and 22/22 is four cases, and runs 3 and 4 differ by one case on identical
inputs. Nothing smaller than a 40-case run should be read as a rate.

The mechanism tier is the number worth acting on, because it is the ceiling any student trained on
this corpus would inherit. Repair moved it from 1 of 8 to 4-5 of 8, which is a direction with a
noise band around it, not a rate.

Columns: `checked` is how many prompts stated a size the checker can test; `geometry` is a case that
executed and met every stated claim; `printable` is a case whose final part sliced clean. Geometry
and printability are deliberately separate, and a case can pass the first while failing the second.

## Reproducing

```bash
uv run python scripts/build_cases.py --count 200 --out data/cases/pilot.jsonl
uv run python scripts/curate_dataset.py --cases data/cases/pilot.jsonl \
  --results-dir results/pilot --endpoint http://bifrost.home.lab/v1 \
  --model opencode-go/deepseek-v4.1-flash --max-attempts 3 --max-workers 4 --max-tokens 65536
uv run python scripts/pilot_report.py --results-dir results/pilot
uv run python scripts/build_pilot_view.py --results-dir results/pilot
```
