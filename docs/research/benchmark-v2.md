# The second benchmark: what the first one could not measure

Run 1 measured a large, real gain on a bank that had a provenance defect: 175 of its 235 cases were
generated from a request sampler, frozen, and never curated. Nobody had checked that those requests
were answerable. Some were not — a housing smaller than the pot it had to cover, a part larger than a
bed the same sentence demanded it fit.

That defect does not invalidate the *comparison*. Both arms faced the same broken cases, the
statistics are paired, and the base model fails 206 of its 221 failures before prompt semantics can
matter (it passes a list to `Workplane`, or calls a method that does not exist). But it does
invalidate the *absolute* claims, and it caps what geometry can ever be measured: 44 of the 235 cases
have nothing to check a part against, so the end-to-end geometry rate could not exceed 79% for a
perfect oracle.

So the bank was rebuilt beside the old one rather than edited. `data/cases/eval-v2/` holds 363 cases
in five slices; `data/cases/eval*.jsonl` stays exactly as it was, so every number published earlier
remains traceable to the bank that produced it.

## What is in the bank

| slice | n | provenance | graded by |
| --- | ---: | --- | --- |
| `parametric` | 48 | hand-authored parametric specs | exact assertions (holes, axes, volume) |
| `open` | 12 | hand-authored natural requests | prompt checks |
| `sampled-template` | 171 | sampler at a seed nothing trains on, fixed sampler | prompt checks |
| `sampled-human` | 121 | the same requests, reworded, gated | prompt checks |
| `refusal` | 11 | requests the sampler marks impossible | refusal accuracy, reported separately |

Three rules were applied before a sampled case could enter the bank, all mechanical:

1. **A part that must span its target may not be smaller than it.** This was the actual bug: the
   sampler's full-specificity path respected the rule and its partial path did not, so every
   "about N mm across" enclosing part was drawn from 0.85x its target. Rebuilding at seed 910001
   produces zero contradictory cases in 245 samples, where the first bank had 21 in 235.
2. **A two-dimension target needs two dimensions of clearance.** A 52 x 41 mm housing cannot hold a
   90 x 60 mm board, whatever its longest side says. This rule was added after reading the reworded
   prompts by eye and finding one that still made the impossible request.
3. **Rewording must not change the request.** The reworder (`partcraft/reword.py`) refuses a rewrite
   that changes any quantity or unit, any stated size, or the material, mechanism, constraints or the
   enclosing verb. Of 1,922 candidate rewrites, **1,790 were rejected**; 132 survived, and two more
   were dropped for a relation the gate could not see until it was taught to.

The rejection rate is the number that matters: the model rewording prompts will happily paraphrase
"no supports" into "without support material", which sounds the same and is not the same string a
checker looks for. A rewording pipeline without a mechanical gate would have produced a bank of
prompts that are all slightly different requests.

## Why the template and human slices both exist

Every training prompt was rendered by one function. A model can learn that function's sentence order
and vocabulary, which would inflate any sampled bank that uses the same voice. The human slice is the
control: the same requests, different words. The gap between the two slices is the direct measure of
how much of the score is template adaptation.

It is 4.9 points in favour of the human voice — 48.0% versus 52.9% execution, and 75.4% versus 75.8%
geometry. The model is **not** memorising the template: it does slightly *better* on prompts it has
never seen the shape of. That is the opposite of the worry that motivated the slice.

Two caveats belong with that number. The parametric slice shows only 29.7% geometry on 48 exact
specifications, so the coarse prompt checks are much easier than exact assertions — 75% is not
"three quarters right". And the base arm executed one parametric case, so its 100% is one case.

| arm | slice | n | executes | geometry | print-ready |
| --- | --- | --- | --- | --- | --- |
| base-v2bank | parametric | 48 | 4.2% | 100.0% | 100.0% |
| base-v2bank | open | 12 | 8.3% | — | 100.0% |
| base-v2bank | sampled-template | 171 | 5.8% | 44.4% | 90.0% |
| base-v2bank | sampled-human | 121 | 2.5% | — | 50.0% |
| base-v2bank | refusal | 11 | 0.0% | — | — |
| sft-v2-v2bank | parametric | 48 | 77.1% | 29.7% | 100.0% |
| sft-v2-v2bank | open | 12 | 58.3% | — | 83.3% |
| sft-v2-v2bank | sampled-template | 171 | 48.0% | 75.4% | 72.0% |
| sft-v2-v2bank | sampled-human | 121 | 52.9% | 75.8% | 69.4% |
| sft-v2-v2bank | refusal | 11 | 54.5% | 80.0% | 40.0% |
| sft-dpo-v2bank | parametric | 48 | 85.4% | 31.7% | 100.0% |
| sft-dpo-v2bank | open | 12 | 83.3% | — | 77.8% |
| sft-dpo-v2bank | sampled-template | 171 | 42.7% | 68.4% | 72.2% |
| sft-dpo-v2bank | sampled-human | 121 | 52.1% | 80.6% | 77.4% |
| sft-dpo-v2bank | refusal | 11 | 54.5% | 80.0% | 60.0% |
| sft-v2-repair3 | parametric | 48 | 85.4% | 39.0% | 100.0% |
| sft-v2-repair3 | open | 12 | 83.3% | — | 80.0% |
| sft-v2-repair3 | sampled-template | 171 | 56.7% | 77.3% | 78.1% |
| sft-v2-repair3 | sampled-human | 121 | 56.2% | 86.1% | 76.1% |

## Pairwise results


Frozen bank: 352 cases. Every arm answers the same prompts under the same decoding settings; only the model differs.

| arm | executes | geometry (scored cases) | print-ready (scored cases) | unscored |
| --- | --- | --- | --- | --- |
| base-v2bank (baseline) | 4.5% (16/352) | 1.7% (6/347) | 3.7% (13/351) | 1 |
| sft-dpo-v2bank | 53.1% (187/352) | 26.2% (77/294) | 37.4% (120/321) | 31 |
| sft-v2-repair3 | 61.4% (216/352) | 36.5% (105/288) | 46.2% (150/325) | 27 |
| sft-v2-v2bank | 54.0% (190/352) | 28.6% (85/297) | 36.5% (118/323) | 29 |

## Failure shape

`code@stage` separates a reply that broke the output contract (`contract@contract`) from a program that called CadQuery wrongly (`contract_violation@execute`). Different causes, different fixes.

| failure (code@stage) | base-v2bank | sft-v2-v2bank | sft-dpo-v2bank | sft-v2-repair3 |
| --- | ---: | ---: | ---: | ---: |
| contract_violation@execute | 171 | 46 | 43 | 25 |
| api_hallucination@execute | 88 | 33 | 36 | 12 |
| invalid_solid@measure | 1 | 46 | 51 | 56 |
| kernel_exception@execute | 15 | 35 | 34 | 41 |
| contract_violation@contract | 57 | 2 | 1 | 1 |
| syntax_error@compile | 4 | 0 | 0 | 1 |

## Paired comparisons

## sft-v2-v2bank vs base-v2bank

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 4.5% | 54.0% | +49.4% | [+44.0%, +54.8%] | 180 | 6 | 0.0000 | 352 |
| geometry_pass | conditional | 50.0% | 100.0% | +50.0% | [+16.7%, +83.3%] | 3 | 0 | 0.2500 | 6 |
| print_ready | conditional | 90.0% | 80.0% | -10.0% | [-30.0%, +0.0%] | 0 | 1 | 1.0000 | 10 |
| e2e_geometry_pass | end-to-end | 2.0% | 28.7% | +26.7% | [+21.3%, +32.1%] | 82 | 3 | 0.0000 | 296 |
| e2e_print_ready | end-to-end | 4.0% | 36.6% | +32.6% | [+27.3%, +37.9%] | 110 | 5 | 0.0000 | 322 |

## sft-dpo-v2bank vs base-v2bank

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 4.5% | 53.1% | +48.6% | [+43.2%, +54.3%] | 177 | 6 | 0.0000 | 352 |
| geometry_pass | conditional | 66.7% | 100.0% | +33.3% | [+0.0%, +66.7%] | 2 | 0 | 0.5000 | 6 |
| print_ready | conditional | 90.0% | 80.0% | -10.0% | [-40.0%, +20.0%] | 1 | 2 | 1.0000 | 10 |
| e2e_geometry_pass | end-to-end | 2.0% | 26.3% | +24.2% | [+19.1%, +29.4%] | 73 | 2 | 0.0000 | 293 |
| e2e_print_ready | end-to-end | 4.1% | 37.5% | +33.4% | [+27.8%, +39.1%] | 113 | 6 | 0.0000 | 320 |

## sft-v2-repair3 vs base-v2bank

| metric | kind | baseline | candidate | delta | 95% CI | wins | losses | McNemar p | n |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| exec_ok | conditional | 4.5% | 61.4% | +56.8% | [+51.1%, +62.2%] | 206 | 6 | 0.0000 | 352 |
| geometry_pass | conditional | 50.0% | 100.0% | +50.0% | [+16.7%, +83.3%] | 3 | 0 | 0.2500 | 6 |
| print_ready | conditional | 88.9% | 100.0% | +11.1% | [+0.0%, +33.3%] | 1 | 0 | 1.0000 | 9 |
| e2e_geometry_pass | end-to-end | 2.1% | 36.6% | +34.5% | [+28.9%, +40.1%] | 102 | 3 | 0.0000 | 287 |
| e2e_print_ready | end-to-end | 4.0% | 46.3% | +42.3% | [+36.7%, +47.8%] | 142 | 5 | 0.0000 | 324 |

## Refusals

The refusal slice is the one place where the two models are identical: both refuse 6 of 11
impossible requests (54.5%) and neither refuses a single feasible one. The base model scores 0% on
refusals and shows a 10.5% "false refusal" rate, which is mostly not refusals at all — it is prose
answers to feasible requests, which the record cannot distinguish from a decline. The tuned model
learned the refusal format from 28 verified refusal rows; the base model never emits it.

| arm | refusal accuracy | false refusal rate | impossible | feasible |
| --- | --- | --- | --- | --- |
| base-v2bank | 0.0% | 10.5% | 11 | 352 |
| sft-v2-v2bank | 54.5% | 0.0% | 11 | 352 |
| sft-dpo-v2bank | 54.5% | 0.0% | 11 | 352 |

## What changed from the first report

* **The end-to-end numbers are lower and honest.** On the first bank, SFT+DPO scored 39.0% geometry
  and 40.0% print-ready over the cases that could be scored. The earlier 34.0% figure divided by all
  235 cases, so it counted 44 uncheckable cases and 6 impossible ones as wrong parts.
* **Repair now repairs, and pays.** +7.4 points of execution, +7.9 of geometry and +9.7 of
  print-readiness over single-shot SFT; 29 of 163 first-attempt failures fixed. The first report
  could not see any of this, because its loop stopped at `execution.ok`.
* **"Repair hurts printability" is withdrawn.** It was an artefact of a temperature that was recorded
  as 0.0 and sent as 0.2. Paired on the first bank: 80 vs 71, 29 wins / 38 losses, p = 0.328.
* **DPO is level with SFT, again.** On the second bank, 53.1% against 54.0% execution, 26.2% against
  28.6% geometry — inside the interval and in the wrong direction on every slice. 166 preference
  pairs have not bought what SFT had not.
* **Exact geometry is the open problem.** On 48 parametric specifications the tuned model executes
  77% and satisfies every assertion on 30%. Coarse prompt checks say 75%; exact checks say 30%. The
  next unit of work is there, not in more preference data.

## Limitations that the second bank does not fix

* **Semantic oddities remain.** The sampler pairs an object with a plausible action and a target from
  a shared pool, which yields requests like "a funnel that guides a 22 mm handlebar". No numeric rule
  can call that wrong, and a human reviewer would. The bank is coherent, not tasteful.
* **No reference programs for sampled cases.** They are graded against the dimensions their own text
  states, not against a verified build. That makes them a test of instruction-following, not of
  design quality.
* **One printer, one material set, no physical prints.**
* **Sixty parametric cases.** The exact-spec slice is where geometry really means geometry, and it is
  the smallest slice. That is the next place to invest.
