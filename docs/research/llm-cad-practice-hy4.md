# Research: How to properly make an LLM generate correct CAD programs

## Summary

The measured answer is not "a better prompt" but a pipeline: emit an executable parametric program (usually CadQuery), give the model grounded API/anti-pattern context, execute the program in a real kernel, feed exact errors and kernel measurements back through bounded retries, and — when training is possible — filter or reward using that same executor. The largest published gains come from verification-aware training and repair: e.g. invalid rate 7.60% → 0.60% with CD-GRPO plus execution-guided repair on a 1.5B model ([MDPI, *Buildings* 16(21), 4204](https://www.mdpi.com/2075-5309/16/21/4204)), and silent-failure rate 14.1% → 3.2% when agents must measure before claiming done ([Done Is Not Correct](https://arxiv.org/html/2611.10063)). Prompt/skill-file advice is widely repeated, but almost none of it has been isolated in a controlled experiment.

## What practitioners do (context engineering)

**Measured.** The best-documented system prompt is in Text2CAD-Bench: it hard-codes the output contract (`import cadquery as cq`, final `result`, no `show_object`, code-only), lists nonexistent methods and their replacements (no `.cone()` → `cq.Solid.makeCone`, no `.array()` → `.rarray`/`.polarArray`), warns that `.fillet()`/`.chamfer()` need a solid first, and embeds five worked examples. With this prompt plus up to three error-feedback retries, invalidity rates are still 68–92% on advanced (L3) parts; on simpler L1–L2 tasks, "geometric" descriptions give 5–10 percentage points lower invalid rate than construction-sequence descriptions, but that advantage shrinks or reverses at L3 ([Text2CAD-Bench](https://arxiv.org/html/2605.18430)). So prompt wording helps at low complexity and must change with geometric complexity.

CADDesigner ran a genuine ablation on context format with Claude-4-Sonnet over 200 DeepCAD models: Pass@1 was 0.46 with its Explicit Context Imperative Paradigm, 0.31 without return-type annotations, and 0.17 for ordinary CadQuery; final success was 100%, 90.5%, 79.5%, and 71.5% respectively. Removing structured (cause/location/fix) error messages raised average retries from 1.85 to 2.60 and cut success to 79.5% ([CADDesigner](https://arxiv.org/html/2508.01031v4)). That is direct evidence that *typed API context* and *typed errors*, not just "be an expert CAD programmer", affect first-try validity.

Clarifying the specification before coding also has a measured effect: ProCAD adds a clarifying agent that asks only when dimensions are missing or constraints conflict, and reports invalid ratio 4.8% → 0.9% and mean Chamfer distance −79.9% against frontier closed-source baselines ([ProCAD](https://arxiv.org/abs/2602.03045)).

**Folklore / unmeasured.** Practitioner skill files such as `cadquery-llm-skill` package a dense `SKILL.md`, selector cheatsheets, BRep-vs-CSG concept notes, anti-pattern lists, verified examples, local RST docs for grepping, and an Ollama `Modelfile`. The repo asserts that open models need ≥14B parameters to follow BRep constraints and otherwise revert to CSG/Boolean patterns, but publishes no validity benchmark ([jmwright/cadquery-llm-skill](https://github.com/jmwright/cadquery-llm-skill)). Similarly `llms-full.txt` (~103k tokens of kernel instructions, conventions, mistakes, and API reference) is a coherent context-engineering artifact, not an evaluated intervention ([Cadaclysm](https://cadaclysm.blitter.studio/docs/llm.html)). Open-source agents do the expected things — Chroma/RAG over the CadQuery PDF, `build()`-only output contract, no imports, separate plan/code/diagnose/regenerate prompts — without reporting ablations ([cad-generator prompts](https://deepwiki.com/justkeval/cad-generator/2.2-llm-integration-and-prompts), [RAG layer](https://deepwiki.com/justkeval/cad-generator/2.3-rag-layer)). CADSmith uses a curated 155-entry API KB plus 28 worked examples and a 25-pattern error KB, but its ablation only compares full pipeline vs zero-shot vs no-vision, so RAG's standalone contribution is unknown ([CADSmith](https://arxiv.org/html/2603.26512)).

## Verification and repair

The consistent practice is: isolated subprocess, timeout, export STEP, measure with the kernel, return the raw traceback on failure. Text2CAD-Bench uses a 60 s timeout, Python 3.10/CadQuery 2.4, and treats a sample as invalid only if all three retries fail — a reporting convention that can flatter the method ([Text2CAD-Bench](https://arxiv.org/html/2605.18430)).

Measured repair effects:

- CADSmith's inner error loop retries up to 3 times; its outer geometry loop up to 5 times, with a stronger VLM Judge given kernel measurements and three rendered views. Execution rate 95% → 100%, median IoU 0.8085 → 0.9629, mean Chamfer distance 28.37 → 0.74; 88/100 converged at iteration 0 ([CADSmith](https://arxiv.org/html/2603.26512)).
- In the execution-supervised study, iterative repair alone moved invalid rate 7.60% → 6.20% after SFT, but 4.60% → 0.60% after CD-GRPO — 20 of 23 remaining failures repaired, 15 on the second turn ([MDPI](https://www.mdpi.com/2075-5309/16/21/4204)). Repair works better *after* the model has been optimized for execution.
- CADCodeVerify's VLM-generated validation questions plus visual correction gave +5.0 percentage points success rate and −7.30% point-cloud distance on GPT-4 over the CADPrompt benchmark ([CADCodeVerify](https://arxiv.org/abs/2410.05340)).
- CAD-Judge's "compiler-as-a-review" re-samples from the prompt plus parse errors; its compiler-judge preference training reaches invalid rate 1.38% and mean CD 4.66 (×10³) on DeepCAD L3, versus 1.45%/6.54 for CAD-Coder ([CAD-Judge](https://arxiv.org/html/2508.04002)).

Crucially, "it ran" is not "it is correct." A 13-task, four-model study (n=156 per condition) found single-shot agents claimed completion on 98% of attempts but were silently wrong on 14.1%; an enforced measure-then-claim tool loop reduced silent failures to 3.2% (McNemar p<10⁻⁴) and raised claim precision from 64.1% to 96.0%. A single-variable ablation showed the *claim contract* (not merely extra feedback) caused most of the gain ([Done Is Not Correct](https://arxiv.org/html/2611.10063)). Other closed-loop systems route diagnosis to the specific stage — spec, plan, or instruction — rather than regenerating everything ([ReliCAD](https://arxiv.org/abs/2609.22325)); TraceCAD ranks candidate repairs by execution, export, and edit locality ([TraceCAD](https://arxiv.org/html/2608.03062v2)).

## Training and post-training

The strongest evidence is for verified-data SFT followed by a validator-shaped post-training stage. CAD-Coder first converts B-Reps to CadQuery candidates, executes them, and keeps the executable candidate with lowest Chamfer distance as the SFT target; GRPO then rewards executed geometry (piecewise CD reward, zero for non-executing code) plus a CoT/format reward. On Qwen2.5-7B-Instruct: SFT alone invalid rate 5.33% and mean CD 74.55; GRPO without SFT 5.33%/76.20; GRPO without CoT 4.95%/17.34; full pipeline 1.45%/6.54. An 8K verified subset beat a 70K set (1.45% vs 3.21% invalid; 6.54 vs 9.89 CD) ([CAD-Coder, NeurIPS 2025](https://papers.neurips.cc/paper_files/paper/2025/file/564a224e88f2490f3c1deaae877d37e3-Paper-Conference.pdf)). An independent journal version reports 100% valid syntax rate on 100 GenCAD-Code samples versus 94% for Qwen2.5-VL-72B, though that competitor had higher IoU than some baselines ([ASME JMD](https://asmedigitalcollection.asme.org/mechanicaldesign/article/148/7/071702/1231735/CAD-Coder-An-Open-Source-Vision-Language-Model-for)).

The *Buildings* study gives the cleanest stage-by-stage numbers on Qwen2.5-Coder-1.5B: SFT 7.60% IR; +iterative repair 6.20%; +CD-GRPO 4.60%; all three 0.60%. Execution-verified rejection-sampling fine-tuning (EV-RFT; Mock-CQ screen → OCCT execution → CLIP caption filter) added 8,600 verified samples (4.5% of training data) and cut invalid rate on a 60-prompt controlled out-of-distribution set from 38.33% to 5.00%, with only a marginal in-domain change ([MDPI](https://www.mdpi.com/2075-5309/16/21/4204)). CAD-Judge uses compiler-derived binary preferences (executable + CD below threshold as chosen, compile failure or high CD as rejected), an efficient alternative to VLM ranking ([CAD-Judge](https://arxiv.org/html/2508.04002)). RA-CAD and ReCAD likewise make executability part of the RL reward ([RA-CAD](https://arxiv.org/html/2608.05714v2), [ReCAD](https://arxiv.org/abs/2512.06328)); CADEvolve combines IoU reward with an invalid-generation penalty ([CADEvolve](https://arxiv.org/html/2602.16317)). Generic code work such as AP2O-Coder shows progressive preference pairs reduce compilation/runtime errors, but it is not CAD-specific evidence ([AP2O-Coder](https://arxiv.org/abs/2510.02393)).

## Evaluation

Geometric similarity alone is demonstrably insufficient. Text2CAD-Bench's domain-specific Text2CAD model reaches only 2% invalid rate on L3 but has CD 234 and IoU 0.04 — executable but geometrically wrong; the paper also documents survivorship bias when CD/IoU are computed only over executed samples ([Text2CAD-Bench](https://arxiv.org/html/2605.18430)). MUSE uses a funnel: code execution → watertight/manifold/self-intersection-free/overlap-free STEP checks → VLM rubric for functionality, manufacturability, assemblability. Best reported model: 77.36% sandbox success, 68.87% geometrically valid, 52.36% final score; manufacturability ~48.6% ([MUSE](https://arxiv.org/html/2605.28579v2)). CADTestBench instead generates 5,937 executable `CADTests` over 200 prompts, validates them with mutants, and scores requirement-level pass rate; it is reference-free, deterministic, and aligns with human judgment better than similarity metrics ([CADTestBench](https://arxiv.org/html/2605.07807v1)). The silent-failure benchmark adds kernel-exact dimensions, feature extents, bolt-circle positions, mass centre and volume, plus calibrated completion claims ([Done Is Not Correct](https://arxiv.org/html/2611.10063)).

Printability/manufacturability evidence is thinner. CADClamp scores wall thickness in line widths, overhang angle, bed stability, watertightness and spec assertions under a stated FDM process, then cross-checks with OrcaSlicer on five printers: 9,399/9,415 slices succeeded, and engine overhang failures coincide with slicer supports 98% of the time. One L-bracket executed and was watertight yet scored 0.176 for sub-perimeter walls and tip risk; a single repair turn fixed all 23 crashed samples in its reported runs ([CADClamp results](https://christiannhill.github.io/cadclamp/results.html), [method](https://github.com/ChristianNHill/cadclamp)). A separate additive-manufacturing study (three reference parts, n=1 per tool–prompt condition) found tools did not reliably preserve engineering constraints and produced no functional print-in-place hinge ([Rapid Prototyping Journal](https://doi.org/10.1177/14644207261487416)); FDM-Bench evaluates FDM *knowledge Q&A*, not CAD programs ([FDM-Bench](https://arxiv.org/html/2412.09819)).

## Failure modes

- **CSG vs BRep and selector misuse.** Practitioners report models defaulting to Boolean/CSG thinking, misusing selectors, building in global coordinates, and preferring `.union()`/`.cut()` over workplane operations ([cadquery-llm-skill](https://github.com/jmwright/cadquery-llm-skill)); this is a practitioner claim, not a controlled measurement. Face-selection ambiguity in command-sequence representations is documented ([Pointer-CAD](https://arxiv.org/pdf/2603.04337v1.pdf)), and the topological-naming/selection hazards are reasoned rather than experimentally ranked ([HackerNoon](https://hackernoon.com/how-cad-software-thinks-b-rep-csg-nurbs-and-their-role-in-ai-generated-designs)).
- **Advanced operations.** Sweep, loft, shell and twist extrude drive invalid rates from ~15% at L1 to 68–93% at L3 under strong prompting plus retries ([Text2CAD-Bench](https://arxiv.org/html/2605.18430)).
- **Plausible-but-wrong geometry.** In CIT-CAD, a part missing a side through-hole scored IoU 90.41% but constraint score 10% ([CIT-CAD](https://arxiv.org/pdf/2609.07434)). CADSmith's quadcopter frame passed its Judge and IoU 0.985 while hiding gaps at arm–hub joints ([CADSmith](https://arxiv.org/html/2603.26512)). Silent failures concentrate in internal features: counterbore depth/face, blind vs through holes, wrong axial extents ([Done Is Not Correct](https://arxiv.org/html/2611.10063)).
- **API hallucination.** CADClamp attributes 35% of Rhino errors and 39% of Fusion errors to nonexistent API calls, and weaker models invent calls far more often ([CADClamp results](https://christiannhill.github.io/cadclamp/results.html)).

## What is NOT known

No study isolates a CadQuery "skill file" or API cheatsheet against an otherwise identical baseline; the strongest nearby evidence is CADDesigner's type-annotation ablation, which is confounded with a different DSL. CADSmith's RAG contribution and the ≥14B small-model threshold are unmeasured folklore. Results are not comparable across benchmarks: different kernels (OCCT, build123d, PythonOCC), languages (CadQuery, DeepCAD DSL, FreeCAD, Rhino), retries, and whether invalid samples are imputed or dropped (see survivorship caveat in [Text2CAD-Bench](https://arxiv.org/html/2605.18430); the *Buildings* authors explicitly decline cross-method comparisons, [MDPI](https://www.mdpi.com/2075-5309/16/21/4204)). Most repair numbers come from single runs or 60–500 prompts, with no seed variance; MUSE and silent-failure results depend partly on VLM judges whose own error rates are only spot-audited ([MUSE](https://arxiv.org/html/2605.28579v2), [Done Is Not Correct](https://arxiv.org/html/2611.10063)). Real-print validation is essentially absent: the printability studies use one specimen per condition and deterministic DfM proxies rather than replicated physical tests ([Rapid Prototyping Journal](https://doi.org/10.1177/14644207261487416), [CADClamp](https://github.com/ChristianNHill/cadclamp)). Finally, there is no published cost-optimal retry budget, no consensus definition of "correct CAD program" across feature-history/editability vs final geometry, and little evidence about prompt-only (no fine-tuning) performance of small open models on advanced features.

```acceptance-report
{
  "criteriaSatisfied": [
    {
      "id": "criterion-1",
      "status": "satisfied",
      "evidence": "Wrote a ~1,700-word sourced brief with all six requested sections to the authoritative path; every finding has an inline URL returned by trawl search, and folklore is explicitly separated from measured claims."
    }
  ],
  "changedFiles": [
    "docs/research/llm-cad-practice-hy4.md"
  ],
  "testsAddedOrUpdated": [],
  "commandsRun": [],
  "validationOutput": [
    "All five research angles covered by at least one search pass; 20+ primary source URLs inspected or returned by search."
  ],
  "residualRisks": [
    "Several cited papers are preprints with 2026 identifiers and several leaderboards are self-published; their numbers are reported as claimed by those sources, not independently reproduced.",
    "No controlled measurement exists for skill-file/cheatsheet context engineering, so that claim is labelled folklore per the brief's requirement."
  ],
  "noStagedFiles": true,
  "diffSummary": "New external-research markdown brief; no project code or design discussion.",
  "reviewFindings": [
    "no blockers"
  ],
  "manualNotes": "No project-specific content was included, as instructed."
}
```
