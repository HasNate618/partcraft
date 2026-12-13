---
license: apache-2.0
base_model: Qwen/Qwen3.5-4B
tags:
  - cad
  - cadquery
  - gguf
  - tool-calling
  - agent-loop
  - 3d-printing
  - code-generation
pipeline_tag: text-generation
language:
  - en
---

# PartCraft v2: Qwen3.5-4B that writes CadQuery in an agent loop

[![GitHub](https://img.shields.io/badge/GitHub-PartCraft%20repo-181717?logo=github&logoColor=white)](https://github.com/HasNate618/partcraft)
[![Dataset](https://img.shields.io/badge/Hugging%20Face-Dataset%20(PartCraft%20v2)-FFD21E?logo=huggingface&logoColor=black)](https://huggingface.co/datasets/hasnate/partcraft-cad)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue)](LICENSE)
[![Format](https://img.shields.io/badge/Format-GGUF%20Q8_0%20%7C%20Q4_K_M-orange)](#files)

![Three held-out prompts with their renders: a wall-mounted coat peg, an open desk box, and a round spacer for a 5 mm bolt](assets/hero-v3.png)

I fine-tuned `Qwen/Qwen3.5-4B` to turn a plain-English 3D-printing request into a
runnable [CadQuery](https://cadquery.readthedocs.io/) program. The model works
through two tools provided by the harness: `build(program)` executes a complete
program and returns a verdict from the CAD kernel, and `edit(old, new)` replaces
one passage and rebuilds. It must call `build` before answering, so a finished
answer is a program that already ran.

Each run is judged without another model. CadQuery/OpenCascade executes the
program in a subprocess, the resulting solid is measured (watertightness,
bounding box, volume), and a pinned PrusaSlicer profile decides whether it
prints. Full write-up, harness code and training scripts are in the
[PartCraft repository](https://github.com/HasNate618/partcraft).

## Results

Frozen held-out bank of 150 cases (79 casual, 71 dimensioned), disjoint from the
training prompts. Q8_0 GGUF, thinking on, temperature 0.6 / top_p 0.95 /
top_k 20, at most 4 tool calls per case, one attempt.

| arm | executes | print-ready (e2e) | geometry (e2e, scored cases only) |
|---|---:|---:|---:|
| Base Qwen3.5-4B | 2.7% (4/150) | 2.7% (4/150) | 0.0% (0/146) |
| This model | 53.3% (80/150) | 48.3% (72/149) | 10.1% (9/89) |
| Teacher (DeepSeek V4.1 Flash) | 88.0% (132/150) | 85.1% (126/148) | 37.5% (18/48) |

Execution improved by 50.7 points over base (79 wins, 3 losses; exact McNemar
p = 3.8e-20; paired bootstrap 95% CI [+42.0, +59.3] points). The failure profile
changed with it. Base mostly invents API calls (96 cases). The tuned model gets
the API right and fails later, usually by producing an invalid solid (32 cases).

![Stacked bars of the 150 held-out cases per arm: the base model executes 4 and mostly fails by
inventing or misusing the CadQuery API; epoch 2 executes 80 and its remaining failures are mostly
invalid solids](assets/failures.png)

Geometry rates rest on thin evidence. Only 19 of the 71 dimensioned cases carry
dimensional checks for this model, and no casual case does, so treat the
geometry column as a small-sample signal. Execution and print-ready cover the
whole bank. Raw output is in [`eval/compare.txt`](eval/compare.txt), the frozen
bank in [`eval/cases-150.jsonl`](eval/cases-150.jsonl), and the arm settings in
[`eval/`](eval/).

A stage-2 model was also trained (on-policy rejection sampling from this
checkpoint, 430 rows) and evaluated on the same bank at 44.0% execution. That
arm ran on rented hardware behind a different serving setup, so the gap to
53.3% cannot be attributed to the model alone. It is listed in
`compare.txt` for the record and is not part of this repo, whose weights are
the epoch-2 checkpoint above.

## Run it

The checkpoint expects a client that executes `build`/`edit` and returns the
verdicts. Single-shot chat completion is outside its training format and scores
much lower.

```bash
llama-server -m qwen3.5-4b-partcraft-cad-Q8_0.gguf \
  -ngl 99 -c 49152 --jinja --parallel 2 \
  --host 127.0.0.1 --port 8080
```

To reproduce the table: thinking on, temperature 0.6, top_p 0.95, top_k 20,
presence_penalty 0.0, max tokens 65,536, `max_calls: 4`, `max_attempts: 1`
(see [`eval/arm-tuned-q8.json`](eval/arm-tuned-q8.json)).

## Files

| file | what it is |
|---|---|
| `qwen3.5-4b-partcraft-cad-Q8_0.gguf` | 4.48 GB. The quantisation used for the results above. |
| `qwen3.5-4b-partcraft-cad-Q4_K_M.gguf` | 2.74 GB. Same weights at 4-bit; not scored on this bank. |
| `chat_template.jinja`, `tokenizer*.json`, `config.json`, `generation_config.json` | Tokenizer and config files from the merged checkpoint. |
| `adapter/` | The epoch-2 LoRA adapter (`adapter_model.safetensors` sha256 `9dd1937b…7745`, plus config/tokenizer). `base_model_name_or_path` in its config is `Qwen/Qwen3.5-4B`, so `PeftModel.from_pretrained` resolves it directly. Merge it with the repo's `--merge-only` path to reproduce the GGUFs. |
| `eval/` | Frozen 150-case bank, comparison output, arm settings. |
| `provenance/` | Corpus manifest, export manifest, training environment pin. |

SHA-256 hashes are in [`SHA256SUMS.gguf`](SHA256SUMS.gguf).

## Training in brief

LoRA (r=32, alpha=64, all-linear) on a 4-bit Qwen3.5-4B backbone, 2 epochs at
24,576 tokens of context. The corpus is 2,578 curated agent-loop transcripts
(6,641 training targets) where every accepted program passed the same
execute/measure/slice funnel used for scoring. Rows longer than the context
budget were dropped whole rather than truncated. Loss used a custom chunked
cross-entropy so the 248k vocabulary did not need a full logits tensor in
memory. The adapter was merged text-only (no vision tower), exported to GGUF
with llama.cpp `--no-mtp`, and verified at 32 blocks before quantising.
Details and the corpus manifest are in [`provenance/`](provenance/).

## Vision is available but unused

Qwen3.5-4B is vision-capable. This fine-tune is not: the adapter was merged
through the text-only causal-LM class, so the checkpoint carries no `visual.*`
tensors and cannot see anything on its own.

Vision is still an option rather than a rebuild. Attaching the base model's
projector (for example `mmproj-BF16.gguf` from `unsloth/Qwen3.5-4B-GGUF`) next
to these GGUFs loads as a multimodal server, with the text-only LoRA weights
riding on top. Nothing in this release was trained or measured with images, so
treat any image result as the base tower's prior rather than this fine-tune's
skill. In one smoke test during v1, a render of a threaded cap produced a
program that ran but extruded a plain cylinder and never cut the bore or the
thread, which is the right level of expectation for an untuned path.

The interesting use is not image input for its own sake. Every attempt already
writes `part.png`, so a vision-enabled variant could look at its own render
before submitting and catch a part that measures correctly but looks wrong. The
harness produces that image today; nothing consumes it. Treat this as an
unmeasured direction, not a feature.

## Limitations

One connected solid per part. Multi-body assemblies are out of scope and get
refused. The model is text-only, with no vision weights in this checkpoint
(see above: the base projector can be attached, but it is untrained for this
task). It
needs the `build`/`edit` harness to be useful, and the programs it writes should
run inside that subprocess executor, which guards against accidents rather than
adversarial code. Print-ready means it slices under one pinned PrusaSlicer
profile on a 250 x 210 x 210 mm bed, not that someone printed it.

Apache-2.0. Base model `Qwen/Qwen3.5-4B` is also Apache-2.0.
