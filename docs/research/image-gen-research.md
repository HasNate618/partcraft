Claim labels: **[measured]** = executed or counted by the author of this brief; **[paper]** =
published result, not reproduced here; **[card]** = model card or vendor documentation;
**[estimate]** = derived arithmetic, not measured; **[inferred]** = this brief's reasoning.
Written 2026-11-29. No GPU runs and no model downloads were performed.

# Synthetic image corpus for PartCraft: what actually works on a 15 GB A16 slice

Date: 2026-11-29
Status: research note. Nothing here was run on a GPU; no model weights were downloaded and no
image was generated. PartCraft was read but not modified.

Claim labels follow `docs/research/dataset-sourcing.md`:
**[measured]** = executed locally in this session (API queries, file parsing, arithmetic on
downloaded metadata); **[card]** = publisher's own model/dataset documentation;
**[paper]** = published paper, not independently reproduced; **[inferred]** = this note's
reasoning. Anything not labelled is [inferred] or a definition.

Audience: whoever writes the corpus generator. The section that matters most is §9 (recommended
pipeline) and §10 (claims we could not verify).

---

## 0. Bottom line up front

1. **Do not ask a diffusion model to produce the geometry.** Every published measurement of
   generative numerosity says it will get counts wrong, and the strongest 2026 model card on the
   market says outright that reference images "anchor content, they do not lock structure"
   [card, FLUX 3]. Geometry has to be *composited* from the renderer you already have
   (`partcraft/render.py` already emits hidden-line-removed SVG from the CadQuery shape).
2. **Use diffusion only where an error is harmless**: background, clutter, paper texture, lighting,
   cast shadows, and *material* of the part (as a per-pixel recolour under an exact mask).
3. The one stack that fits 15 GB with a complete, commercially usable control toolkit in late 2026
   is **Z-Image-Turbo (Apache-2.0, 6.15 B, 8 steps) + Z-Image-Turbo-Fun-ControlNet-Union-2.1
   (Apache-2.0, canny/depth/hed/mlsd/scribble/gray + inpainting mode)**. The safe fallback is
   **SDXL + xinsir ControlNet++ union (Apache-2.0)**, which has the deepest ecosystem and the most
   VRAM headroom. **FLUX.2-klein-4B (Apache-2.0, 4 steps, ~13 GB)** is the best small model for
   plain text-to-image photorealism, but it has no ControlNet.
4. The A16 slice is a ~200 GB/s, ~18 TFLOPS-fp16-tensor device: expect **single-digit to
   low-double-digit seconds per image** for distilled models and **40-60 s** for a 25-step SDXL
   pass. 40 k images is **roughly $100-350 of GPU time**, i.e. cheap; the binding constraint is
   verification labour, not compute.
5. The sketch half needs **no GPU at all** if the strokes come from the SVG you already produce.
   That is also the only branch where dimension text can be made deterministic (render a
   handwriting font; do not ask a model to write numerals).
6. Open Images is a **bad** stratum for hardware (measured: 1 drill box, 1 hammer box, 3 screwdriver
   boxes in the whole 41 620-image validation split). **LVIS v1** is the useful real-photo stratum
   (2 332 val images contain a tool/part category), with **BOP** (T-LESS, YCB-V, ITODD) for
   industrial brackets with CAD ground truth.

---

## 1. The hardware, stated precisely

The A16 is one board with **four independent GA107 dies**, no NVLink, PCIe Gen4 x16 shared
[card, NVIDIA A16 product page]. A "15 GB usable" rental is one die:

| Property | Value | Source |
|---|---|---|
| Memory per die | 16 GB GDDR6 with ECC → ~15.2 GB usable | [card] NVIDIA: "4x 16GB GDDR6 with error-correcting code (ECC)" |
| Bandwidth per die | 200 GB/s | [card] NVIDIA: "4x 200 GB/s" |
| SM count / cores | 20 SMs / 1280 CUDA cores @ 1.755 GHz | [card] TechPowerUp: "GA107GL x4, 1755 MHz, 1280 Cores, 32 ROPs, 16384 MB GDDR6, 128 bit" |
| FP32 vector | ≈ 4.5 TFLOPS (1280 × 2 × 1.755 GHz) | [measured] arithmetic |
| FP16 tensor (dense) | ≈ 18 TFLOPS (Ampere consumer tensor ratio ≈ 4× FP32 vector) | [inferred] arithmetic, not vendor-published for A16 |
| Compute capability | 8.6 (Ampere GA10x) | [card] architecture |
| fp8 tensor cores | **none** — FP8 E4M3/E5M2 matmul needs Ada (8.9) or Hopper (9.0) | [inferred] from architecture generation |
| Board power | 250 W for all four dies | [card] NVIDIA |

Three consequences the plan has to absorb:

- **fp8 is not a speed option.** Every "fp8 fits in 12 GB" claim in the ecosystem assumes Ada/Hopper
  tensor cores. On sm_86 an fp8 checkpoint either fails or is dequantised per layer (ComfyUI's
  unsupported-fp8 path), which is slower than bf16. Budget **fp16/bf16 weights, or GGUF
  Q8/Q6/Q5** where VRAM forces it.
- **It is a ~0.2× RTX 4090 device on bandwidth.** Any timing you read for a 4090 or A100 must be
  divided by roughly 5-8, not 2.
- **4 GB per die is not a fallback.** If a provider ever hands you the *board* as four devices
  rather than one 16 GB slice, nothing above SANA/SD1.5-class will load. Confirm the topology on
  day one with `nvidia-smi -L` (should report one device with ~16 GB, not four with 4 GB).

---

## 2. Model comparison (late 2026, what fits in 15 GB at 1024²)

Parameter counts are the **total of all weight files in the repo** (transformer + text encoders +
VAE), read from the HF API `safetensors` metadata [measured]; that is why some numbers exceed the
"marketing" parameter count for the image transformer alone. bf16 weights = 2 B/param, so a 6.15 B
repo needs ~12.3 GB before activations — the difference between "vendor says 16 GB" and "fits in
15 GB with room to batch" lives exactly there.

Seconds/image are **[inferred]** estimates for one 1024² image, batch 1, on one A16 die; method in
§8. There is no published A16 diffusion benchmark (§10, item 1).

### 2.1 Models

| Model (HF id) | Params (all files) | Licence | Steps | Peak VRAM @1024 (est.) | Fits 15 GB? | ControlNet | Inpaint | Verdict for this project |
|---|---:|---|---:|---:|---|---|---|---|
| `stabilityai/stable-diffusion-xl-base-1.0` | 2.57 B | CreativeML OpenRAIL++-M (commercial OK, use restrictions) | 20-30 | ~8 GB | **yes, batch 2-4** | `xinsir/controlnet-union-sdxl-1.0` (Apache-2.0, 10+ modes), lineart/canny/depth/normal/tile | SDXL-inpainting, or masked img2img | **Fallback workhorse.** Mature, cheap, huge LoRA pool; photorealism is 2023-grade but adequate when the tower only needs "looks like a phone photo" |
| `stabilityai/sdxl-turbo` | 2.57 B | **sai-nc-community — non-commercial** | 1-4 | ~8 GB | yes | as SDXL | as SDXL | Skip: licence |
| SDXL-Lightning / Hyper-SD (LoRAs) | +small | adapter on SDXL; check card per repo | 4-8 | ~8 GB | yes | as SDXL | as SDXL | Good throughput lever on the SDXL branch |
| `stabilityai/stable-diffusion-3.5-medium` | 2.47 B | Stability AI Community (free < US$1 M ARR, register for commercial) | 28-40 | ~9 GB | **yes** | official `stable-diffusion-3.5-controlnets` (canny, depth, blur, pose, tile) | no official inpaint for Medium | Legitimate; better prompt adherence than SDXL, weaker ecosystem |
| `stabilityai/stable-diffusion-3.5-large` | 8.15 B | same | 28-40 | ~17 GB | **no** (GGUF Q8 ~9 GB, slow) | official | `sd3.5-large-inpainting` | Only via quantisation; not worth it |
| `stabilityai/stable-diffusion-3.5-large-turbo` | 8.15 B | same | 4 | ~17 GB | no | official | — | same |
| `black-forest-labs/FLUX.1-schnell` | 12 B | **Apache-2.0** | 4 | ~24 GB bf16; GGUF Q8 ~13 GB, Q4 ~7 GB | only quantised | `InstantX/FLUX.1-dev-Controlnet-Union`, `Shakker-Labs/...Union-Pro-2.0` (built for dev, works on schnell at reduced strength) | `FLUX.1-Fill-dev` is **non-commercial** | Usable but the quantisation tax is real on a 200 GB/s card |
| `black-forest-labs/FLUX.1-dev` | 12 B | **flux-1-dev-non-commercial** | 20-50 (guidance 3.5) | as above | only quantised | yes (many) | Fill/Redux exist, NC | Licence blocks product use |
| `black-forest-labs/FLUX.2-klein-4B` | 3.88 B | **Apache-2.0** | 4 | ~13 GB [card] | **yes, batch 1-2** | **none published** (only a DiffSynth training template) | masked reference editing | **Best plain txt2img photorealism per GB.** Not usable as the geometry-critical backbone |
| `black-forest-labs/FLUX.2-klein-9B` | 9.08 B | flux-non-commercial | 4 | ~20 GB | no | none | — | Skip |
| `black-forest-labs/FLUX.2-dev` | 32 B | flux-non-commercial | 28-50 | ~64 GB | no | `alibaba-pai/FLUX.2-dev-Fun-Controlnet-Union` exists | — | Skip |
| `black-forest-labs/flux-3-image-klein` | 5.6 B transformer + Qwen3-VL-4B TE (+9 B prompt upsampler) | FLUX Kommunity License: **non-commercial**, commercial *output* only for users < US$5 M revenue | 16 distilled / 50 base | **31 GB bf16, 26 GB fp8 @1024** [card, B200]; upsampler adds ~28 GB [card] | **no** | none | instruction editing | Best open quality, wrong size and wrong licence |
| `Tongyi-MAI/Z-Image-Turbo` | 6.15 B | **Apache-2.0** | 8 (CFG off, `guidance_scale=0.0` → **no negative prompts**) | ~14-15 GB bf16 [card: "fits comfortably within 16G VRAM"] | **yes, batch 1** (tight; Q8 GGUF if you need headroom) | **`alibaba-pai/Z-Image-Turbo-Fun-Controlnet-Union-2.1` (Apache-2.0)**: canny, depth, pose, MLSD, HED, scribble, gray; 8-step distilled; 1.9 GB "lite" variant | yes — the union ControlNet has an explicit inpaint mode | **Primary recommendation** |
| `Tongyi-MAI/Z-Image` (base) | ~6.2 B | Apache-2.0 | 50 + CFG | ~15 GB | yes, batch 1 | same union (base-model variant exists) | — | Use as the non-distilled ControlNet base if 8-step fidelity disappoints |
| `Qwen/Qwen-Image` | 20.43 B | **Apache-2.0** | 40-50 | ~41 GB bf16 | **no** (Q4 GGUF ~11 GB) | `alibaba-pai/Qwen-Image-Fun-Controlnet-Union` | Edit variant | Licence is great, size is not |
| `Qwen/Qwen-Image-2.1` | 7.12 B | **Qwen Research License — research/non-commercial** | 40 | ~15 GB bf16 | borderline; Q8 GGUF ~8 GB | `alibaba-pai/Qwen-Image-2.1-Fun-Controlnet-Union` | yes (RGBA, editing) | Licence blocks the product |
| `HiDream-ai/HiDream-I1-Full` (and Dev/Fast) | 17.11 B | **MIT** (transformer; VAE from FLUX-schnell, TEs T5-XXL + Llama-3.1-8B) | 28-50 | ~35 GB | **no** | — | — | MIT is attractive; size is not |
| `HiDream-ai/HiDream-O1-Image` (May 2026) | 8.8 B | **MIT** | 28-50 (Dev-2604 distilled) | ~18 GB | no (Q8 ~9 GB) | layout + skeleton conditioning built in | editing mode | Card claims "#8 on Artificial Analysis T2I Arena … leading open-weights" [card, unverified]; interesting if you later rent 24 GB |
| `Alpha-VLLM/Lumina-Image-2.0` | 2.61 B | **Apache-2.0** | 20-30 | ~7 GB | yes | none | — | Cheap, weaker realism; viable for backgrounds only |
| `lodestones/Chroma1-HD` | 8.9 B | **Apache-2.0** | 20-30 | ~18 GB bf16; Q8 ~10 GB | only quantised | FLUX-family CN at reduced strength | — | FLUX-schnell derivative, permissive |
| `playgroundai/playground-v2.5-1024px-aesthetic` | 2.57 B | Playground v2.5 Community (check terms) | 20-30 | ~8 GB | yes | as SDXL | as SDXL | 2024 aesthetic model, superseded |
| `Efficient-Large-Model/Sana_1600M_1024px` / `Sana_Sprint*` | ~1.6 B | **Apache-2.0** | 1-20 | ~4-5 GB | yes, batch 4+ | none official | — | Fastest thing that fits; use for backgrounds at scale |
| `tencent/HunyuanImage-3.0` | MoE, 32 weight shards | tencent-hunyuan-community | 50 | ≫15 GB | no | — | — | Out of scope |

### 2.2 Per-use recommendation

**(a) img2img from a CadQuery render at low denoise**
Use **SDXL + `xinsir/controlnet-union-sdxl-1.0`** (canny at 0.8-1.0 strength, or depth+normal) at
denoise **0.30-0.40**, or **Z-Image-Turbo + Fun-ControlNet-Union "gray"** at scale 0.6-0.8. In both
cases the pass is *allowed to change material and lighting only*; run it, then re-impose the exact
silhouette (§3.3). Rationale and the SDEdit faithfulness tradeoff are in §3.
Second choice: SD3.5 Medium + official canny ControlNet (better prompt adherence, no inpaint model).
Not recommended as the primary: FLUX.2-klein-4B — no ControlNet, so the only handle on geometry is
denoise strength, which is precisely what the numerosity literature says is unreliable.

**(b) Plain txt2img photorealism (backgrounds, clutter, "desk" plates, hands)**
**FLUX.2-klein-4B** (Apache-2.0, 4 steps, ~13 GB) — best quality/GB with a clean licence. Runner-up
for volume: **SANA 1.6 B** (cheapest per image) or **Z-Image-Turbo** if you want one model for
everything. Avoid FLUX.1-dev/FLUX.2-dev/FLUX.3 (licence) and Qwen-Image-2.1 (research licence).

**(c) Line-art / sketch stylisation**
**Neither ControlNet lineart nor a stylisation model.** Rasterise the SVG that
`partcraft/render.py` already produces (`getSVG(..., showHidden=False)` gives exact hidden-line
removal), distort the strokes in image space, composite on paper, and *optionally* finish with a
low-denoise (0.10-0.20) img2img or a weak lineart ControlNet (0.25-0.4) purely for photographic
blending. See §5. If you must synthesise strokes from pixels (e.g. photo-of-part → sketch), use
ControlNet **scribble/HED** rather than lineart; learnt line extraction (Informative Drawings,
[paper] 2203.12691) is photogenic but drops short edges — the opposite of what a dimensioned part
sketch needs.

**(d) Inpainting**
**SDXL inpainting** (OpenRAIL++, mature, cheap, good at textured background) or **Z-Image-Turbo +
Fun-ControlNet inpainting mode** (Apache-2.0, newer). `FLUX.1-Fill-dev` is technically the best
filler but is **non-commercial** — usable for research ablations only. In practice, inpainting is
only needed to *remove* a hallucinated object from a background plate; never to "repair" a part.

---

## 3. Geometric fidelity

### 3.1 What the evidence says about counts surviving generation

- **Diffusion models do not count, and scale does not fix it.** *Demystifying Numerosity in
  Diffusion Models* [paper, 2510.11117, Oct 2025] builds count-controlled benchmarks and reports
  **20.0 % counting accuracy on GrayCount250** and **74.8 % on NaturalCount6** for state-of-the-art
  models (FLUX and GPT-4o named in the abstract). Their diagnosis is the important part: models
  "rely heavily on the noise initialization rather than the explicit numerosity specified in the
  prompt", and noise priors are biased toward particular counts. Their remedy — injecting
  count-aware layout into the noise prior — lifts accuracy to 85.3 % / 86.3 %. **85 % is not a
  geometry guarantee.** If you generate 40 000 images at 85 %, ~6 000 are wrong.
- **Enumeration fails outside the subitizing range and the error is category-dependent**
  [paper, 2402.03328]: T2I and VQA systems alike mis-report small numbers of objects, and the error
  distribution depends on the object class. For a corpus of small parts (washers, holes, tabs) that
  is the worst case.
- **Layout conditioning is a soft prior, by the publisher's own words.** FLUX 3's card states:
  "reference images anchor content, **they do not lock structure**"; "Boxes guide placement and
  scale; **they do not constrain pixels to a hard mask**"; "an element can extend past its box, and
  **small requested elements may not appear**"; "Edits can change content outside the requested
  region" [card]. That is the most candid statement available from any vendor about img2img-style
  editing, and it directly contradicts the assumption behind "render + low denoise = same part".
- **ControlNet is a learned soft condition.** The paper evaluates FID and user preference for
  edge/depth/pose/segmentation conditioning; it does **not** measure counting or feature placement
  [paper, 2302.05543; the absence of a counting metric is [inferred] from reading the eval
  section]. ControlNet is much stronger than plain img2img — it is the right tool — but it is not a
  proof.
- **IP-Adapter is the wrong tool for this.** It injects a CLIP image embedding; there is no spatial
  correspondence at all [paper, 2308.06721]. Useful for "same *kind* of object", useless for "this
  exact part".

### 3.2 The ranked menu, with what each actually buys you

| Technique | Preserves hole count? | Preserves placement? | Preserves silhouette? | Cost |
|---|---|---|---|---|
| **Exact composite**: render mask + material recolour + generated background behind it | **Yes, by construction** | **Yes** | **Yes** | ~0 GPU (CPU only) |
| **Low-denoise img2img** (denoise ≤ 0.3, SDEdit [paper, 2108.01073]) | Probabilistically; deformations small but non-zero | Mostly | Mostly | 1 pass |
| **+ ControlNet canny/depth/normal** (weight 0.8-1.0) | Better than img2img alone; still unmeasured | Good | Good | 1 pass + CN |
| **Differential Diffusion** [paper, 2306.00950]: per-pixel change map | Yes, if the part's change-strength is set to 0 | Yes | Yes | needs a per-pixel strength map; community implementations only |
| **Inpaint background only** | **Yes** (part pixels are never sampled) | **Yes** | **Yes** | 1 pass |
| **IP-Adapter** | No | No | No | — |
| **txt2img from a description** | No (20 % on the hard benchmark) | No | No | cheapest |

The engineering conclusion: **the only method with a hard guarantee is masking**. Everything else
buys probability, and the probability must be measured, not assumed.

### 3.3 Recommended geometry-preserving recipe ("mask-first, diffusion-second")

1. **Render three things** from the same camera pose, per part:
   `rgb.png` (flat-shaded, single colour), `depth.exr`, `normal.png`, plus `mask.png` (the part
   silhouette, alpha from the render) and `edges.svg` (existing `render_labelled_svg`).
2. **Generate the background plate** with txt2img (FLUX.2-klein-4B or SANA), prompt includes the
   *camera* and *scene* but says nothing about the part. Optionally inpaint a shadow-shaped dark
   region where the part will sit.
3. **Re-light and re-material the part in image space, under the mask**: convert the flat render to
   a shaded image using the normal map and a random light rig (Lambert + Blinn specular + ambient
   occlusion from depth), assign a material family (PLA matte / PETG satin / anodised aluminium /
   steel), then add per-pixel noise, faint layer lines from the depth gradient (FDM artefact), and
   edge darkening.
4. **Composite** with a 1-2 px feather; add a contact shadow (blurred ellipse from the mask, offset
   along the light direction) and a soft ground gradient.
5. **Optional single low-denoise pass over the whole image** (SDXL, denoise 0.15-0.25, ControlNet
   canny 0.6 + depth 0.4 from the render) to unify grain, chromatic aberration, motion blur, and
   sensor noise. Then **re-impose the mask's interior** by alpha-blending back the pre-pass part
   pixels (a "geometry lock"): `out = plate*(1-mask) + lock*part_new*mask` where `part_new` is the
   composited part *before* the diffusion pass.
6. **Verify** (cheap, CPU): silhouette IoU against the render (≥0.90 after a homography fit);
   hole count via contour hierarchy / HoughCircles on the dark-inside-bright-outside test; Chamfer
   distance between render edges and Sobel edges inside the mask. Reject → reseed → retry, max 3.
   Log the reject rate; it is the corpus's real quality metric.

Steps 2-5 cost one A16 pass per image; steps 1, 3, 4, 6 are CPU and deterministic.

### 3.4 Known failure modes of synthetic-CAD-to-photo pipelines

Compiled from the papers above plus the industrial sim-to-real review [paper, 2605.30581] and
T-LESS [paper, 1701.05498], which exists precisely because texture-less industrial parts are the
hard case:

1. **Feature hallucination/omission** — extra or missing holes, fillets, slots, ribs (numerosity).
2. **Corner rounding and edge bowing** — diffusion priors prefer soft silhouettes; printed parts
   have crisp 90° corners.
3. **Invented surface detail** — "screws" and seams appear along edges that have none, especially
   at high ControlNet weight with a canny map from a low-res render.
4. **Material mismatch** — the model defaults to glossy injection-moulded plastic when the object
   is matte FDM PLA, and to brushed aluminium when it is printed; this is the single biggest
   distribution shift for a beginner's photo of a printed bracket.
5. **Studio-ification** — generation drifts toward product photography (white sweep, softbox,
   centred, shallow depth of field) rather than a clumsy phone snap. This is a *distribution*
   failure for a frozen vision tower trained on real snapshots.
6. **Scale ambiguity** — nothing in the pixels fixes absolute size; a bracket alone on a desk is
   dimensionless. If the tower is expected to ignore pixels for dimensions, that is fine; if any
   caption in training asserts a size, it is a label leak.
7. **Occlusion by clutter** — the very clutter that makes the image realistic can hide the feature
   the label depends on; measure "fraction of part mask visible" and floor it.
8. **Shadow/contact errors** — floating parts, double shadows (one from the render, one from the
   generated background) read as compositing artefacts.
9. **CAD-render provenance leakage** — visible tessellation, uniform ambient occlusion, perfectly
   straight anti-aliased edges. Low-denoise passes usually remove these, but then also remove the
   crispness you wanted; the balance is per-material.
10. **Render-count illusion** — the 2026 review's empirical anchor: "CAD render count alone does not
    close transfer; source-distribution design, detector capacity, and small real calibration can
    matter more" [paper, 2605.30581, abstract]. More synthetic images of the same distribution stop
    helping early; variety of *source distribution* (lighting, background, capture) is what moves
    the number.

---

## 4. Prompt synthesis

### 4.1 Structure

Generate the caption from the structured part spec, not from the CAD source. Every vendor that
ships a 2026 model also ships a caption expander, and says so in the same words: FLUX 3's card
requires a prompt upsampler on *every* request because the model "is trained on full scene
captions … a short prompt sent as typed gives generic output", and BFL publishes the system prompt
(`system_prompts.json`) for you to reuse [card]. The lesson generalises: **feed a full scene
caption, not a noun phrase.**

Recommended caption skeleton (one paragraph, 45-90 words, ordered as the vendor system prompts
order it — medium/style, scene, light/camera, subject attributes, position in frame):

```
<medium + capture>  casual smartphone photo, handheld, slight motion blur
<scene>             cluttered workbench / kitchen table / garage floor / cutting mat
<subject>           a matte black 3D-printed L-bracket, 4 mm walls, two countersunk holes in the
                    upright flange, one slot in the base, faint layer lines on the top surface
<placement>         resting on the mat, filling ~60 % of the frame, off-centre to the left
<light>             overcast window light from the right, soft shadow to the left, slight
                    overexposure in the top-left corner
<imperfections>     phone-camera noise, mild JPEG artefacts, slightly crooked framing
```

Rules that follow from the evidence:

- **Name topology, not dimensions.** "two countersunk holes in the upright flange" gives the tower
  the right *kind* of feature; "holes 27.5 mm apart" invites the model to draw something that looks
  like a dimension and is not one.
- **Say the capture device.** Without "smartphone photo", the model's prior pulls toward studio
  product shots (failure mode 5 in §3.4).
- **Say the material family** (matte PLA, satin PETG, bead-blasted aluminium). Material is what the
  diffusion pass is *for*; text is the cheapest way to control it.
- **Never put a number in the caption that the label will assert.** Any numeral the model renders
  will be wrong (§5.4), and any number in the caption risks a caption/label mismatch.

### 4.2 Using an LLM to expand spec → prompt

Use the same generator you already trust for CAD, or a small local model — a 4 B model is adequate
for caption expansion; the task is templated. Two guards: (i) validate the output against the spec
with a schema check (object kind present, feature list present, no numerals, no brand names);
(ii) keep the expansion deterministic per part (fixed seed, temperature 0.7 at most) so re-runs of
the corpus reproduce. Do not let the expander invent features — its output must be a *stylistic*
expansion, and the feature list must appear verbatim.

### 4.3 Negative prompts

Only usable where there is classifier-free guidance. **Z-Image-Turbo (8 NFE, CFG off) and other
distilled 4-8 step models ignore negative prompts** [card: the Turbo row has CFG marked ✗];
SD3.5/FLUX.1-dev/SDXL-with-CFG honour them. Configure per model; do not write one prompt template
that assumes both. A useful negative list when CFG is available:

```
text, watermark, logo, studio lighting, seamless white background, product photography,
3d render, CAD screenshot, wireframe, blueprint, cartoon, illustration, extra holes,
extra parts, floating object, blurry, low contrast, duplicate
```

Note the self-contradiction that trips people: "3d render, CAD screenshot, wireframe" fights the
render you are conditioning on. Keep them for txt2img backgrounds, drop them for img2img passes.

### 4.4 Seeds

- **Reproducibility**: `seed = H(part_id, variant_index) mod 2**31` — recorded in the receipt so any
  image can be regenerated byte-identically given the same model/driver versions.
- **Do not treat the seed as a geometry handle.** The numerosity paper shows the noise prior biases
  the count; that means seeds *change* counts, they do not *control* them. Seed sweeps are a way to
  generate diversity of layout, not a way to hit a target count.
- **Do** use seed × prompt rejection sampling as a cheap filter *after* the geometry check, not
  instead of it (accept only images whose hole count matches; expected yield ≈ 0.85 at best).

### 4.5 Varying camera, light, background, clutter without touching geometry

Parameterise the *render* for geometry-dependent variation and the *prompt* for everything else:

| Axis | Where it lives | Values |
|---|---|---|
| Camera height / tilt / distance | render (camera matrix) + caption | 20-70° elevation, 0.3-1.2 m distance, 0-25° roll |
| Focal length / FOV | render + caption | 24-35 mm equivalent (phone) — deliberately not 50 mm |
| Framing | render (crop) + caption | part occupies 35-75 % of frame; off-centre 0-40 % |
| Background | txt2img prompt + texture plate | workbench, cutting mat, desk, garage floor, kitchen table, cardboard |
| Clutter | txt2img prompt | calipers, loose screws, a mug, keyboard, tape roll, phone, cables |
| Lighting | relight in image space (§3.3 step 3) + caption | window/overcast, desk lamp warm, overhead cool, flash (harsh, specular) |
| Capture artefacts | post-process | noise σ 1-6, JPEG q 60-88, slight defocus, motion blur 0-3 px |
| Hands / partial occlusion | optional inpaint | 0-20 % of frames, mask from a hand-photo plate |

Keep a **per-part fixed** subset (camera pose, material family) for the eval split so the eval set
is not a random draw from the same jitter distribution as training.

### 4.6 Published recipes for photographic synthetic data of this kind

- **BlenderProc** [paper, 1911.01911] — modular procedural pipeline that renders "real looking
  images" with randomised lighting/camera/materials for CNN training. The canonical recipe for
  CAD→photo; use it as the reference for *domain randomisation design*, even if you render with a
  lighter tool.
- **REVISION** [paper, 2408.02231] — a 3D-rendering pipeline that generates spatially accurate
  synthetic images and *measurably improves* VLM spatial fidelity. The closest published analogue to
  "render the geometry, let the VLM learn from it".
- **SpatialVLM** [paper, 2401.12168] — synthetic spatial-VQA generation at scale from 3D assets; the
  methodology precedent for programmatic image+question generation.
- **CoSyn** [paper, 2502.14846] — code-guided synthetic multimodal data; the "render from code,
  keep the code as ground truth" pattern.
- **SynthRender / I-AsSET** [paper, 2602.21141] — industrial parts, guided domain randomisation,
  bidirectional sim-real evaluation; the only 2026 paper whose subject matter (industrial parts,
  CAD-derived assets) matches yours.
- **Learning From Design Procedure To Generate CAD Programs for Data Augmentation** [paper,
  2603.06894] — the *program* side of the same problem: synthetic augmentation to widen geometric
  complexity. Pair it with the image side.

---

## 5. Sketch synthesis (photo of a paper sketch)

### 5.1 The core decision: derive strokes from geometry, do not infer them

You already have exact hidden-line-removed SVG per view
(`partcraft/render.py::_view_group` → `getSVG(shape, {..., "showHidden": False})`). That gives a
**topologically exact** wireframe: every visible edge, no invented edges, no missing short edges.
That is strictly better than any edge detector run on a raster, and strictly better than asking
ControlNet-lineart to re-draw, because both of those *change the edge set* — the exact failure this
corpus cannot afford.

Ordered options, best first:

1. **SVG → raster → stylise** (recommended). Vector strokes survive arbitrary distortion; you can
   jitter geometry analytically.
2. **Canny/XDoG/HED on the shaded render** — loses low-contrast internal edges (a hole in a face of
   the same colour) and doubles edges where shading gradients are strong. Acceptable only for
   "scribble" style variants.
3. **Learned line drawing** (Informative Drawings [paper, 2203.12691], or ControlNet lineart) —
   produces beautiful, sparse, *editorial* drawings that drop exactly the short construction edges a
   part sketch needs. Use for style LoRAs, never for the dimensioned sketch.

### 5.2 Stroke-level stylisation recipe

All CPU, all deterministic given a seed (per-image cost in §8.4):

1. Rasterise SVG at 2-3× target resolution (resvg/cairosvg), keep it as a binary stroke mask.
2. **Wobble**: displace each stroke pixel by low-frequency Perlin noise (amplitude 1-3 px at 2×,
   wavelength 40-120 px) — this is what makes a straight CAD line read as hand-drawn.
3. **Overshoot / undershoot**: extend each open stroke segment 1-6 px past its endpoint, and start
   it 0-3 px before, per stroke.
4. **Redraw**: draw the whole stroke layer a second time with 0.5-2 px offset, 55-75 % opacity, and
   a different wobble seed (imitates going over a line twice).
5. **Pressure**: modulate stroke width along the stroke with a slow sine + noise (0.6-1.4×), and
   taper the last 10 % of each stroke.
6. **Ink character**: add a very small amount of blur (0.3-0.8 px) and per-stroke grey value
   (30-70 % black), plus occasional "ink pooling" at line intersections (dilate 1-2 px).
7. **Pencil shading (optional)**: low-frequency noise masked by distance-from-strokes, alpha 5-12 %.
8. **Paper**: procedural fibre noise (multi-octave value noise + a few long fibres) or a
   public-domain scan texture tiled with random offset/rotation; multiply the ink layer over it.
9. **Page warping**: random homography (keystone 2-6°, rotation ±4°, scale 0.9-1.1) plus a mild
   thin-plate spline for page curl; then a slight barrel distortion for phone-lens feel.
10. **Lighting**: linear gradient at a random angle (10-30 % amplitude) + a soft shadow from one
    edge (blurred, 20-40 px) + vignette.
11. **Capture**: defocus (Gaussian 0-1.2 px, sometimes directional), sensor noise σ 2-6, chromatic
    aberration 1-2 px at the edges, JPEG q 60-85.

This produces something that reads as "a phone photo of a sketch on paper" while every stroke is
traceable to a CAD edge. The best available evidence that a *generative* version of this is worse
is the same as §3: the model will re-draw the part, and it will get the feature count wrong.

### 5.3 If you want the model in the loop anyway

Use it only as a *finishing* pass: ControlNet **scribble** or **HED** (not lineart — lineart is
trained on clean digital line art and will re-synthesise crisp vector strokes), strength 0.25-0.4,
denoise ≤0.25, and keep the pre-pass ink layer to re-composite afterwards (§3.3 step 5). Budget for
a 5-15 % stroke-topology reject rate measured over 500 samples before you trust it.

### 5.4 Dimension numerals

A frozen vision tower that gets dimensions from text does not need *legible* numerals — it needs the
image to look like a dimensioned sketch (leader lines, ticks, arced arrows, a number-shaped blob at
the right place). That reframes the problem from "generate correct text" to "generate plausible
marks", which is solvable deterministically.

- **Model-drawn text is the wrong tool.** The entire sub-field of text rendering in diffusion
  (AnyText [paper, 2311.03054], TextDiffuser [paper, 2305.10855], GlyphControl [paper, 2305.18259])
  exists because base T2I models cannot render specified strings; they need glyph-conditioning
  modules. FLUX 3's own card concedes "text rendered may be inaccurate or subject to distortion"
  [card]. Z-Image advertises good bilingual text rendering [card] but "good" means plausible
  poster text, not `⌀3.4` on a leader line.
- **Font + composite is deterministic and controllable.** Render the measured value with a
  handwriting font (SIL OFL options: Caveat, Kalam, Patrick Hand, Architects Daughter), then per
  glyph: rotate ±6°, scale 0.9-1.1, shear ±3°, baseline drift 1-3 px, ink alpha 55-85 %, and a
  0.3-0.6 px blur. Draw along the leader line that `render_labelled_svg` already computes from
  measured geometry. Optionally degrade to pseudo-numerals (same bounding box, wrong glyphs) so the
  model can never read a dimension that contradicts the chat.
- **Decision rule**: composite, always. Keep the option of a model-drawn variant as an ablation only,
  and measure it with a VLM OCR check (does the captioner read the number back?) before using it at
  scale.

---

## 6. Real-photo eval strata (no photographer)

What the corpus needs: real photographs of (i) desk/hardware objects — servos, brackets, printed
parts, phones, tools; (ii) paper sketches with dimension annotations. The second has **no good
public corpus**; that part of eval must be hand-shot (a few dozen images) or accepted as synthetic.

| Dataset | Size | Relevant categories | Licence | Measured relevance | Role |
|---|---|---|---|---|---|
| **Open Images V7** | ~9 M images, 1.9 M boxed, 600 boxable classes, 16 M boxes | `Drill (Tool)`, `Hammer`, `Screwdriver`, `Wrench`, `Tool`, `Ruler`, `Power plugs and sockets`, `Mobile phone`, `Camera`, `Tripod`, `Computer keyboard`, `Computer mouse`, `Adhesive tape`, `Pen` | annotations CC BY 4.0; images "listed as having a CC BY 2.0 license" with an explicit no-warranty caveat [card] | **[measured]** in the validation split: Drill 1 box, Hammer 1, Screwdriver 3, Wrench 1, Ruler 16, Tool 135, Camera 153, Mobile phone 147. Union = 552 images | Phone/desk-clutter stratum only. Not a hardware stratum |
| **LVIS v1** | 164 k images (val: 19 809), 1203 categories | `bolt` 1953, `hinge` 811, `pipe` 786, `wall_socket` 620, `cellular_telephone` 575, `computer_keyboard` 562, `laptop_computer` 551, `camera` 493, `hook` 200, `motor` 149, `nut` 99, `wrench` 80, `screwdriver` 64, `pliers` 24, `hammer` 13 | annotation licence not stated in `lvis-api` README; images are COCO/Flickr — **verify before redistribution** | **[measured]** 2 332 val images carry ≥1 of the tool/part categories; 244 707 val annotations | **Primary real-photo hardware stratum** |
| **COCO (2017)** | 330 k images, 80 classes | `cell phone`, `laptop`, `keyboard`, `mouse`, `scissors`, `book`, `cup` | annotations CC BY 4.0 (commonly documented); images Flickr-licensed per image | small category overlap; val2017 is only 5 k images but dense | Clutter/background realism check |
| **Objectron** | ~15 k clips, ~4 M annotated images, 9 categories | books, bottles, cameras, cereal boxes, chairs, cups, laptops, shoes, bikes | **C-UDA-1.0** (computational-use licence — allows ML training, restricts redistribution) [card] | object-centric video, real capture, geo-diverse (10 countries) | "Object on a surface" framing realism; phone-camera look |
| **BOP** (T-LESS, YCB-V, ITODD, LM-O, …) | dozens of scenes; T-LESS 30 texture-less industrial objects, ~37 k train + 10 k test images per BOP release | industrial brackets/connectors, clamps, tools, screwdriver, drill | per-dataset: T-LESS **CC BY 4.0**, YCB-V **MIT** (per HF mirrors), ITODD separate agreement [card/paper] | **the only stratum with real photos *and* CAD ground truth**, i.e. the only place you can score hole counts on real images | **Ground-truth-capable eval** for brackets |
| **MVTec AD** | 5 354 images, 15 categories, pixel-precise defect masks | industrial parts: metal nut, screw, bracket-like classes, grid, leather, tile | **CC BY-NC-SA 4.0** — not allowed for commercial purposes [card] | real close-ups, controlled lighting | Research-only ablation; not shippable evidence |
| **Google Scanned Objects** | ~1 030 household objects, turntable photos + meshes | household items, not hardware | CC BY 4.0 (per HF mirrors) | real photos with meshes | Pose/appearance sanity, not hardware |
| **Wikimedia Commons** | 100 M+ files | servos, brackets, 3D printers, printed parts, breadboards — searchable by category | **per-file**: CC0 / CC BY / CC BY-SA / PD only; attribution required for CC BY(-SA) | the only practical source for "3D-printed part" photos | Best-effort maker stratum; needs a per-file licence audit and attribution table |
| **Thingiverse / Printables photo sections** | large | printed parts in the wild | **unclear**; uploads carry per-thing CC licences but site ToS restrict crawling | — | **Do not use** without legal review |

**Filtering recipes**

- *LVIS*: `pip install lvis`, load `lvis_v1_val.json`, keep images whose annotations include the
  hardware category set above, then require ≥1 annotation with `area > 0.02 * image_area` and
  `not occluded`. Yields ~2 300 val images (≈12 k if you use the train split, same code).
- *Open Images*: join `oidv7-class-descriptions-boxable.csv` name → id, filter the boxable
  validation/test annotation CSVs on the 13 names above, drop `IsGroupOf=1` and `IsDepiction=1`,
  require `XMax-XMin > 0.1`. Yields ~550 val images.
- *BOP*: use the per-dataset `test` splits (all real), take the RGB + `scene_gt.json` poses +
  CAD models; re-render the CAD at the ground-truth pose and score the generated photo against the
  real one (silhouette IoU, hole count on both).
- *Wikimedia*: query the API by category (`Category:3D_printing`, `Category:Servos`,
  `Category:Mounting_brackets`), filter `license` ∈ {cc0, cc-by-*, public domain}, store the
  attribution string with each image.

---

## 7. What an eval should actually measure

Because the tower is frozen and dimensions come from chat, the eval question is *not* "is the photo
photorealistic". It is:

1. **Kind recognition** — does the trained model's frozen tower place the image near real photos of
   the same object kind? (Nearest-neighbour distance in tower embedding space, real vs synthetic.)
2. **Topology transfer** — does the *program* the model writes get the feature count and placement
   right when the image is the only signal for topology? This is the only end-to-end metric that
   matters, and it is measurable on your own harness.
3. **Robustness to capture variation** — same part, 20 render/photograph variants; variance of
   program correctness across variants.
4. **Real-vs-synthetic gap** — metric (2) computed on real photos (BOP/Commons strata) minus on
   synthetic; report the *difference*, never the synthetic number alone.

---

## 8. Throughput on one A16 die

### 8.1 Method (be sceptical of the absolute numbers, trust the ratios)

No published A16 diffusion benchmark was found (§10, item 1). Estimates are anchored on a
mid-range consumer card with a similar memory regime and scaled by both bandwidth (200/360 ≈ 0.55
vs RTX 3060 12 GB) and fp16 tensor throughput (≈18/51 ≈ 0.35), i.e. a factor of **≈0.45× an RTX
3060**, which is itself anchored on the widely reported ~1 it/s for SDXL at 1024². Vendor
statements ("sub-second on H800", "under a second end-to-end") are consistent with this once you
apply the ~17× bandwidth and ~55× FLOP gap between an H800 and one A16 die.

Treat every number below as **±50 %** and run a 100-image timing calibration on day one before
committing to a corpus size.

### 8.2 Estimates, 1024², batch 1, one A16 die

| Model | Steps | s / image | images / hour | Notes |
|---|---:|---:|---:|---|
| SANA 1.6 B | 20 | 8-12 | 300-450 | ~4-5 GB; batch 4 |
| FLUX.2-klein-4B | 4 | 10-15 | 240-360 | ~13 GB, batch 1-2 |
| SDXL + Lightning/Hyper LoRA | 4-8 | 8-14 | 250-450 | best throughput/quality on the SDXL branch |
| SDXL | 25 | 40-60 | 60-90 | ~8 GB, batch 2-4 → 1.2-1.6× throughput |
| SD3.5 Medium | 30 | 55-80 | 45-65 | ~9 GB |
| Z-Image-Turbo | 8 | 15-25 | 145-240 | ~14-15 GB bf16 → batch 1 only; Q8 GGUF ~7 GB if you need headroom |
| Z-Image-Turbo + Fun-ControlNet-Union (lite) | 8 | 20-32 | 110-180 | +1.9 GB weights |
| FLUX.1-schnell (Q8 GGUF) | 4 | 30-45 | 80-120 | dequant overhead on sm_86 |
| FLUX.1-dev fp8-weights (dequantised) | 20 | 90-150 | 24-40 | not recommended |

### 8.3 Batching, precision, headroom

- **Batching** helps modestly because these workloads are memory-bound at 1024²: expect 1.2-1.6×
  throughput at batch 2 for SDXL-class models, and **no** batching at all for Z-Image-Turbo bf16
  (weights ~12.3 GB of 15). If throughput matters more than quality, SDXL at batch 3 + Lightning
  beats a single-image 6 B model.
- **fp16 vs fp8**: fp8 is unavailable as a *speed* path on sm_86 (§1). Use fp16 for SDXL (with
  `madebyollin/sdxl-vae-fp16-fix` to avoid VAE NaN) and **bf16 for FLUX/Z-Image** families — their
  VAEs are bf16-native and fp16 flux VAEs are a known source of black/NaN outputs.
- **Headroom at 1024²** for the recommended stack: SDXL + union ControlNet ≈ 10-11 GB peak of 15
  (VAE decode spikes ~1.5-2 GB; use tiling if you batch). Z-Image-Turbo + ControlNet bf16 ≈ 14-15 GB
  — i.e. *at* the limit; the Q8 GGUF route leaves ~6 GB and makes batching possible.
- **Skip `enable_model_cpu_offload`** on a 6 vCPU box: PCIe-bound offload costs more than it saves
  once the model fits.

### 8.4 Corpus arithmetic (40 000 images)

| Path | GPU s/img | GPU hours | Cost @ $0.471/h |
|---|---:|---:|---:|
| Pure sketch branch (SVG → CPU stylise, no diffusion) | 0 | 0 | **$0** (CPU: ~0.3 s/img ≈ 3.3 CPU-hours on 6 vCPU) |
| Sketch branch + one low-denoise finishing pass (SDXL img2img, denoise 0.2 ≈ 6 steps) | 12 | 133 | $63 |
| Photo branch, mask-first (txt2img background 12 s + finishing pass 15 s) | 27 | 300 | **$141** |
| Photo branch, fully generative (Z-Image + ControlNet 8 steps, 25 s) + 40 % rejects | 35 | 389 | $183 |
| Same with SDXL 25-step passes (30 s + 50 s) | 80 | 889 | $419 |

The conclusion is that **compute is not the constraint** — 40 k images is roughly one to two
GPU-days and a few hundred dollars. The constraint is the CPU-side verification and the human
review of what the checker cannot see.

### 8.5 Is the sketch-degradation half viable on CPU?

Yes, comfortably. All operations in §5.2 are raster/vector ops on 1024-1536 px images: SVG
rasterisation (~30 ms), wobble/overshoot/redraw (~60 ms), paper composite (~120 ms), homography +
spline warp (~60 ms), noise/JPEG (~40 ms) ⇒ **~0.3 s/image/core**, i.e. ~15-20 images/s on the 6
vCPU box, or **40 k images in well under an hour**. No diffusion is needed in that branch at all if
you accept a "clean digital-paper" look; the expensive finishing pass is a quality knob.

---

## 9. Recommended pipeline (concrete)

```
per part spec
  ├─ (CPU) CadQuery → shape
  │     ├─ render.py → orthographic SVG (hidden lines removed)      → sketch strokes
  │     ├─ render rgb/depth/normal/mask from 1-3 camera poses        → photo branch
  │     └─ measurement labels (already computed)                     → dimension text
  │
  ├─ SKETCH BRANCH (CPU only, $0 GPU)
  │     1. SVG → 2× raster
  │     2. wobble / overshoot / double-draw / pressure / ink pooling
  │     3. composite measured numerals with OFL handwriting font, per-glyph jitter
  │        (option A: real values; option B: pseudo-numerals, same box, unreadable)
  │     4. paper texture + homography + page curl + shadow + vignette
  │     5. camera: defocus, noise σ2-6, CA, JPEG q60-85
  │     6. optional finishing pass: SDXL img2img denoise 0.15 / lineart CN 0.3
  │        then re-composite the ink layer
  │
  └─ PHOTO BRANCH (A16)
        1. txt2img background plate (FLUX.2-klein-4B, 4 steps, cfg 1.0,
           prompt = §4.1 skeleton with an empty-subject slot)
        2. (optionally) inpaint a dark shadow blob where the part will sit
        3. relight/re-material the part in image space from normal+depth+material sampler
        4. composite with 1-2 px feather + contact shadow + ground gradient
        5. optional unifying pass: Z-Image-Turbo + Fun-ControlNet
           (canny 0.5 / depth 0.5, control_context_scale 0.6) 8 steps,
           OR SDXL + xinsir union (canny 0.8) denoise 0.25
        6. geometry lock: alpha-blend the pre-pass part pixels back over the mask interior
        7. QA gate: silhouette IoU ≥ 0.90, hole count match, edge Chamfer ≤ τ,
           part-mask visibility ≥ 0.6 → accept / reseed (max 3) / drop
        8. post: noise, JPEG, vignette, slight color cast
```

**Concrete settings**

| Knob | Sketch branch | Photo branch |
|---|---|---|
| Model | none (optional SDXL-img2img) | bg: FLUX.2-klein-4B; finish: Z-Image-Turbo + Fun-ControlNet-Union-2.1 (or SDXL + xinsir union) |
| Steps | — / 6 (denoise 0.15) | 4 (bg) / 8 (finish) |
| CFG / guidance | — / 5.0 | 1.0 (FLUX.2-klein-4B `guidance_scale=1.0` [card]); Z-Image-Turbo wants `guidance_scale=0.0` — it is distilled for CFG-off [card] |
| ControlNet weight | — / lineart 0.3 | canny 0.5, depth 0.5 (or gray 0.7) |
| `control_context_scale` | — | 0.5-0.7 (higher = stiffer; the card warns it causes artefacts above ~1.0) |
| Denoise | 0.10-0.20 | 0.25-0.35 |
| Resolution | 1024-1536 (sketch photos are often rotated/cropped) | 1024², then random crop to 896-1024 |
| Precision | — | fp16 (SDXL, with fp16-fix VAE) / bf16 (FLUX, Z-Image) |
| Batch | — | 1 (Z-Image bf16), 2-3 (SDXL) |
| Seed | `H(part_id, view, variant)` | `H(part_id, variant)` |

**Licence ledger for the recommended stack**: FLUX.2-klein-4B Apache-2.0; Z-Image-Turbo Apache-2.0;
Z-Image Fun-ControlNet Apache-2.0; xinsir ControlNet++ Apache-2.0; SDXL OpenRAIL++-M (commercial,
use-restrictions); SD3.5 Community (free <$1 M ARR, register). Nothing in the recommended path is
non-commercial, unlike FLUX.1-dev / FLUX.2-dev / FLUX.3 / FLUX.1-Fill / SDXL-Turbo / Qwen-Image-2.1.

---

## 10. Claims we could not verify

1. **No published A16 diffusion throughput measurement was found.** The s/image table in §8 is a
   scaled estimate (±50 %), not a measurement. Nothing in NVIDIA's A16 documentation, TechPowerUp's
   entry, or the benchmark sites searched reports images/second. **Action**: run a 100-image timing
   calibration per model on day one and replace §8.2 with measured values.
2. **The A16 slice topology is assumed, not confirmed.** "15 GB usable" is consistent with one
   16 GB ECC die of the four-die board, but a provider could be exposing something else (vGPU
   profile, MIG-like split, or a pooled board). Confirm with `nvidia-smi -L` / `nvidia-smi -q`.
3. **fp8 tensor-core availability on sm_86** is stated from architecture generation (FP8 E4M3
   tensor cores ship with Ada/Hopper), not from a page we fetched in this session.
4. **ControlNet does not preserve hole counts — asserted, not measured.** We found no paper that
   measures feature-count fidelity for ControlNet, Differential Diffusion, or low-denoise img2img on
   CAD renders. The claim that masking is the only hard guarantee is [inferred] from the numerosity
   results plus the FLUX 3 card's explicit statement that references do not lock structure. This is
   the single most important unmeasured assumption in this note, and the reject-rate measurement in
   §3.3 step 6 is how to settle it.
5. **No published recipe exists for "synthetic phone photo of a 3D-printed part".** The closest
   published work is industrial (SynthRender/I-AsSET, 2602.21141) and rendering-based VLM data
   (REVISION, SpatialVLM). The specific recipe in §3.3 is engineering, not literature.
6. **COCO and LVIS annotation licences.** Open Images states its terms on its own page; COCO's
   terms page is JavaScript-only and we could not retrieve the text, and `lvis-api`'s README does not
   state a licence. Both are commonly described as CC BY 4.0 annotations over Flickr-licensed
   images; **verify before any redistribution**.
7. **No public corpus of real paper sketches with dimension annotations** was found. Blog-scale
   examples exist; no licensed dataset. Eval for that branch must be hand-shot (tens of images) or
   accepted as synthetic.
8. **HiDream-O1's "#8 on Artificial Analysis T2I Arena"** and other arena placements are vendor
   claims from model cards; we did not open the arena. Same for Z-Image's Elo claim.
9. **"Sub-second inference"** claims (Z-Image-Turbo on H800, FLUX.2-klein "under a second") are
   vendor statements at unspecified resolutions and hardware; the §8 scaling is our reconciliation,
   not their measurement.
10. **Qwen-Image-2.1's Qwen Research License** was read from the card's frontmatter
    (`license_name: qwen-research`, link to `LICENSE`); the licence text itself was not retrieved.
    Treat as non-commercial until a human reads it.
11. **Material/appearance realism of composited parts vs generated parts** is untested. The
    mask-first pipeline is geometrically exact but may look *too* clean under a frozen tower; that
    risk is real and should be measured (kind-recognition embedding distance, §7.1) before the full
    corpus run.

---

## 11. Published evidence on the real-versus-synthetic gap

So that the transfer claim can be stated honestly.

| Study | Setting | Finding relevant here |
|---|---|---|
| *Is synthetic data from generative models ready for image recognition?* [paper, 2210.07574, ICLR'23] | T2I-generated images for classification (zero/few-shot, pretraining) | Synthetic data helps most as **augmentation on top of real data**; synthetic-only pretraining leaves a gap, attributed to a *diversity* gap as much as a fidelity gap. |
| *Synthetic Data from Diffusion Models Improves ImageNet Classification* [paper, 2304.08466] | Fine-tune on real, then train on real+synth | Reports gains from synthetic augmentation, but the best configuration always keeps real data in the mix. |
| *REVISION* [paper, 2408.02231] | 3D-render synthetic images to improve VLM spatial reasoning | Rendering-based synthetic data **measurably improves** VLM spatial fidelity — the closest positive result to "render geometry, teach the VLM". |
| *SpatialVLM* [paper, 2401.12168] | Synthetic spatial VQA from 3D assets | Large-scale programmatic synthetic data yields real gains in 3D/spatial reasoning; the methodology precedent for programmatic image+label generation. |
| *Prior Availability in Industrial Visual Sim-to-Real* [paper, 2605.30581, 2026 review] | Industrial CAD-render → real transfer, anchored on T-LESS/BOP, MVTec AD, VisA | **"CAD render count alone does not close transfer; source-distribution design, detector capacity, and small real calibration can matter more."** The single most useful sentence for planning: more renders of the same distribution do not buy transfer. |
| *SynthRender / I-AsSET* [paper, 2602.21141, 2026] | Industrial parts, guided domain randomisation, bidirectional sim-real | Structured domain randomisation with a real-image evaluation protocol; the paper's contribution is the *evaluation* discipline as much as the renderer. |
| *Towards Sim-to-Real Industrial Parts Classification with Synthetic Dataset* [paper, 2404.08778] | 17 industrial objects | Quantifies the gap for a small industrial object set — closest published analogue to "bracket corpus". |
| *Learning From Design Procedure To Generate CAD Programs for Data Augmentation* [paper, 2603.06894, 2026] | CAD *program* augmentation | Synthetic program diversity transfers to CAD generation quality; the code-side twin of this corpus. |
| *Text-Printed Image* [paper, 2512.03463] | Text-only supervision via rendered text images | Shows a synthetic-image route can substitute for real image supervision in LVLM fine-tuning, with a measurable but non-zero gap. |

**How to state the claim.** Defensible: *"We train on synthetic images whose geometry is
composited from the CAD kernel, and we measure the transfer gap on a real-photo stratum
(BOP/LVIS/Commons). Prior work shows synthetic-to-real transfer for recognition and spatial
reasoning improves when synthetic data is mixed with real data and the source distribution is
diverse (REVISION, SpatialVLM, 2304.08466), and that render *count* alone does not close the gap
(2605.30581)."* Not defensible: *"synthetic images are equivalent to photos"*, or any number
reported only on synthetic data.

---

## 12. Sources

**Model cards / licences (accessed 2026-11-29)**
- FLUX 3 Image Klein — https://huggingface.co/black-forest-labs/flux-3-image-klein (5.6 B transformer, Qwen3-VL-4B TE, 16/50 steps, 31 GB bf16 @1024 on B200, FLUX Kommunity License, "reference images anchor content, they do not lock structure")
- FLUX.2 [dev] — https://huggingface.co/black-forest-labs/FLUX.2-dev (32 B, FLUX Non-Commercial License)
- FLUX.2 [klein] 4B — https://huggingface.co/black-forest-labs/FLUX.2-klein-4B (Apache-2.0, ~13 GB, 4 steps)
- FLUX.2 [klein] 9B — https://huggingface.co/black-forest-labs/FLUX.2-klein-9B (non-commercial)
- FLUX.1 [dev] / [schnell] — https://huggingface.co/black-forest-labs/FLUX.1-dev, .../FLUX.1-schnell (non-commercial / Apache-2.0)
- Z-Image-Turbo — https://huggingface.co/Tongyi-MAI/Z-Image-Turbo (6 B, 8 NFEs, fits 16 GB, Apache-2.0)
- Z-Image-Turbo-Fun-ControlNet-Union-2.1 — https://huggingface.co/alibaba-pai/Z-Image-Turbo-Fun-Controlnet-Union-2.1 (Apache-2.0; canny/depth/pose/MLSD/HED/scribble/gray; inpaint mode; 8-step distilled; 1.9 GB lite)
- Qwen-Image — https://huggingface.co/Qwen/Qwen-Image (Apache-2.0, 20.4 B); Qwen-Image-2.1 — https://huggingface.co/Qwen/Qwen-Image-2.1 (Qwen Research License, 7.1 B)
- HiDream-I1 — https://huggingface.co/HiDream-ai/HiDream-I1-Full (MIT, 17.1 B); HiDream-O1-Image — https://huggingface.co/HiDream-ai/HiDream-O1-Image (MIT, 8.8 B)
- Lumina-Image-2.0 — https://huggingface.co/Alpha-VLLM/Lumina-Image-2.0 (Apache-2.0)
- Chroma1-HD — https://huggingface.co/lodestones/Chroma1-HD (Apache-2.0, 8.9 B)
- Playground v2.5 — https://huggingface.co/playgroundai/playground-v2.5-1024px-aesthetic (Playground v2.5 Community License)
- SDXL base 1.0 — https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0 (OpenRAIL++-M); SDXL-Turbo — https://huggingface.co/stabilityai/sdxl-turbo (sai-nc-community)
- SD3.5 medium/large/large-turbo — https://huggingface.co/stabilityai/stable-diffusion-3.5-medium (Stability AI Community License; https://stability.ai/community-license-agreement: free below US$1 M ARR)
- ControlNet++ SDXL union — https://huggingface.co/xinsir/controlnet-union-sdxl-1.0 (Apache-2.0)
- SANA 1.6 B / SANA-Sprint — https://huggingface.co/Efficient-Large-Model/Sana_1600M_1024px_diffusers (Apache-2.0)
- FLUX.1 ControlNet Union — https://huggingface.co/InstantX/FLUX.1-dev-Controlnet-Union; FLUX.1-Fill — https://huggingface.co/black-forest-labs/FLUX.1-Fill-dev (non-commercial)

**Hardware**
- NVIDIA A16 product page — https://www.nvidia.com/en-us/data-center/products/a16-gpu/ (4×16 GB ECC, 4×200 GB/s, 250 W, PCIe Gen4 x16)
- TechPowerUp A16 PCIe — https://www.techpowerup.com/gpu-specs/a16-pcie.c3794 (GA107GL ×4, 1280 cores, 1755 MHz, 128-bit)

**Papers**
- ControlNet, arXiv:2302.05543 · IP-Adapter, arXiv:2308.06721 · SDEdit, arXiv:2108.01073 ·
  Differential Diffusion, arXiv:2306.00950 · GLIGEN, arXiv:2301.07093 · GenEval, arXiv:2310.11513
- Demystifying Numerosity in Diffusion Models, arXiv:2510.11117 · Visual Enumeration Remains
  Challenging for Multimodal Generative AI, arXiv:2402.03328
- Informative Drawings, arXiv:2203.12691 · AnyText, arXiv:2311.03054 · TextDiffuser, arXiv:2305.10855 ·
  GlyphControl, arXiv:2305.18259
- BlenderProc, arXiv:1911.01911 · T-LESS, arXiv:1701.05498
- Prior Availability in Industrial Visual Sim-to-Real (review), arXiv:2605.30581 ·
  SynthRender / I-AsSET, arXiv:2602.21141 · Sim-to-Real Industrial Parts Classification, arXiv:2404.08778
- Is synthetic data from generative models ready for image recognition?, arXiv:2210.07574 ·
  Synthetic Data from Diffusion Models Improves ImageNet Classification, arXiv:2304.08466
- REVISION, arXiv:2408.02231 · SpatialVLM, arXiv:2401.12168 · CoSyn, arXiv:2502.14846 ·
  Text-Printed Image, arXiv:2512.03463
- Text-to-CadQuery, arXiv:2505.06507 · CAD-Coder, arXiv:2505.19713 · Ortho2CAD, arXiv:2607.08891 ·
  Learning From Design Procedure (CAD data augmentation), arXiv:2603.06894

**Datasets**
- Open Images V7 facts & figures — https://storage.googleapis.com/openimages/web/factsfigures_v7.html;
  class list — https://storage.googleapis.com/openimages/v7/oidv7-class-descriptions-boxable.csv;
  val boxes — https://storage.googleapis.com/openimages/v5/validation-annotations-bbox.csv
- LVIS — https://www.lvisdataset.org/, annotations `lvis_v1_val.json` (https://dl.fbaipublicfiles.com/LVIS/lvis_v1_val.json.zip)
- COCO — https://cocodataset.org/
- Objectron — https://github.com/google-research-datasets/Objectron (C-UDA-1.0)
- BOP — https://bop.felk.cvut.cz/datasets/
- MVTec AD — https://www.mvtec.com/company/research/datasets/mvtec-ad (CC BY-NC-SA 4.0)
- Wikimedia Commons licensing — https://commons.wikimedia.org/wiki/Commons:Licensing
- Google Scanned Objects — https://registry.opendata.aws/google-scanned-objects/
