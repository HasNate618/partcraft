Claim labels used in this brief: **[FACT]** = stated in a paper, model card, or dataset card
and cited below; **[CLAIM]** = author or vendor assertion without independent reproduction;
**[INF]** = this brief's reasoning. Written 2026-11-28 against the sources in the appendix.

# How 3D / CAD code-generating models were actually trained — and on exactly what data

Survey compiled 2026-11-28. Read-only research: no GPU, no model inference, no API calls to
models. All evidence is from Hugging Face model/dataset cards and APIs, arXiv full texts,
GitHub READMEs, and one vendor technical report PDF. Nothing under
`/home/nate/Projects/PartCraft` was modified.

**Purpose.** Judge whether *PartCraft*'s recipe — Qwen3.5-4B + BF16 LoRA r=32 SFT on 3–10k
kernel-verified examples, vision tower loaded and frozen — is behind the state of the art or in
line with it.

**Evidence tags used throughout.** Every factual sentence carries one of:

- **[FACT]** documented, with a citation (paper section, model card, or file in the repo).
- **[CLAIM]** a vendor or author assertion that is not independently checkable from what they
  released (e.g. a headline number on a 100-sample eval, an unstated filtering step).
- **[INF]** my own inference, clearly mine.

---

## 0. Two corrections to the premises in the brief, up front

These matter because they change what the comparison is.

### 0.1 `ccore/Qwen3.5-4B-3D-Coder` is not a CAD model at all

**[FACT]** The model is a **Three.js scene generator**. Its card describes "an early preview of a
4B model … with a particular focus on creating interactive 3D scenes with Three.js"
(<https://huggingface.co/ccore/Qwen3.5-4B-3D-Coder>). Its training data
(`ccore/ThreeJS-3D-Scenes`) is prompt → thinking trace → complete HTML/JavaScript using the
Three.js ES module from a CDN. There is no CAD kernel, no CadQuery, no B-rep, no STEP, no solid,
and no geometric verification anywhere in the pipeline.

**[FACT]** Its vision support is an *inference-time accessory*: the card says the GGUF builds can
accept images "when loaded with the original Qwen3.5-4B vision encoder/projector", and the
projector file is documented as "the unmodified BF16 projector from lmstudio-community/Qwen3.5-4B-GGUF".
So: **the vision tower was not trained at all** for this model, and the vision capability is
inherited wholesale from base Qwen3.5-4B.

Consequence: it is a **data-scale reference point** (a 4B model, ~4k examples, one epoch, no
verification, and the most-downloaded "3D coder" on the Hub at 675k downloads / 1,196 likes as
of the API snapshot) — but it is **not a CAD competitor** and must not be cited as evidence about
CAD training.

### 0.2 The CAD-Coder corpus is 163k, not ~250k

**[FACT]** CAD-Coder (Doris et al., arXiv:2505.14646) releases **GenCAD-Code: 163,671 CadQuery
scripts, each matched with five rendered isometric images**, split 147,289 train / 7,355 test /
9,027 validation (paper §3.1; dataset card
<https://huggingface.co/datasets/CADCODER/GenCAD-Code> reports train=147,289, test=7,355,
validation=8,204). The GitHub README repeats "163k image-CadQuery Python script pairs".

**[FACT]** There is a *second, unrelated* paper also called "CAD-Coder" (Guan et al.,
arXiv:2505.19713, text-to-CAD with chain-of-thought and geometric reward) whose corpus is
**110k text–CadQuery–3D triplets plus 1.5k CoT samples**, and whose *SFT stage uses only 8k of
those*. Two different papers named CAD-Coder is itself a source of the confusion.

**[INF]** Neither figure is ~250k. If a number near 250k is in circulation it is probably
163k (GenCAD-Code scripts) plus some multiple of images, or DeepCAD's 178k, or CAD-Recode's ~1M
rounded oddly. Any claim citing "the 250k CAD-Coder corpus" should be retired.

---

## (a) Comparison table

Two tables: **A** = training recipe; **B** = data, verification, and results. Both are dense;
per-model prose with URLs is in section (b).

### Table A — base model, adaptation, objective, compute

| Model | Base | Adaptation | Rank | Objective | Max seq | Epochs / schedule | Hardware & time |
|---|---|---|---|---|---|---|---|
| **ccore/Qwen3.5-4B-3D-Coder** | Qwen3.5-4B | **predominantly full FT**; short QLoRA stage (NF4, r=16, α=32) merged in | r=16 (LoRA stage only) | SFT (next-token CE). No RL. | 71,229 observed max | Cp1: 3 ep; Cp2–4: 1 ep each; Cp5 LoRA: 1 ep / 178 ex / 89 upd; final run Cp6–8: 3,912 of 3,933 ex, 1,956 updates | 1× RTX PRO 6000 Blackwell 96 GiB (Colab); L4 for LoRA stage; **≈59 h 10 min full FT + 45 min 20 s LoRA** |
| **CAD-Coder (Doris et al.)** | LLaVA-1.5 (CLIP-ViT-L-336 + Vicuna-13B-v1.5, 2-layer MLP) | **full FT of LLM + projector; vision encoder frozen** | — | SFT (autoregressive likelihood), 2 stages | 4096 | 1 ep per stage | 4× H100; Stage 1 4.5 h, Stage 2 5.7 h |
| **CAD-Coder variants** | Qwen2.5-Coder-14B-Instruct as LLM | same | — | SFT | 4096 | 1 ep | 8× H100, 3.31 h |
| **CAD-Coder (Guan et al.)** | Qwen2.5-7B-Instruct | **full FT**, DeepSpeed ZeRO-2 | — | SFT → CoT cold-start → **GRPO** | not stated | SFT 3 ep (bs 64, lr 1e-5); CoT 2 ep; GRPO 1 ep (bs 384, k=8, β=0.001) | 8× A800 80 GB; **SFT 7 h, GRPO 146 h** |
| **Text2CAD** | none — BERT-base encoder + 8-block transformer decoder, from scratch | from scratch (not an LLM) | — | SFT, teacher forcing, CE over quantized sketch-extrude tokens | 512 word / 272 CAD tokens | **160 epochs** | 1× A100-80 GB, **2 days** |
| **CAD-Llama** | LLaMA3-8B | **full FT** for SPCC-adaptive pretraining; **LoRA r=256, α=128** for instruction tuning | r=256 | SFT (autoregressive LM) then instruction tuning | 2048 pretrain / 4096 IT | not stated | 4× A100; pretrain 38 GPU-h, IT 12 GPU-h (+70M / 6M GPT-4o tokens for annotation) |
| **CadVLM** | T5-family encoder-decoder + ViT-MAE | fine-tune; ViT-MAE first adapted on SketchGraphs (1 ep image reconstruction, 75% masking) | — | LM loss + image decoding loss + image-text contrastive | not stated | 30 epochs, Adam, lr 3e-4, bs 32 | 8× A100, **30–40 h** |
| **CAD-Assistant** | GPT-4o (proprietary) | **none — training-free agent** | — | no training; ReAct-style tool loop over FreeCAD Python API | — | — | inference only |
| **BlenderLLM** | Qwen2.5-Coder-7B-Instruct | **full parameter FT** | — | SFT → iterative self-improvement (4 rounds, 2k self-generated samples/round, Cascade Filter) | not stated | 1 ep per round, bs 1, grad accum 2, lr 1e-5 | 4× A800 80 GB, **~21 min per SFT round** |
| **CAD-Recode** | Qwen2-1.5B + single linear point-cloud projector | **full FT** | — | SFT (NLL) + test-time sampling (10 candidates, min-Chamfer) | 768 (PLLM raises to 1200) | 100k iterations | 1× H100, bs 18, **~12 h** |
| **cadrille** | Qwen2-VL-2B + linear point projector | **full FT** | — | SFT → **DPO** and **Dr. CPPO (GRPO variant + PPO)** | not stated | SFT 120k steps; DPO 2×10 ep; RL 1 ep equivalents | SFT 1× H100; **RL 8× H100** |
| **CADFusion** | LLaMA-3-8B-Instruct | **LoRA r=32, α=32** | **r=32** | alternating **SFT (40 ep)** and **DPO** on visual preferences (5 ep/round) | 1024 | 40 ep SL; 5 ep VF per iteration | not stated |
| **PLLM** | CAD-Recode (Qwen2-1.5B-based) | **LoRA r=8, α=32, dropout 0.1, layers 4–8 only** | **r=8** | self-training: sample → execute → select → augment → SFT | 1200 | 4 epochs per iteration, 6 iterations | 4× L40S 48 GB; ~25 h/iter (12 h sampling, 10 h execute+select, 2 h LoRA) |
| **yuvit-batra/qwen2.5-coder-7b-cadquery** | Qwen2.5-Coder-7B-Instruct | **LoRA r=16, 16 layers**, fused to 4-bit MLX | **r=16** | SFT (`mlx-lm`) | not stated | not stated | Apple M4 Max (single workstation) |
| **mc9901708/CadQuery-Qwen3.5-4B-LoRA** | **Qwen3.5-4B-Base** | **QLoRA 4-bit NF4, r=96, α=192, 127.4M params = 2.94%** | **r=96** | SFT, prompt tokens masked, sign-tokens weighted 1.5× | 1100 | 2,985 steps, bs 4×2, lr 1e-4 cosine, 125 warmup | **1× RTX 4090 24 GB** (vast.ai) |
| **ricemonster/Text-to-CadQuery-\*** | Qwen2.5-Instruct 0.5B/1.5B/3B/7B | **full parameter SFT** | — | SFT | not stated | not stated | not stated |

### Table B — data, verification, results, reproducibility

| Model | Train set size | Provenance | Executable-verified fraction & check | Vision trained? | Reported metric(s) + protocol | Checkpoint reproducible? |
|---|---|---|---|---|---|---|
| **ccore 3D-Coder** | **3,933** train / 213 val | Synthetic, generated by **MiniMax M3.1 Flash**; 41 domains, complexity 1–10 | **None stated.** Corpus kept "complete, without truncation"; the report describes no execution filter and no rejection sampling. **[CLAIM]** the doc's only quality gate is visual/functional assessment at eval time. | **No** — frozen; vision support is base Qwen3.5-4B's projector reused verbatim | 8 dev prompts × 8 checkpoints, up to 5 attempts each, ≤3 permitted local syntax repairs; **18 calls to accept 8 cases**; 6 of 8 outputs original code. Authors call it "exploratory … not a uniform first-attempt success benchmark" **[CLAIM]** | Weights (FP16 + GGUF) and dataset public; **data-generation pipeline withheld** ("remains separate from the public release") |
| **CAD-Coder (Doris et al.)** | **147,289** (val 9,027 / test 7,355) | Derived **programmatically from GenCAD**, itself derived from **DeepCAD**, itself a subset of **ABC** (synthetic CAD, not human sketches). Image–code pairs. | **100% by construction**: scripts are emitted by a converter from DeepCAD's 4-command DSL (Sketch Line / Arc / Circle / Extrude), so they are valid CadQuery before pairing. Filter removed **<0.1%** for >4096 tokens. **No kernel-validity or part-level check.** | **No** — "With the vision encoder weights frozen" (paper §3.2.1) | **VSR 100%**, **IOU_best** (scale-normalized by radius of gyration, principal-axis alignment, best of 4 rotations) — **on 100 samples of the test set only** | Yes: `CADCODER/CAD-Coder` (626 dl, **no license tag**); mirror `gudo7208/CAD-Coder` (888 dl, apache-2.0); dataset `CADCODER/GenCAD-Code` (1,451 dl) |
| **CAD-Coder (Guan et al.)** | **8,000** used for SFT (of **110,000** available) + **1,500** CoT | 110k text–CadQuery–3D triplets from an automated pipeline, graded by CD: 8k "high" (<1e-4), 70k "medium" (<1e-3), 32k "hard". CoT samples written by **DeepSeek-V3** on hard cases, filtered by executability + CD, then manually refined. | **100%**: each SFT target "verified for executability and filtered by geometric correctness" — executed in CadQuery, CD computed against target mesh | n/a (text only) | CD, IoU, IR on DeepCAD (Guan's own protocol); beats Text2CAD and zero-shot GPT-4o/Claude-3.7/Qwen2.5-72B **[CLAIM]** | Code released (Verl-based); checkpoint release not confirmed in the paper |
| **Text2CAD** | **~150k** models → **~600k** prompt–sequence pairs (train); ~32k test/val | DeepCAD (178k models, sketch-extrude only) annotated by **LLaVA-NeXT** (shape descriptions from multi-view renders) + **Mixtral-50B** (4 prompt levels L0–L3) | **Not applicable / not used.** Output is a quantized token sequence, not code; nothing is executed during training. Invalidity Ratio is *measured*, not filtered. | n/a (VLM used only to *write* annotations) | F1 on primitives/extrusions (Hungarian matching) + Chamfer Distance + Invalidity Ratio, **only on L3 expert prompts**; GPT-4V verdicts on 1,000 samples/level; user study with 5 designers, 100 examples/level | Annotations released; model weights and training code were "will be publicly available" **[CLAIM]** |
| **CAD-Llama** | DeepCAD de-duplicated to **~100k** models for adaptive pretraining + **48k** instruction entries (12k × 4 tasks) | DeepCAD 178k, annotated hierarchically by **GPT-4o** (70M tokens) into "Structured Parametric CAD Code" (SPCC) | Not applicable to code; success ratio SR is a *metric*, not a filter. Reported SR 99.90 on unconditional generation | n/a | COV, MMD, JSD, SR, Novel; text-to-CAD: ACC_cmd, ACC_param, SR, MCD; captioning BLEU/ROUGE | Code + SPCC pipeline described; **checkpoint availability unclear** |
| **CadVLM** | **626,236** train sketches (val 22,031 / test 21,979) | SketchGraphs (Onshape), filtered to arc/circle/line sketches and de-duplicated | n/a — 2D sketches, not code; nothing executed | **Yes** — ViT-MAE adapted on CAD sketch images (1 epoch reconstruction, 75% masking) | Entity Accuracy, Sketch Accuracy, CAD-F1 (new metrics introduced here) | Benchmarks on SketchGraphs; weights unclear |
| **CAD-Assistant** | **0** | — | n/a — no training | n/a | Outperforms VLLM baselines and task-specific supervised methods on 2D/3D CAD QA, autoconstraining, sketch parameterization, **zero-shot** **[CLAIM]** | Code public (`dimitrismallis/CAD-Assistant`); it is a harness, not weights |
| **BlenderLLM** | **8k** (BlendNet); BlendNet-Human + BlendNet-GPT; from ~50k Self-Instruct-expanded instructions seeded by **135 hand-written** ones | bpy scripts executed in Blender; 4 rendered views; a **Verification Module** checks image↔instruction alignment | **Partially** — every script is executed to render, and an MLLM `(Coarse Filter = fine-tuned Qwen2-VL-7B; Fine Filter = GPT-4o)` judges alignment. **Geometric/kernel validity is not the gate** | No (VLM used as a *judge*, not trained) | CADBench: MLLM-as-judge across dimensions + Syntax Error Rate; blends Sim and Wild subsets | Yes: `FreedomIntelligence/BlenderLLM` (194 dl, 62 likes, apache-2.0). Note: HF card tags base as `Qwen2.5-7B-Instruct`, paper says `Qwen2.5-Coder-7B-Instruct` — inconsistent |
| **CAD-Recode** | **~1,000,000** procedurally generated CadQuery scripts | Synthetic generator (sketch profile generator + CAD model generator, heuristics + randomized params) | **100%**: each script must execute without error (φ_syn) **and** pass `BRepCheck_Analyzer` from PythonOCC (φ_cad); **invalid models excluded**; duplicate detection applied | n/a (point cloud → single linear layer) | CD (mean+median, 8192 pts), IoU, IR, on DeepCAD (8,046), Fusion360 (1,725), real CC3D (2,973). IR <1% | Yes: `filapro/cad-recode` (69 dl), `filapro/cad-recode-v1.5` (1,391 dl), **CC-BY-NC-4.0**. Dataset `filapro/cad-recode` (30,705 dl) is public as `train/batch_XX/*.py` |
| **cadrille** | SFT on **~1M** (CAD-Recode) + ~160k (Text2CAD DeepCAD); RL on **6,900** Fusion360 + DeepCAD-without-sequences | RL uses "annotation-free" handcrafted data — **no ground-truth code needed**, only meshes | **100%** for SFT corpus (inherits CAD-Recode's kernel filter). **RL reward includes an explicit invalidity term: −10 if the program does not execute/produce a valid solid** | **Vague.** "Images are processed with an original visual encoder"; whether it is frozen is not stated. Only the point-cloud projection layer is explicitly called trainable | CD, IoU, IR over 10 benchmarks / 4 datasets incl. real-world CC3D. RL drives image-based IR from **7.7 → 0.1** and CD 0.81 → 0.57; 1 sample beats CAD-Recode with 10 test-time samples | Code at `github.com/col14m/cadrille` (HTTP 200); **HF checkpoint not found** (`col14m/cadrille` returns 401) |
| **CADFusion** | **20k** text→parametric-sequence pairs (SL); **~1,500 preference pairs per VF iteration** (1,000 prompts × 5 samples, invalid/low-quality filtered) | DeepCAD sequences verbatim (DeepCAD-only, sketch-extrude); captions from an LVM then **refined by human annotators** | Preference pairs are "filtered for invalid or low-quality samples" — invalid generations become *negatives*, not deletions | n/a | F1 (sketch/extrusion), CD, COV, MMD, JSD, IR, LVM score, human Avg. Rank | Not stated |
| **PLLM** | **71,784** executable programs from 75,000 ABC shapes | **ABC** (unlabeled shapes) — no ground-truth code at all; supervision comes from the model's own samples filtered by execution + geometric fidelity | Sample → execute in CadQuery → compare geometry to input shape → keep high-fidelity → augment (expand/shorten programs) → LoRA SFT, ×6 iterations | n/a | CD, IoU, Program Length Distance across iterations; beats (best sample, execution) and (best sample, input shape) baselines | Not found |
| **yuvit-batra cadquery 7B** | **12,477** pairs | 8,468 synthetic across **22 parametric part families** + 4,000 DeepCAD→Text2CAD→CadQuery re-validated + 9 GitHub examples | **All synthetic samples "executed in a sandbox and verified to produce a valid single solid with a bounding box matching its description"**; Text2CAD portion re-validated | n/a | Execution-based: *executes* 28%→**80%**; *valid single solid* 24%→**80%**; *bbox accuracy* 33%→45%; novel prompts 64%→73% executes, 48%→67% valid. **n=25 test / n=33 novel** | Yes — 4-bit MLX + GGUF; **CC-BY-NC-SA-4.0** because of Text2CAD lineage |
| **mc9901708 CadQuery-Qwen3.5-4B-LoRA** | **7,956** train / **1,000** eval | Synthetic CadQuery from **414 Python generators** (families 1f–8f features); descriptions written and re-verified by **DeepSeek** against an AST the code never exposes; **positional audit executed every target** | **100% executed**; positional audit found **3,969 of 6,110 checkable batch-1 items defective** (~65%) and 2,891 uncheckable; batch 2 rebuilt code with `workplane(centerOption="CenterOfBoundBox")` | n/a (text) | **Geometric, not textual**: execute both, symmetric volume difference ≤1% = correct. Pass@1 on 1,000 held-out: base **8.3%** → adapter **91.7%**; data-cleaned **95.0%**; unseen code structures **83.6%** (90.6% cleaned). All 83 failures individually attributed; only 8 genuine model errors | Adapter on HF (55 dl, apache-2.0) + full notebook/analysis on GitHub |
| **ricemonster Text-to-CadQuery** | **158,276** train / 8,744 val / 8,744 test (175,764 total) | Text2CAD annotations paired with "deterministic CadQuery programs" | **[CLAIM] "deterministic"** — no per-item kernel-verification statement in the card | n/a | No metrics published | Yes — 4 sizes, 0.5B–7B (~223 dl each) |

---

## (b) One section per model, with URLs

### 1. `ccore/Qwen3.5-4B-3D-Coder` — Three.js, not CAD

- Model: <https://huggingface.co/ccore/Qwen3.5-4B-3D-Coder>
- Dataset: <https://huggingface.co/datasets/ccore/ThreeJS-3D-Scenes>
- Technical report PDF: [`Qwen3.5-4B-3D-Coder_Technical_Report.pdf`](https://huggingface.co/ccore/Qwen3.5-4B-3D-Coder/blob/main/Qwen3.5-4B-3D-Coder_Technical_Report.pdf)

**Answering the brief's question directly.** Base model **Qwen/Qwen3.5-4B**. It is **not an
adapter** — the report's §4.1 is explicit: "Full fine-tuning here means updating the language
parameters while keeping the visual encoder frozen. Checkpoints 1–4 resulted from this training."
A **QLoRA stage** (NF4, double quantisation, **r=16, α=32**, dropout 0, constant 5e-5, microbatch
1 × accum 2, 178 examples, 89 updates) produced Checkpoint 5, whose adapter was **merged** into
FP16 weights before full fine-tuning resumed to produce Checkpoints 6–8. So the released model is
a full fine-tune **containing** a merged LoRA delta, not a LoRA.

**Dataset.** `ccore/ThreeJS-3D-Scenes`: **4,146 examples** (3,933 train / 213 val), MIT licence,
41 annotated domains, complexity levels 1–10, fields `id/title/level/domain/voxel/messages` with a
`reasoning_content` thinking trace. Generated with **MiniMax M3.1 Flash**. Card text: "The scene
code and thinking traces were generated with MiniMax M3.1 Flash." Expanded through three versions:
797 → 2,128 → 4,146 examples.

**Filtering / verification.** There is none at the data level. The report says training examples
"were kept complete, without truncation" and describes no executability filter or rejection
sampling. **[INF]** This is a pure distillation corpus: the only quality signal is the teacher's
own competence plus manual inspection.

**[CLAIM]** The report explicitly flags its own evaluation as non-benchmark: "The evaluation covers
eight prompts used during development and different stopping rules for the reference and
checkpoints. Its results are exploratory." Headline: Checkpoint 8 met acceptance criteria on all 8
cases after **18 calls**; 6 outputs unmodified, 2 minimally repaired; **8 of the 18 calls were
aborted by reasoning loops before emitting HTML**.

**Epochs / context / GPU-hours.** Final run processed 3,912 of 3,933 examples — **≈1 epoch** —
1,956 updates, 112.9M input tokens and 112.4M supervised targets. Longest observed sequence
**71,229 tokens**; eval used 65,536 context. **≈59 h 10 min** full FT + **45 min 20 s** LoRA on
1× RTX PRO 6000 Blackwell (96 GiB) via Colab, with optimiser-state offload to ~190 GB RAM.

**Vision.** Frozen, and not even part of the training corpus — the optional image input uses
base Qwen3.5-4B's unmodified BF16 projector. **[FACT]**

**Reproducible?** Weights (FP16 4 shards, Q4_K_M, Q8_0) and dataset are public. The
**data-generation and curation pipeline is explicitly withheld**: "The data-generation and curation
pipeline remains separate from the public release." So the *model* is reproducible by training on
the released data; the *corpus* is not reproducible from scratch.

**Why it matters for us.** This is the strongest available counter-example to "you need 100k
examples": ~3.9k distilled examples, ~1 epoch, one 96 GiB GPU, ~60 GPU-hours, and it is the
most-downloaded 3D-code model on the Hub. It also has **zero verification**, which is precisely
the axis on which PartCraft differs — and, per §1's own limitations section, the author's own
recommended next step is "repeat the entire specialisation with LoRA from the base model, varying
rank and context length", i.e. exactly PartCraft's configuration.

### 2. CAD-Coder (Doris et al.) — image → CadQuery, 163k derived pairs

- Paper: <https://arxiv.org/abs/2505.14646>
- Code: <https://github.com/anniedoris/CAD-Coder>
- Model: <https://huggingface.co/CADCODER/CAD-Coder>
- Dataset: <https://huggingface.co/datasets/CADCODER/GenCAD-Code> · <https://github.com/anniedoris/GenCAD-Code>

Architecture is **LLaVA-1.5-type**: CLIP-ViT-L-336px vision encoder + 2-layer MLP projector +
Vicuna-13B-v1.5. Two stages: (1) projector alignment on the LLaVA pretrain set (4.5 h, 4×H100,
lr 1e-3, bs 256); (2) end-to-end SFT where "the trainable parameters … are both the two-layer MLP
weights as well as all of the LLM's weights" with **the vision encoder weights frozen** (5.7 h,
4×H100, lr 2e-5, bs 128, 1 epoch, max_model_length 4096).

**The data is derived, not collected.** DeepCAD → GenCAD (adds renders) → GenCAD-Code (converts
each DeepCAD DSL command to CadQuery). DeepCAD's representation is only Sketch Line, Sketch Arc,
Sketch Circle, Extrude. **[FACT]** Filtering: "We filtered out training samples (less than 0.1% of
the original training dataset) that would cause the total number of tokens … to be greater than
4096." **That is the only filter.** No kernel validation, no part-level correctness check — it did
not need one, because the targets were machine-converted.

Prompt is a **single constant string**, no variation: "Generate the CadQuery code needed to create
the CAD for the provided image. Just the code, no other words." Authors note "We leave variation of
the text prompt as future work."

Results: **VSR 100%**, best IOU_best, beating GPT-4.5 and Qwen2.5-VL-72B — **[CLAIM]** on **100
samples** from the test set. Evaluation protocol: normalize scale by radius of gyration, align
principal axes of inertia, try all 4 valid rotations, take best IOU; IOU is only computed over
scripts that execute. This is a better protocol than Chamfer-with-bbox-normalization, and worth
copying.

**Honest negatives worth noting.** (i) Fillet prompting fails completely — no fillet in the data.
(ii) A Qwen2.5-Coder-14B variant lost its pretrained CadQuery knowledge and produced invalid
`.edges()` usage; halving the LR fixed filleting but lowered IOU. (iii) Real-photo generalization
is demonstrated on **five 3D-printed objects**. So: 100% VSR is real but is VSR on a distribution
the model was trained on, by construction, with a 4-command vocabulary.

### 3. Text2CAD — text → parametric sequence, not code

- Paper: <https://arxiv.org/abs/2409.17106>
- Project page as cited in the paper, <https://sadilkhan.github.io/text2cad-project/>, **now returns 404**. Annotations are live on the Hub (`SadilKhan/Text2CAD`), which is what downstream work actually uses.

**Not an LLM.** A BERT-base text encoder + 8-block transformer decoder with layer-wise
cross-attention, trained from scratch, emitting **quantized sketch-extrude tokens** (8-bit
coordinate quantisation, 256 classes/token), 272 CAD tokens, 512 word tokens, teacher forcing,
160 epochs, lr 1e-3 AdamW, dropout 0.1, **1× A100-80GB for 2 days**.

Data: DeepCAD (~150k train sequences, ~8k test/val) annotated into 4 prompt levels by
**LLaVA-NeXT** (shape descriptions from multi-view renders, 1×A100-40GB) + **Mixtral-50B**
(multi-level natural-language instructions, 4×A100-80GB), yielding **~600k training prompt–sequence
pairs** and ~32k test/val. Note the ancestor: DeepCAD ⊂ ABC. Everything downstream that says
"DeepCAD" is ABC-derived synthetic CAD, not human-drawn parts.

Eval: F1 over primitives and extrusions via Hungarian matching (L3 prompts only), Chamfer Distance,
**Invalidity Ratio**, plus GPT-4V verdicts on 1,000 samples per level and a 5-designer user study on
100 per level. Baselines are DeepCAD and Text2CAD-without-adaptive-layer — there is no LLM baseline
because none existed for this representation.

**What it explicitly does not cover** (paper §Limitations, verbatim in substance):
- LLaVA-NeXT is sensitive to perspective distortion, degrading the annotations.
- No standardized benchmark existed for text-to-CAD, so its own metrics are ad hoc.
- **DeepCAD is imbalanced, "predominantly featuring rectangular and cylindrical shapes"** — this
  limits robustness to complex shapes.
- Only sketch-and-extrude: no fillets, chamfers, revolves, sweeps, lofts, no freeform surfaces.
- It is not code: output requires post-processing to reach a CAD kernel, and it cannot express
  variable reuse or modularity.

**[INF]** Text2CAD is the origin of the 600k-style corpus numbers that make CAD training look
100× larger than it is. Strip the 4 paraphrases per model and it is 150k shapes, all from one
synthetic lineage, all sketch-extrude.

### 4. Query2CAD — no training at all, but the closest architectural precedent

- Paper: <https://arxiv.org/abs/2406.00144>
- Code/data: released per the paper (57 queries + prompts)

**[FACT]** "Query2CAD operates without supervised data or additional training, using the LLM as
both a generator and a refiner." GPT-3.5-Turbo / GPT-4-Turbo generate a natural-language plan then
a **FreeCAD Python macro**; the macro is executed; on error the traceback is fed back ("error
refinement", default 3 iterations); once it executes, an isometric render is scored with
**VQAScore via Clip-FlanT5-XL** (threshold 0.9); below threshold, a caption from **BLIP2** — or
from a human — is fed back ("model refinement", default 3 iterations).

Results: **53.6% first-attempt success with GPT-4 Turbo, +23.1 percentage points from refinement**;
easy/medium/hard 95.23% / 70% / 41%. Dataset: **57 hand-written queries** (21 easy, 20 medium, 16
hard). Failure analysis: **69% of GPT-4-Turbo failures were "not getting an executable code"**;
31% were wrong structure. With GPT-3.5, 65.4% / 34.6%.

**[INF]** This is the single strongest published justification for PartCraft's judge architecture
in the *inference* loop: a raw frontier model fails to produce an executable FreeCAD macro on
~46% of attempts, and roughly two-thirds of all failures are execution failures that a kernel can
detect deterministically. But it is a *prompted* loop — nothing is trained on the feedback.
PartCraft's design doc cites exactly this figure ("The only published execution-feedback figure
found (53%…)"), and the survey below shows that is out of date: several 2025–2026 papers train on
execution feedback (cadrille, Guan-CAD-Coder, CADFusion, PLLM, RA-CAD).

### 5. CAD-Llama — parametric sequences as "code-like" text, LoRA r=256

- Paper: <https://arxiv.org/abs/2505.04481>
- (No project page found. `cad-llama.github.io` returns 404.)

LLaMA3-8B. DeepCAD (178k) de-duplicated to **~100k** models (explicitly removing "simple CAD
models (e.g., cubes)" that "may introduce repetitive patterns"). Annotated hierarchically by
**GPT-4o** (70M tokens for pretraining annotation, 6M for instruction data) into **SPCC —
Structured Parametric CAD Code**, a Python-like format with hierarchical semantic descriptions.
Two stages: **full fine-tuning** during SPCC-adaptive pretraining (context 2048, similar models
grouped into the same context via CLIP-image similarity graph), then **LoRA r=256, α=128**
instruction tuning (context 4096, lr 2e-5, 48k instruction entries = 12k × 4 tasks). 4×A100;
**38 GPU-h pretraining + 12 GPU-h instruction tuning**.

Output is SPCC, **not executable Python**. CAD-Llama is therefore not directly comparable to
PartCraft's output space; its value here is as evidence that (a) 100k-shape corpora are used even
when the shape space is only sketch-extrude, and (b) LoRA on the instruction stage is standard
practice.

### 6. CadVLM — 2D sketches, vision tower trained

- Paper: <https://arxiv.org/abs/2409.17457>
- (No project page found. `sadilkhan.github.io/CadVLM-project-page/` returns 404.)

T5-family encoder-decoder plus a ViT-MAE, with three losses (LM, image decoding, image-text
contrastive). SketchGraphs, filtered to arc/circle/line and de-duplicated: **626,236 train /
22,031 val / 21,979 test**. Tasks are sketch autocompletion, autoconstraint, and image-conditional
generation. 30 epochs, Adam, lr 3e-4 cosine, bs 32, **8×A100, 30–40 h**. Introduces Entity
Accuracy / Sketch Accuracy / CAD-F1.

**This is the only surveyed model that actually trains its vision tower on CAD imagery** (ViT-MAE
adapted to sketch renders with 1 epoch of 75%-masked reconstruction). **[INF]** It is also the
least relevant to PartCraft: 2D sketches only, no solids, no code, no kernel.

### 7. CAD-Assistant — training-free tool agent over FreeCAD

- Paper: <https://arxiv.org/abs/2412.13810>
- Code: <https://github.com/dimitrismallis/CAD-Assistant>

**Zero training.** GPT-4o planner, FreeCAD Python API executed in a Python interpreter, feedback
`f_t` from the environment fed back at each timestep, plus CAD-specific tools (sketch image
parameterizer, renderers, 2D cross-section generator, constraint analysis). Authors call it
"a training-free framework" and report it beats "supervised task-specific methods trained on
large-scale datasets" while "prompted in a zero-shot manner" **[CLAIM]**.

**[INF]** Its positive result is evidence that a well-designed execution loop buys a lot without
any fine-tuning — which is a threat to *any* fine-tuning story, including PartCraft's, unless the
fine-tune is shown to beat a prompted-agent baseline. PartCraft's design does specify a
"prompted teacher, single shot" and "prompted self-review loop + its three-condition controls"
baseline, which is exactly the right control.

### 8. BlenderLLM — 8k examples, full FT, self-improvement

- Paper: <https://arxiv.org/abs/2412.14203>
- Code: <https://github.com/FreedomIntelligence/BlenderLLM>
- Model: <https://huggingface.co/FreedomIntelligence/BlenderLLM>

bpy (Blender Python) script generation. **BlendNet = 8k samples**, built by a three-module pipeline
(Text / Image / Verification): 135 hand-written seed instructions expanded via Self-Instruct to
~50k instructions, bpy scripts generated, **executed in Blender to render 4 views**, then a
Verification Module checks image↔instruction alignment. Base **Qwen2.5-Coder-7B-Instruct**
(paper; the HF card tags Qwen2.5-7B-Instruct — inconsistent), **full-parameter FT**, 1 epoch,
lr 1e-5, bs 1, grad-accum 2, **4×A800, ~21 min per round**.

Then self-improvement: 4 iterations, each generating 2k self-samples per round, filtered by a
**Cascade Filter** — Coarse Filter is a Qwen2-VL-7B-Instruct fine-tuned on 8k positive / 8k
negative pairs, Fine Filter is GPT-4o. Evaluation is **CADBench** with an MLLM-as-judge across
dimensions plus Syntax Error Rate.

**[FACT]** This is the closest published analogue to PartCraft's *scale*: 8,000 examples, a 7B
model, 21 minutes of GPU time per round, and it beats GPT-4-turbo, Claude-3.5-sonnet, Gemini-1.5-pro,
o1-preview and the base model on its own benchmark. But the gate is an MLLM judge, not a kernel —
and when the authors found that insufficient they added **four rounds of self-training**, which is
a form of rejection sampling against a verifier.

### 9. CAD-Recode and cad-recode-v1.5 — 1M kernel-verified CadQuery programs

- Paper: <https://arxiv.org/abs/2412.14042>
- Code: <https://github.com/filaPro/cad-recode>
- Models: <https://huggingface.co/filapro/cad-recode> (v1), <https://huggingface.co/filapro/cad-recode-v1.5>
- Dataset: <https://huggingface.co/datasets/filapro/cad-recode> (30,705 downloads)

Qwen2-1.5B + a single linear layer mapping 256 FPS-sampled points (Fourier positional encoding) to
tokens. **Full fine-tune** of the decoder; projector trained from scratch. NLL objective, AdamW
lr 2e-4, wd 0.01, cosine, 100k iterations, 1k warmup, batch 18, **1×H100, ~12 h**.

**The dataset is the point.** ~1,000,000 procedurally generated CadQuery scripts via a sketch
profile generator + CAD model generator. Verification is two-stage and explicit: **φ_syn** — "a
generated code `w` executes without errors"; **φ_cad** — "the executed code produces a geometric
valid CAD model … using the `BRepCheck_Analyzer` function from PythonOCC". "Invalid models are
excluded from the dataset." Plus loop-intersection checks, zero-length primitives, and duplicate
detection. So the corpus is **100% executable and 100% kernel-valid by construction** — and it is
the corpus PartCraft's design already lists.

Also relevant: **test-time sampling**. CAD-Recode generates 10 candidates from different point-cloud
samplings and picks the one with minimum Chamfer distance to the input. That is rejection sampling
against a geometric verifier at inference, and it is what keeps IR under 1%.

**cad-recode-v1.5 is underspecified.** **[FACT]** It was created 2025-03-13 (three months after
v1.0), has 1,391 downloads vs 69 for v1.0, is CC-BY-NC-4.0, and its model card is *byte-identical*
to v1.0's — it says nothing about what changed. There is no paper for v1.5. **[INF]** It is
presumably retrained on more/cleaner data or longer sequences, but nothing documents it.

**[FACT]** Note a correction for PartCraft's design doc: `filapro/cad-recode-v1.5` is a **model**
repo and contains only `README.md`, `config.json`, `generation_config.json`, `model.safetensors` —
no dataset. The 1M programs live in the separate dataset repo `filapro/cad-recode`.

### 10. cadrille — RL fine-tuning with a kernel-invalidity reward

- Paper: <https://arxiv.org/abs/2505.22914>
- Code: <https://github.com/col14m/cadrille>

Qwen2-VL-2B + point-cloud linear projector. Three modalities in (point cloud, 4-view image grid
rendered at fixed cameras → 268×268 2×2 grid → 400 tokens, or text), CadQuery Python out.
SFT: batch 8 × 4 grad-accum, AdamW, lr 2e-4, **120k steps, 1×H100**. Then RL on **8×H100**.

Reward: **`R(τ) = r_IoU(τ) + r_invalid(τ)`**, where `r_IoU` is IoU ×10 to force precision, and
**`r_invalid` = −10 if the program is invalid, 0 otherwise**. Validity here means the Python
program executes and produces a valid solid. Hard-example mining: only keep inputs `q` where the
mean reward over 3 SFT samples is below 7.5.

Two RL algorithms are compared: **DPO** (K=5 samples per input, pairs picked by reward, 10 epochs
then reference refreshed, another 10 epochs), and **Dr. CPPO** = Dr. GRPO (no reference model) +
CPPO (select samples with the strongest advantage signal), PPO-clipped, temperature 1.0.

**The key data trick:** SFT on procedurally generated data (~1M CAD-Recode + ~160k DeepCAD); RL on
**handcrafted data with no ground-truth programs at all** — Fusion360's 6,900 train shapes and
CC3D meshes — because "annotated pairs of (q, τ) are not needed for this supervision, since Python
codes τ are being sampled from the trained SFT model". Mixing these datasets for SFT *hurt*
performance (row 4 vs row 3), which is why RL rather than data mixing is used.

Results: image-based IR **7.7 → 0.1** and CD 0.81 → 0.57 after RL; CC3D IR < 0.2%; **1 RL sample
beats CAD-Recode with 10 test-time samples** on IR. SOTA on 10 benchmarks across 4 datasets
**[CLAIM]**.

**[INF]** This is the single most important precedent in the whole survey for PartCraft: an
**explicit invalidity penalty in the reward**, with a programmatic verifier as the only source of
truth, produces a step-change in the exact metric PartCraft cares about (does the thing execute and
form a valid solid), and it does so *without needing any ground-truth code for that stage*. The
caveat is cost: RL ran on 8×H100.

### 11. CADFusion — LoRA r=32, DPO on rendered visual preference

- Paper: <https://arxiv.org/abs/2501.19054>
- (No project page found. `cadfusion.github.io` returns 404.)

LLaMA-3-8B-Instruct, **LoRA r=32, α=32**, max 1024 tokens. Alternates two stages:
**sequential learning** (SFT on 20k text→DeepCAD-parametric-sequence pairs, 40 epochs, lr 1e-4) and
**visual feedback** (DPO, 5 epochs, on ~1,500 preference pairs built each round from 1,000 prompts
× 5 samples, with invalid/low-quality filtered out, preferences assigned by
`llava-onevision-qwen2-7b` scoring the renders). Alternating is essential: the paper reports that
training with visual feedback alone "can impair the model's ability to generate well-formatted
parametric sequences" — invalidity ratio rises.

**[INF]** Two things generalise to PartCraft: (a) **LoRA r=32 on an 8B model with 20k examples is
enough to beat baselines** — that is the same order as PartCraft's recipe, not 100× off it; and
(b) **preference optimisation on a non-differentiable verifier is done via DPO on sampled pairs**,
which is a cheaper alternative to GRPO if PartCraft ever wants a second stage.

### 12. PLLM — self-training with execution-filtered pseudo-labels, LoRA r=8

- Paper: <https://arxiv.org/abs/2602.12561>

CAD-Recode as base, adapted from DeepCAD to the **unlabeled ABC** dataset. Loop, ×6 iterations:
sample candidate programs → **execute in CadQuery** → keep high-fidelity results → **augment**
(expand/shorten programs) → LoRA fine-tune. LoRA **r=8, α=32, dropout 0.1, applied only to middle
layers 4–8**; max program length raised 768 → 1200.

Scale: 75,000 ABC shapes, of which **71,784 "yield executable programs and are used for
experiments"**. Cost: **4×L40S 48 GB, ~25 h per iteration** (12 h sampling, 10 h execution and
selection, 2 h for 4 epochs of LoRA) → ~150 h for 6 iterations.

**[INF]** PLLM is the cheapest credible execution-feedback recipe found: LoRA r=8 on a 1.5B model,
no ground-truth programs, a pure rejection-sampling filter plus data augmentation. If PartCraft
ever wants to grow past 10k examples without paying for a teacher, this is the template — and note
that ~4.4% of ABC shapes never produced an executable program, so the filter is doing real work.

### 13. Other CadQuery-specific and CAD-python finetunes on the Hub with meaningful downloads

Ranked by downloads at snapshot time.

| Repo | Downloads | Base | Adaptation | Data | Notes |
|---|---|---|---|---|---|
| `yuvit-batra/qwen2.5-coder-7b-cadquery-gguf` (+ `-mlx-4bit`) | **1,633** / 53 | Qwen2.5-Coder-7B-Instruct | **LoRA r=16, 16 layers**, MLX, fused to 4-bit | **12,477** validated pairs: 8,468 synthetic / 22 families / sandbox-executed + **bbox-matched**; 4,000 DeepCAD→Text2CAD→CadQuery re-validated; 9 GitHub examples | Most-downloaded CadQuery model. Geometric eval by execution: executes 28%→80%, valid solid 24%→80%. CC-BY-NC-SA-4.0 (Text2CAD lineage). **The single closest published comp to PartCraft.** |
| `gudo7208/CAD-Coder` / `CADCODER/CAD-Coder` | 888 / 626 | LLaVA-1.5 | full FT | GenCAD-Code | Unofficial mirror is apache-2.0; official has **no license tag** |
| `mradermacher/berkelium-qwen3-32b-cadquery-v1-merged-GGUF` (+ others) | 327 / 89 / 88 | Qwen3-32B | unstated | unstated | **Vague** — GGUF requantiser output, no card |
| `ricemonster/Text-to-CadQuery-Qwen2.5-{0.5,1.5,3,7}B` | ~223 each | Qwen2.5-Instruct | **full FT** | `ricemonster/Text-to-CadQuery` **175,764** items (Text2CAD-derived) | Family of 4 sizes; no metrics published; dataset says "deterministic" but no per-item kernel check is documented |
| `filapro/cad-recode-v1.5` / `cad-recode` | 1,391 / 69 | Qwen2-1.5B | full FT | 1M procedural | See §9; CC-BY-NC-4.0 |
| `mc9901708/CadQuery-Qwen3.5-4B-LoRA` | 55 | **Qwen3.5-4B-Base** | **QLoRA r=96, α=192, 2.94% params** | 7,956 generated + audited | **Same base and scale as PartCraft.** 91.7% geometric pass@1 vs 8.3% base. Card itself is thin; the GitHub README is the real documentation. |
| `Axilotal/cadquery-qwen2.5-7b-v3/v5/v5.1/v5.2/v5.3` (+ loras) | 8–19 each | `unsloth/Qwen2.5-Coder-7B-Instruct-bnb-4bit` | QLoRA (unsloth) | unstated | **Vague** — auto-generated cards, version name "hardened" unexplained. Multiple generations (v3→v5.3, `-benchmark`, `-FINAL`) suggest iterative hand-tinkering |
| `ThomasTheMaker/SmolVLM-*-cadquery-*` | 6–41 each | SmolVLM-256M / SmolVLM-Base | unstated | unstated ("5000", "3000", "debug10" in name) | **Vague** — auto-generated cards. Interesting only as a sign that people are trying *vision* → CadQuery at 256M scale |
| `IFMedTechdemo/qwen3-vl-cadquery` | 38 | Qwen3-VL | unstated | unstated | Vague |
| `anniedoris/llava-v1.5-13b-4gpu-cadquery-4096` | 12 | LLaVA-1.5-13B | full FT | GenCAD-Code | Author's own experimental run |

**[INF]** Pattern in the hobbyist tier: everyone who publishes *any* evaluation publishes a
**geometric/execution** one, not a text-similarity one. And the two that publish real numbers
(`yuvit-batra`, `mc9901708`) both use ~8–12k kernel-verified examples, LoRA, and one base near
PartCraft's size.

### 14. Systematic use of execution feedback in training — the item that matters most

The brief is right that this is the crux. Here is the full picture, separated by *what the
verifier actually is*.

| Work | When | Verifier / reward | Algorithm | Needs ground-truth code? | Effect |
|---|---|---|---|---|---|
| **Query2CAD** (2406.00144) | 2024 | FreeCAD traceback + VQAScore(Clip-FlanT5) 0.9 + BLIP2/human caption | **none — prompting only** | no | +23.1 pp from refinement; 69% of residual failures are execution failures |
| **CAD-Recode** (2412.14042) | 2024 | PythonOCC `BRepCheck_Analyzer` + Chamfer | **data filter + 10× test-time rejection** | yes for SFT | IR < 1% |
| **BlenderLLM** (2412.14203) | 2024 | Blender render + MLLM alignment judge (Coarse Qwen2-VL-7B + Fine GPT-4o) | **self-training / rejection sampling, 4 rounds** | no (self-generated) | 4 rounds beat GPT-4-turbo, Claude-3.5, o1-preview on CADBench **[CLAIM]** |
| **CAD-Assistant** (2412.13810) | 2024 | FreeCAD execution state, every timestep | **none — training-free agent** | no | beats supervised baselines zero-shot **[CLAIM]** |
| **CADFusion** (2501.19054) | 2025 | LVM visual score of renders → preference pairs; invalid samples filtered | **DPO (LoRA r=32)** | yes for SL stage | needs alternating SL to avoid IR blow-up |
| **Guan CAD-Coder** (2505.19713) | 2025 | CadQuery execution + **Chamfer Distance** (piecewise reward) + format regex; execution failure → reward 0 | **GRPO** (k=8, β=0.001) after 8k SFT | yes | 146 h RL on 8×A800 after 7 h SFT |
| **cadrille** (2505.22914) | 2025 | IoU×10 **plus explicit −10 invalidity penalty**; only inputs with low mean reward are used (hard mining) | **DPO** (K=5) and **Dr. CPPO / GRPO+PPO** | **no** for RL stage | image IR 7.7 → 0.1; 1 RL sample > 10 test-time samples |
| **PLLM** (2602.12561) | 2026 | CadQuery execution + geometric fidelity vs input shape | **self-training / rejection + augmentation, LoRA r=8, ×6** | **no** | consistent CD/IoU/program-diversity gains on unlabeled ABC |
| **ReCAD** (2512.06328) | 2025 | geometric precision + semantic fidelity, hierarchical primitives | **GRPO** with parameterized-code guidance for hard questions | yes | also notes VLMs are too weak for CAD without SFT first |
| **RA-CAD** (2608.05714) | 2026 | trajectory-level terminal F1 + Chamfer rewards over Generate–Execute–Critique–Rewrite | **GRPO on the whole trajectory**, critique tokens included | yes for bootstrap | SOTA execution validity on CADFusion/Text2CAD **[CLAIM]** |
| **mc9901708** (2026, non-paper) | 2026 | position audit: measure each feature on the executed solid, compare to AST | **data curation only, no RL** | yes | **65% of executable batch-1 items were wrong** — audit caught it |
| **yuvit-batra** (2026, non-paper) | 2026 | sandbox execution + valid single solid + bbox match | **data curation only** | yes | 28%→80% executes; 24%→80% valid solid |

**Findings, stated plainly.**

1. **[FACT] Every surveyed 2025–2026 paper that trains a model to emit executable CAD code uses a
   programmatic verifier somewhere** — as a corpus filter (CAD-Recode, Guan, yuvit, mc990), as a
   rejection sampler (PLLM, BlenderLLM, CAD-Recode test-time), as an RL reward (cadrille, Guan,
   ReCAD, RA-CAD), or as a DPO preference source (CADFusion, cadrille). PartCraft's architecture is
   not idiosyncratic; it is the consensus.

2. **[FACT] Executability alone is not the binding constraint; geometric correctness is.**
   mc9901708's positional audit found **3,969 of 6,110 checkable batch-1 items** executed fine but
   put features in the wrong place (~65%). PartCraft's three-bucket design (gold / valid-but-wrong /
   invalid) plus assertion-level filtering is aimed at exactly this, and no published CAD-code
   paper I found filters on *dimensional assertions* rather than on executability or Chamfer-vs-mesh.

3. **[FACT] Nothing found uses a *slicer* (printability) as a reward.** Every verifier is a CAD
   kernel (CadQuery/OCCT, PythonOCC, FreeCAD, Blender) or a VLM judge. **[INF]** Printability as a
   training signal appears to be novel, and it is also the least standardised — which means PartCraft
   cannot borrow a threshold from anyone.

4. **[FACT] The cheapest effective execution-feedback loop is rejection sampling + LoRA**
   (PLLM: r=8 on 1.5B, ~2 h of the 25 h per iteration is training; the other 22 h are sampling and
   executing). **[INF]** For a $100 budget this is the only RL-adjacent recipe that fits at all;
   GRPO at Guan/cadrille scale (146 h on 8×A800) does not.

---

## (c) What this means for PartCraft

### The direct question

> Is 4B + LoRA SFT on 3–10k kernel-verified examples competitive with how these models were
> trained, or are they all trained on corpora 10–100× larger?

**Answer: not 10–100× larger. The SFT corpora in this field span 3.9k to 1M — a 250× range — and
PartCraft sits squarely inside that range, near the median of the models that report *geometric*
results in a bounded shape space. The models that are genuinely 100× larger are solving a different
problem (open-vocabulary reverse engineering over DeepCAD/Fusion360/CC3D), and they pay for it with
multi-H100 RL stages that PartCraft's budget cannot buy. PartCraft's recipe is in line with the
state of the art for its task; it is behind on the *second stage*, not on the SFT stage.**

### Evidence that PartCraft's scale is not the problem

1. **A 4B Qwen3.5 with QLoRA on 7,956 examples hits 91.7% on a geometric pass@1.** `mc9901708`
   trains Qwen3.5-**4B**-Base with QLoRA r=96 on a single RTX 4090, 7,956 generated examples, and
   goes from 8.3% (base) to 91.7% (adapter) — 95.0% after removing defective data items — measured
   by executing both generated and reference code and requiring symmetric volume difference ≤ 1%.
   That base model is the same model family as PartCraft's, the corpus size is inside 3–10k, the
   tuning is low-rank, and the eval is geometric. **[FACT]**

2. **A 7B with LoRA r=16 on 12,477 kernel-verified examples moves executability from 28% to 80%.**
   `yuvit-batra` — 8,468 sandbox-executed, bbox-verified synthetic samples plus re-validated
   Text2CAD data. **[FACT]**

3. **An 8k-example full fine-tune beats frontier models on its own CAD benchmark.** BlenderLLM:
   8k examples, 21 minutes per round on 4×A800, and it outperforms GPT-4-turbo, Claude-3.5-sonnet,
   Gemini-1.5-pro, o1-preview and its own base model on CADBench. **[CLAIM]** (author-reported, MLLM
   judge — but the direction is consistent with the other two).

4. **Guan et al. deliberately SFT on only 8,000 of their 110,000 examples** — the high-quality tier
   selected by Chamfer distance — and then spend 20× more compute on RL than on SFT (7 h vs 146 h).
   **[FACT]** The paper's own framing is that SFT teaches syntax and a basic mapping; geometric
   precision comes from RL. That is an argument that 8k SFT is *sufficient as a foundation*, not
   that it is too small.

5. **LoRA r=32 on 20k examples beats baselines in CADFusion**, and the same paper reports LoRA
   r=32 on LLaMA-3-8B is enough to reach competitive CD/IR/F1. **[FACT]**

6. **CAD-Recode needed only 12 GPU-hours on one H100 to train its 1M-example model.** **[FACT]**
   So even the "1M corpus" models are not expensive to fine-tune; the corpus, not the training, is
   the cost. That inverts the usual worry: PartCraft's scarce resource is examples, and the field's
   evidence is that a *curated* 8k beats an uncurated 100k (Guan's three tiers; CAD-Llama's removal
   of "simple CAD models" from DeepCAD; CAD-Recode's exclusion of BRepCheck failures).

### Evidence on the other side

1. **Every cross-domain, open-vocabulary result is built on 100k–1M.** cadrille, CAD-Recode,
   Text2CAD, CAD-Llama and CAD-Coder's GenCAD-Code all use corpora three orders of magnitude
   larger than a hand-curated 8k, and they win on DeepCAD/Fusion360/CC3D precisely because coverage
   of *operations* is the bottleneck there. **[FACT]** PartCraft does not compete on that axis — it
   targets "a narrow, explicitly parameterized family of prismatic parts" (design §3, G1) — but the
   moment the part family widens, the 163k/1M corpora are the reference class.

2. **SFT alone plateaus and needs a second stage.** BlenderLLM shipped **four self-improvement
   rounds** after its first SFT. Guan added GRPO. cadrille's RL is what drove IR from 7.7 to 0.1.
   CADFusion had to alternate SL and VF because pure preference training degraded format validity.
   **[FACT]** PartCraft's design has only a "3-step GRPO toy" as a gate, not a scheduled stage.
   **[INF]** The honest expectation is that kernel-verified SFT gets execution validity high
   (yuvit: 80%; mc990: 91.7% geometric pass) and that the remaining errors are the ones a *second*
   stage would fix.

3. **PartCraft's specific filter is stricter than most published ones, and that has a cost.**
   **[FACT]** mc9901708's audit discarded or rebuilt ~65% of its checkable batch-1 items. If
   PartCraft's assertion-level filter has similar yield, then "3–10k gold" implies generating
   5k–30k teacher candidates. That is consistent with PartCraft's own plan (10k prompts × 4
   candidates, 3k gold subset × 4) but it means the yield assumption should be measured early.

4. **No one has published a *dimensionally asserted* filter.** **[FACT]** The published filters are
   executability + BRepCheck (CAD-Recode), CD thresholds (Guan's 1e-4 / 1e-3 tiers, yuvit's
   bbox ±10% / volume ±15%), volume difference ≤1% (mc990), or Chamfer/IoU reward (cadrille).
   PartCraft's "sampled numeric specs → kernel checks against *those numbers*" is a stricter and
   more auditable version of yuvit's and mc990's approach. **[INF]** That is a genuine, defensible
   contribution, and it is also why no external benchmark number can be borrowed for it.

### Consequences for the specific design choices under review

- **4B model size: in line.** Local fine-tunes in this space run 1.5B (CAD-Recode, cadrille),
  7B (BlenderLLM, Guan, CADFusion is 8B, yuvit), 4B (mc990), 13–14B (CAD-Coder variants), 8B
  (CAD-Llama). **[FACT]** 4B is mid-range and the *only* direct same-base precedent (mc990)
  succeeded.

- **BF16 LoRA r=32: in line, and on the high side.** Published ranks: r=8 (PLLM), r=16 (ccore LoRA
  stage, yuvit), **r=32 (CADFusion)**, r=96 (mc990), r=256 (CAD-Llama instruction tuning). **[FACT]**
  PartCraft's r=32 is exactly CADFusion's choice and above most. **[INF]** The main published risk
  with LoRA in this domain is *knowledge loss*, not capacity: CAD-Coder's 14B variant lost
  pretrained CadQuery ability after full FT and needed a halved LR to recover filleting. LoRA is the
  mitigation, and lower LR / higher rank is the published direction — PartCraft is aligned.

- **Vision tower frozen: in line, and better-supported than expected.** **[FACT]** CAD-Coder
  explicitly froze its CLIP vision encoder and still reached 100% VSR. ccore froze its vision
  encoder for the whole full fine-tune ("updating the language parameters while keeping the visual
  encoder frozen") and reused base Qwen3.5-4B's projector. cadrille is **vague** — it calls images
  "processed with an original visual encoder" and only names the point-cloud projection layer as
  trainable. The only model that trained a vision tower on CAD data is CadVLM, and it did so on 2D
  sketch renders, not solids. **[INF]** So: no counter-example anywhere in this survey of a
  CadQuery-code model that needed a trained vision tower. PartCraft's choice is safe but
  under-tested — and note CAD-Coder still needed a *projector alignment* stage before SFT, which is
  a cheap thing to check if PartCraft's image conditioning underperforms.

- **Sequence length ~4k with images: adequate, with a documented ceiling.** **[FACT]** CAD-Coder
  capped at 4096 and filtered <0.1% of its corpus for exceeding it. mc990 needed only ~1,100.
  CAD-Recode used 768 and PLLM had to raise it to 1,200 for longer programs. ccore's Three.js data
  hit 71,229 tokens, but that is JavaScript scene code, not one CadQuery part. **[INF]** For
  single prismatic parts, 4k is generous.

- **The judge architecture: the best-supported part of the plan, and the one place PartCraft can
  claim a real gap.** **[FACT]** Query2CAD established that a kernel catches roughly two-thirds of
  a frontier model's failures. cadrille established that an explicit invalidity penalty is the
  single highest-leverage term in a CAD reward (−10 flipped IR from 7.7 to 0.1). PLLM established
  that rejection sampling against an executor plus augmentation works with LoRA r=8 and no
  ground-truth labels. BlenderLLM established that 4 rounds of self-training on 8k seeds is enough
  to beat frontier models. PartCraft's design is the union of these; what it adds is *assertion-level*
  rather than execution-level verification, which nobody has published.

### Bottom line for the decision

**The recipe is not behind. It is at the front of the small-curated-corpus regime, and it is behind
only on the post-SFT stage.** Concretely:

- 3.9k–12k kernel-verified examples is the regime of the two most directly comparable published
  systems (`ccore` at 3.9k unverified, `mc9901708` at 7.9k QLoRA, `yuvit-batra` at 12.5k LoRA,
  `BlenderLLM` at 8k) — not a rounding error against a 1M field.
- The field's 100k–1M corpora exist to buy *operation coverage* for open-vocabulary reverse
  engineering; PartCraft explicitly scopes to a narrow prismatic family, where coverage is
  controlled by the sampler rather than by corpus size.
- The gap that matters is that **every system that reports state-of-the-art geometric validity in
  2025–2026 has a verification-driven second stage** (RL, DPO, or self-training), and PartCraft's
  plan has only a 3-step GRPO gate. If PartCraft wants to claim state of the art rather than
  "in line", the cheapest route suggested by this survey is PLLM's shape: rejection-sample against
  the existing kernel+assertion judge, keep the gold bucket, augment, LoRA for a few epochs, repeat
  — 2 h of training per round, no new labels, no teacher spend.

**[INF]** One framing caution: `ccore/Qwen3.5-4B-3D-Coder` is the most-downloaded and most-liked
model in this entire neighbourhood (675k downloads, 1,196 likes) and it has **zero verification**,
a qualitative 8-prompt eval, and Three.js rather than CAD output. Popularity in this space is not
evidence about training quality. The comparable-with-numbers population is small, and it supports
PartCraft's choices.

---

## (d) Claims we could not verify

Listed with what would settle each.

1. **"ccore's ~3.9k corpus is high-quality"** — the report calls its data "high-quality" and the
   dataset card says "high-quality 3D scene examples", but **[CLAIM]** no execution filter, no
   rejection sampling, and no per-example validation is described anywhere. The only quality
   evidence is 6 of 8 dev-prompt outputs being usable after up to 5 attempts. What would settle it:
   re-executing all 3,933 examples and measuring JS runtime error rate.

2. **ccore's headline acceptance number.** "Checkpoint 8 met the acceptance criteria for all eight
   cases after 18 calls" — **[CLAIM]**, on 8 prompts the author used during development, with
   different stopping rules for reference vs checkpoints, and with a permitted-repair step. The
   report itself says "it is not a uniform first-attempt success benchmark." Not a benchmark.

3. **CCORE's stated next step** — "a larger dataset of 100,000 high-quality examples … a training
   run roughly 15× larger than the current GLB model's run" — **[CLAIM]**, not released.

4. **CAD-Coder's 100% VSR and IOU leadership.** **[CLAIM]** measured on **100 samples** of the
   GenCAD-Code test set, with IOU computed only over scripts that execute (so VSR failures are
   excluded from the IOU population). Both the sample size and the conditional-IOU protocol inflate
   the headline. What would settle it: full 7,355-sample test run with VSR failures counted in IoU.

5. **Whether CAD-Coder's IOU_best is comparable across papers.** **[CLAIM]** The scale-normalisation
   (radius of gyration) plus principal-axis alignment is better motivated than the field's
   Chamfer-with-bbox-normalisation, but it is bespoke, and no other paper in this survey adopts it.
   Cross-paper IOU numbers are therefore not comparable.

6. **`filapro/cad-recode-v1.5`'s contents.** **[CLAIM]-by-absence.** The card is identical to v1.0's;
   no paper, no changelog, no mention of data, epochs, or what "1.5" means. 1,391 downloads on an
   undocumented artifact. What would settle it: a diff of the weights or a release note from filaPro.

7. **cadrille's vision-tower training status.** The paper says images go through "an original visual
   encoder" and only the point-cloud projection layer is described as trainable. Whether the
   Qwen2-VL vision tower received gradients is not stated. What would settle it: the training script
   in `github.com/col14m/cadrille`.

8. **cadrille's checkpoint availability.** The GitHub repo exists (HTTP 200) but
   `huggingface.co/col14m/cadrille` returns 401. So the SOTA claim is reproducible from *code* but
   apparently not from *weights*. The search also surfaced `Hula0401/cadrille-qwen3vl-2b-50pct-recode-50k`,
   an undocumented derivative with 0 downloads.

9. **BlenderLLM's base model.** Paper: Qwen2.5-**Coder**-7B-Instruct. HF card: `Qwen2.5-7B-Instruct`.
   **[CLAIM]** unresolved. Unimportant to the numbers, but it is exactly the kind of detail that
   makes "reproducible from the released checkpoint" hard to assert.

10. **BlenderLLM's CADBench results.** **[CLAIM]** MLLM-as-judge, on a benchmark the authors built,
    with a Cascade Filter whose inputs were the same BlendNet data. No independent replication found.

11. **Text2CAD's model release.** Paper says "Our source code and annotations will be publicly
    available"; **[CLAIM]**. The *annotations* are on the Hub (`SadilKhan/Text2CAD`) and are
    widely reused. Weights were not confirmed.

12. **CAD-Llama's checkpoint.** The paper describes the model fully but I could not confirm a
    released checkpoint on the Hub. Publication ≠ reproducible.

13. **Guan et al. CAD-Coder's checkpoint.** Code is Verl-based and released per the paper; weights
    not confirmed. Its CD/IoU/IR numbers are on a protocol the authors define.

14. **"irreproducible" hobbyist models.** `Axilotal/*` (10 repos, "hardened", "FINAL", "benchmark"),
    `ThomasTheMaker/*` (8 repos, "debug10", "5000", "3000"), `IFMedTechdemo/qwen3-vl-cadquery`,
    `mradermacher/berkelium-*`: all have auto-generated or one-line cards. **[CLAIM]** nothing is
    verifiable. They are listed in the table for completeness and should carry no evidential weight.

15. **Whether anyone trains on printability/slicer feedback.** **[CLAIM]-by-absence.** No paper,
    card, or dataset found in this survey uses a slicer, overhang check, or minimum-wall rule as a
    training or filtering signal. Every verifier is a CAD kernel or a VLM. This is either a genuine
    gap or a sign that it does not help; the survey evidence cannot distinguish those.

16. **Text2CAD's "~170K models and ~660K text annotations" vs "~600k training samples".** The two
    figures are consistent only if each model yields ~4 prompts and some are dropped; the paper does
    not reconcile them. **[CLAIM]**

17. **GenCAD-Code validation split size.** Paper says 9,027; the dataset card's `dataset_info` says
    8,204. One of the two is wrong; the released file is authoritative and I did not download it.

---

## Appendix — sources

Papers (arXiv):
- CAD-Coder (VLM): <https://arxiv.org/abs/2505.14646>
- CAD-Coder (text + CoT + geometric reward, GRPO): <https://arxiv.org/abs/2505.19713>
- Text2CAD: <https://arxiv.org/abs/2409.17106>
- Query2CAD: <https://arxiv.org/abs/2406.00144>
- CAD-Llama: <https://arxiv.org/abs/2505.04481>
- CadVLM: <https://arxiv.org/abs/2409.17457>
- CAD-Assistant: <https://arxiv.org/abs/2412.13810>
- BlenderLLM: <https://arxiv.org/abs/2412.14203>
- CAD-Recode: <https://arxiv.org/abs/2412.14042>
- cadrille: <https://arxiv.org/abs/2505.22914>
- CADFusion: <https://arxiv.org/abs/2501.19054>
- PLLM: <https://arxiv.org/abs/2602.12561>
- ReCAD: <https://arxiv.org/abs/2512.06328>
- RA-CAD: <https://arxiv.org/abs/2608.05714>
- Survey, LLMs for CAD: <https://arxiv.org/abs/2505.08137>
- Text2CAD-Bench: <https://arxiv.org/abs/2605.18430>

Models and datasets (Hugging Face):
- `ccore/Qwen3.5-4B-3D-Coder`, `ccore/ThreeJS-3D-Scenes`
- `CADCODER/CAD-Coder`, `gudo7208/CAD-Coder`, `CADCODER/GenCAD-Code`
- `filapro/cad-recode`, `filapro/cad-recode-v1.5`, `filapro/cad-recode` (dataset)
- `FreedomIntelligence/BlenderLLM`
- `yuvit-batra/qwen2.5-coder-7b-cadquery-gguf`, `yuvit-batra/qwen2.5-coder-7b-cadquery-mlx-4bit`
- `mc9901708/CadQuery-Qwen3.5-4B-LoRA`, dataset `mc9901708/CadQuery-Bauteilbeschreibungen-DE`
- `ricemonster/Text-to-CadQuery-{0.5,1.5,3,7}B`, dataset `ricemonster/Text-to-CadQuery`
- `Axilotal/*`, `ThomasTheMaker/*`, `mradermacher/berkelium-*`, `IFMedTechdemo/qwen3-vl-cadquery`

GitHub:
- <https://github.com/anniedoris/CAD-Coder>, <https://github.com/anniedoris/GenCAD-Code>
- <https://github.com/filaPro/cad-recode>
- <https://github.com/col14m/cadrille>
- <https://github.com/FreedomIntelligence/BlenderLLM>
- <https://github.com/dimitrismallis/CAD-Assistant>
- <https://github.com/mc990-ai/CadQuery-Qwen3.5-4B>

Local (read-only, for the PartCraft comparison): `docs/design.md` §3, §6.2, §8.19, §8.20.
