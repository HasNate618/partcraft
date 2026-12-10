# Running PartCraft locally: GGUF builds, context, and vision

Everything here was measured on a laptop RTX 4060 (8 GB) with the NixOS `llama.cpp` CUDA build,
serving the fine-tuned weights. The GPU box used for training and benchmarking is gone; this is the
local path a user would take.

## What was built

| file | size | tensor layout | loads here |
| --- | ---: | --- | --- |
| `gguf/partcraft-cad-q8_0.gguf` | 4.48 GB | split (`ssm_beta` + `ssm_alpha`) | yes |
| `gguf/partcraft-cad-q4_k_m.gguf` | 2.71 GB | split | yes |
| `gguf/partcraft-q8_0.gguf` | 4.48 GB | fused (`ssm_beta_alpha`) | no |
| `gguf/partcraft-q4_k_m.gguf` | 2.74 GB | fused | no |
| `gguf/mmproj-BF16.gguf` | 0.68 GB | vision tower, from `unsloth/Qwen3.5-4B-GGUF` | yes |

The fused files were the first conversion, from `llama.cpp` master. The installed runtime predates
that change: it looks for `blk.N.ssm_beta.weight` and `blk.N.ssm_alpha.weight`, while master's
converter writes one `blk.N.ssm_beta_alpha.weight`. Two runtime generations, one file format.

## Building a GGUF that the installed runtime accepts

Three things had to be true, and only the third is obvious:

1. **Convert with the master converter** (the Qwen3.5 architecture support is recent).
2. **Split the shared inputs.** In `conversion/qwen.py`, `Qwen3_5TextModel._SHARED_INPUT_MERGES`
   concatenates `ssm_beta` and `ssm_alpha` into one tensor, and the same for `attn_qkv_gate`.
   Setting it to `()` emits the pre-fusion layout the installed runtime expects. The master loader
   accepts either; the older one accepts only this.
3. **Force `no_mtp`.** The checkpoint's config declares `Qwen3_5ForConditionalGeneration`, which
   bypassed the converter's "this text model has no MTP head" guard, so it wrote
   `qwen35.block_count = 33` for a 32-layer model and the runtime asked for `blk.32.attn_norm`.
   Forcing `self.no_mtp = True` writes 32 and the file loads.

```bash
python convert_hf_to_gguf.py models/sft-v2-bf16 --outfile pc-f16.gguf --outtype f16
llama-quantize pc-f16.gguf pc-q8_0.gguf Q8_0        # 11.7 s
llama-quantize pc-f16.gguf pc-q4_k_m.gguf Q4_K_M    # 63.4 s
```

## Serving

```bash
export LD_LIBRARY_PATH=/run/opengl-driver/lib   # without this the CUDA build reports a stub driver
llama-server -m gguf/partcraft-cad-q4_k_m.gguf \
  --mmproj gguf/mmproj-BF16.gguf \
  -ngl 99 -c 32768 -np 1 --jinja \
  -a qwen3.5-4b-cad --host 127.0.0.1 --port 11434
```

`LD_LIBRARY_PATH` is not optional on NixOS: `llama-server` otherwise prints
`failed to initialize CUDA: CUDA driver is a stub library` and silently falls back to CPU.

## Context

The model declares `max_position_embeddings = 262144`. What fits on an 8 GB card is different:

| context | quant | VRAM | result |
| ---: | --- | ---: | --- |
| 8,192 (4 slots) | Q8_0 | 4.9 GB | works |
| 32,768 (1 slot) | Q8_0 | 5.6 GB | works |
| 65,536 (1 slot) | Q8_0 | 6.6 GB | works |
| 131,072 (1 slot) | Q8_0 | — | `failed to allocate buffer for kv cache` |

Qwen3.5 is hybrid — 24 Gated DeltaNet layers and 8 full-attention layers — so only the attention
layers pay KV per token. That is why 64k costs 1.7 GB instead of tens of gigabytes, and why the
ceiling is the card rather than the model.

## Throughput

One greedy run each, same prompt, 32k context, 1 slot:

| quant | tok/s | VRAM |
| --- | ---: | ---: |
| Q8_0 | 41.1 | 5.6 GB |
| Q4_K_M | 47.9 | 3.9 GB |

The two runs produced different programs (201 vs 92 tokens), so compare throughput, not wall time.
These are single observations on a laptop GPU, not a benchmark.

## Vision

The base Qwen3.5-4B is vision-capable (`vision_config`, `image_token_id` 248056), but **this
fine-tune is not**: the adapter was merged through `Qwen3_5ForCausalLM`, producing 426 tensors with
no `visual.*` entries, and the training corpus contains **0 rows mentioning images**.

The projector is a separate file, so it can still be attached:

```
loaded multimodal model, 'gguf/mmproj-BF16.gguf'
```

and it does work. Asked to describe a rendered part, the model answered correctly — *"circular
outline with a smaller concentric circle inside… rectangular outline with internal lines suggesting
the thickness of the walls"* — and, given the system prompt, wrote a fenced CadQuery program for it
in 9.3 s.

Two things follow from that, and they matter:

* **Thinking must be off for image requests.** Without `chat_template_kwargs: {"enable_thinking":
  false}` the model reasons into `reasoning_content` and returns empty `content`; with it, the
  answer is immediate. Text-only requests still emit some reasoning but do return a program.
* **Vision quality is the base model's, not PartCraft's.** The program written from the cap render
  extruded a solid cylinder and never cut the bore or the thread. The LoRA overwrote every layer
  that consumes image embeddings and was never trained to use them.

So the mmproj makes the *server* multimodal. It does not make the *model* competent at images, and
no claim in the model card should imply otherwise.

## What is not measured

* **Quantisation quality.** No quant has been scored against the evaluation bank. The parametric
  slice is 48 cases and about ten minutes locally; until that exists, `bf16 37.7% / 38.8%` is the
  only supported number and Q8/Q4 quality is unknown.
* **The dashboard with images.** `partcraft/web` sends text-only messages and does not pass
  `chat_template_kwargs`, so the app can run against this server but cannot attach a photo yet.
