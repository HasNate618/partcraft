# Training on a rented 2×A16

The whole run on a box that costs $0.942/h. Every command is in the order it has to run, and each
one either proves something or is a prerequisite for the next. Nothing here is a suggestion: the
two failure modes this document exists to prevent are (a) discovering an unusable environment after
paying for an hour of it, and (b) training for twelve hours against a kernel that quietly produces
orthogonal gradients.

Read `docs/research/finetune-run-1.md` for what the last rental actually cost, and
`docs/reviews/v2-dataset-and-plan-review.md` ("Hardware Sizing Addendum") for why 2×16 GB is the
ceiling.

## 0. What the second card buys

| | 1×A16 | 2×A16 |
|---|---|---|
| Throughput | ~237 tok/s/card measured (run 1; 948,800 tokens in 7,992 s over 2 epochs) | ~2× that, via DDP |
| Context | 32768 fits 93.4% of rows, 49152 fits 98.9% | **identical** |
| Weights per card | 4-bit 4B, ~2.5 GiB | **identical** |

DDP gives each rank a full replica and a different batch. It splits neither the model nor the
sequence, so a plain run's `max_length` is the same number whether one card is plugged in or two.

### The 4k-to-64k ceiling, and the one switch that moves it

The memory that limits `max_length` is the checkpointed layer inputs — one `[seq, 2560]` bf16
tensor per layer, `seq × 2560 × 2 × 32` bytes:

The cleaned corpus (`data/sft/corpus-v2-clean.jsonl`, 2,578 rows, 37.60M tokens) fits **98.9% at
49,152** and 93.4% at 32,768. Use 32768 as the default and 49152 if a row must not be dropped; 64k
and above is no longer needed. The corpus is generated, not tracked: `scripts/clean_corpus.py`
rebuilds it and writes `corpus-v2-clean.manifest.json`, which pins the sha256 a run should quote.
The table below is the general memory budget if a future corpus grows again.

| max_length | checkpointed inputs | one layer's recompute | weights + ctx | total |
|---|---|---|---|---|
| 8192 | 1.3 GiB | ~0.5 | 3.3 | ~5.1 GiB |
| 16384 | 2.7 GiB | ~0.9 | 3.3 | ~6.9 GiB |
| 24576 | 4.0 GiB | ~1.4 | 3.3 | ~8.7 GiB |
| 32768 | 5.4 GiB | ~1.8 | 3.3 | ~10.5 GiB |
| 65536 | **10.7 GiB** | ~5 | 3.3 | **~19 GiB — does not fit** |

`--offload-activations` moves those inputs to host memory until the backward pass needs each one.
That removes almost the whole first column, so 64k lands at roughly **8.3 GiB and fits on one
card** — which also means the second card stays a throughput card instead of being spent on
context. The trade is a pass over PCIe: about 0.9 s per step at 64k against a step measured in
minutes. Verify it rather than trust it:

```bash
python scripts/preflight_gpu.py --base models/Qwen3.5-4B --lengths 32768,49152 --offload
```

Anything that still does not fit is retried with offload and both rows are kept, so the table shows
the plain OOM point and the offloaded ceiling side by side.

**The other route is context parallelism**, and it is not a flag. fla implements GDN context
parallelism (`fla/ops/cp/`, alias KCP) that partitions the sequence across ranks and all-gathers
`(S_ext, M)` affine state summaries to reconstruct each rank's true initial state. It requires
Ampere or newer and uses TF32x3 there, so an A16 (sm_86) qualifies, and at 64k it would land near
11.2 GiB per rank. What it lacks is wiring: `transformers`' Qwen3.5 class threads no `cp_context`
into its 24 Gated Delta Net layers or its causal conv, so using it means patching the modeling code
and building a custom loop, plus a CP-versus-single-card gradient check to prove the boundary-state
exchange. Offload reaches the same 64k with none of that and keeps DDP. Prefer offload; reach for
KCP only if the second card must buy context rather than throughput.

Neither matters for the corpus in hand: its longest row is ~51.6k tokens and 98.9% fit at 49152, so
65536 buys the last 28 rows for a large amount of padding. Use it if a future corpus has rows that
long — the dry run in step 5 is what tells you.

## 1. Provision

Vultr plan **`vcg-a16-12c-120g-32vram`**, $0.942/h, Ubuntu 24.04 — two A16 16 GB dies, 12 vCPU,
120 GB RAM. From `docs/research/finetune-run-1.md`: L40S is not deployable under the account cap and
A40/A100 are over it, so this is the shape the credits reach.

```bash
nvidia-smi -L            # expect two "NVIDIA A16", 16 GB each
nvidia-smi --query-gpu=power.limit --format=csv
```

The rented die is capped at **62.5 W** (measured 59.9 W draw under full load in run 1). That cap,
not the model, is why tok/s is what it is. Budget wall clock from the preflight measurement, not
from a spec sheet.

## 2. Install — pinned, and `fla` is the pin that matters

```bash
sudo apt-get update && sudo apt-get install -y git python3.12-venv build-essential
git clone <your-fork> PartCraft && cd PartCraft

python3.12 -m venv .venv-train
. .venv-train/bin/activate
pip install -U pip wheel

# sm_86 is Ampere; any cu12x wheel covers it. Record what you actually got.
pip install torch --index-url https://download.pytorch.org/whl/cu126
pip install -e '.[train]'

# fla 0.6.0 pins fla-core==0.6.0 and needs transformers>=5.6.2,<6. Install it last so the
# resolver cannot hand you an older transformers that 0.6.0 refuses.
pip install "transformers>=5.6.2,<6"
pip install "flash-linear-attention==0.6.0"

pip freeze > requirements-train.lock.txt   # the record of this box; commit the one that worked
```

**Never 0.5.2.** It is the release where `chunk_gated_delta_rule` returns bf16 gradients with a
layer-0 cosine of about **−0.07** against the PyTorch reference on Ampere — non-deterministic
between identical runs, and it raises nothing
([fla-org/flash-linear-attention#1598](https://github.com/fla-org/flash-linear-attention/issues/1598)).
The reporter confirmed 0.6.0 is fine on H200 and explicitly did **not** test anything after 0.5.2 on
Ampere, which is why the gate below measures it rather than trusting the version number.

```bash
python -c "import importlib.metadata as m; print(m.version('flash-linear-attention'))"   # 0.6.0
```

## 3. Weights

```bash
python -c "from huggingface_hub import snapshot_download; \
  snapshot_download('Qwen/Qwen3.5-4B', local_dir='models/Qwen3.5-4B')"
```

Not `huggingface-cli`: current `huggingface_hub` ships the `hf` entry point and no longer installs
that name. `snapshot_download` comes in with transformers, so it is already there, and it needs no
`git-lfs` the way a clone would.

~8 GB. Point every later command at `models/Qwen3.5-4B` so nothing re-downloads mid-run, and so the
tokenizer and chat template under test are the exact files that were measured.

## 4. Preflight — the gate

Cheap half first: card, sm_86, fla version, and both Gated Delta Net parity checks. About three
minutes and no training.

```bash
python scripts/preflight_gpu.py \
  --base models/Qwen3.5-4B \
  --rows data/sft/corpus-v2-clean.jsonl \
  --skip-smoke \
  --json results/preflight-parity.json
```

Then the QLoRA steps, at the lengths this run will actually use:

```bash
python scripts/preflight_gpu.py \
  --base models/Qwen3.5-4B \
  --rows data/sft/corpus-v2-clean.jsonl \
  --steps 3 --lengths 32768,49152 \
  --json results/preflight.json
```

The defaults are `--steps 20 --lengths 8192,16384,24576,32768,65536`, which is about 3.5 hours and
$3.30 — measuring 8192/16384/24576, which this run never trains at, and 65536, which buys the last 28
rows for a large amount of padding. Three steps at the two lengths that matter give the same peak
VRAM and tok/s in about ten minutes.

Under two ranks, the same gate measures what training will actually do to each card — two
processes, two 4-bit models, two sets of activations, one NCCL pair:

```bash
torchrun --nproc_per_node=2 scripts/preflight_gpu.py \
  --base models/Qwen3.5-4B \
  --rows data/sft/corpus-v2-clean.jsonl \
  --lengths 32768,49152 \
  --json results/preflight-ddp.json
```

**Exit codes.**

| code | meaning | what to do |
|---|---|---|
| 0 | usable | continue |
| 1 | unusable | stop; the JSON names the check that failed |
| 2 | degraded — correct but slower | you asked for `--fla-fallback reference`; expect ~2.9× |

If `fla grad parity` fails, the fallback is transformers' own `torch_chunk_gated_delta_rule`: the
reference path, no code change, and about **2.9× slower** (0.74 s against 0.26 s per forward and
backward in #1598). Take it deliberately:

```bash
pip uninstall -y flash-linear-attention        # transformers falls through automatically
python scripts/preflight_gpu.py ... --fla-fallback reference   # exits 2, not 0
```

Re-check the projected hours it prints before starting: 2.9× on a metered box turns a $11 run into
~$32.

**What to read in `results/preflight.json`:**

- `runs[].peak_gib` — the largest that fits is the `max_length` you own;
- `runs[].tokens_per_second` — the only rate worth planning from;
- `projections[]` — 2,500 rows × 2 epochs at that rate, for 1 and 2 cards.

## 5. Dry run — free, and decides `max_length`

CPU only. No device, no rental needed; run it again whenever the corpus changes.

```bash
python scripts/train_lora.py \
  --rows data/sft/corpus-v2-clean.jsonl \
  --base models/Qwen3.5-4B \
  --out /tmp/dry \
  --dry-run --max-length 32768
```

Prints `rows`, `dropped`, `tokens`, `longest` and `retained_fraction` for each budget from 8192 to
24576. A row longer than the budget is **dropped whole**, never truncated — truncation is what
amputated the system prompt in run 1. Pick the smallest budget with `dropped` at or near zero.

The corpus as it stands: 2,578 rows, 37.60M tokens, longest ~51.6k — 93.4% retained at 32768 and
98.9% at 49152. Re-run this the moment the corpus is rebuilt; the numbers move every time.

## 6. Train

One card:

```bash
python scripts/train_lora.py \
  --rows data/sft/corpus-v2-clean.jsonl \
  --base models/Qwen3.5-4B \
  --out adapters/r32 \
  --load-4bit --loss-chunk 256 \
  --max-length 32768 \
  --rank 32 --alpha 64 \
  --epochs 2 --grad-accum 8
```

Two cards, same command under `torchrun`. Each rank takes its own card from `LOCAL_RANK`:

```bash
torchrun --nproc_per_node=2 scripts/train_lora.py \
  --rows data/sft/corpus-v2-clean.jsonl \
  --base models/Qwen3.5-4B \
  --out adapters/r32 \
  --load-4bit --loss-chunk 256 \
  --max-length 32768 \
  --rank 32 --alpha 64 \
  --epochs 2 --grad-accum 8
```

Above 32768, add `--offload-activations`. It prints what it moved after the first step; a line that
says it moved nothing means the hooks never fired and the memory is not being saved.

`--load-4bit` and `--loss-chunk` are not optional on 16 GB: the vocabulary is 248,320 tokens, so a
full-length fp32 logits tensor at 4096 positions is ~12 GB on its own. Do **not** pass `--merged`
to a `torchrun` invocation — both ranks would merge into the same directory.

Watch the line `peak vram after step 1` in the first minute. If it is within ~1 GiB of the card,
lower `--max-length` now rather than at hour four.

## 7. Merge, on one card

```bash
python scripts/train_lora.py \
  --rows data/sft/corpus-v2-clean.jsonl \
  --base models/Qwen3.5-4B \
  --out adapters/r32 \
  --merge-only \
  --merged merged/qwen35-partcraft-bf16
```

It merges into `AutoModelForCausalLM` — the class training loaded — and refuses to write a checkpoint
when the merge changed fewer tensors than the adapter adapts, the failure mode being a merge that
looks successful and ships the base model plus a fragment. `--multimodal` is the opt-in for
`Qwen3_5ForConditionalGeneration` if you ever need `visual.*` in the checkpoint itself.

Merging runs on the CPU (`--merge-device`, default `cpu`): it needs two bf16 copies of the base at
once, which is 16 GiB on a card with 15. Expect it to take seconds, not minutes.

Merging into the bf16 base is required: merging into the NF4 weights folds dequantisation error into
every adapted weight.

## 8. Export GGUF

Conversion and quantization are **CPU** work. Nothing here needs the GPU, which is why this step can
run on the box in the last minutes of the rental, or at home afterwards (see the note below).

```bash
git clone https://github.com/ggml-org/llama.cpp ../llama.cpp
cmake -S ../llama.cpp -B ../llama.cpp/build && cmake --build ../llama.cpp/build -j \
  --target llama-quantize llama-server

python scripts/export_gguf.py \
  --merged merged/qwen35-partcraft-bf16 \
  --out-dir out \
  --llama-cpp ../llama.cpp \
  --mmproj ../models/mmproj/*mmproj*.gguf
```

Use the script, not `convert_hf_to_gguf.py` directly. It applies the two converter patches, dumps the
f16 file it just produced and refuses to quantize it when the block count or the ssm tensor layout is
wrong, copies the stock projector beside the quants, and records the llama.cpp revision it used in
`out/export.manifest.json`. Every one of those checks is a step that is easy to skip by hand and
expensive to skip in practice: a bad conversion loads and then answers nonsense.

**The stock projector, unchanged from base** — the tuned model is not trained on images, so it must
not get a tuned projector:

```bash
python -c "from huggingface_hub import snapshot_download; snapshot_download( \
  'lmstudio-community/Qwen3.5-4B-GGUF', allow_patterns=['*mmproj*'], local_dir='../models/mmproj')"
```

**Converting at home instead.** The merged bf16 directory is the durable artifact; the quants are
derived. Download `merged/` once (~8.5 GB) and this whole step runs on a laptop afterwards, for free,
whenever you want another quant or a newer llama.cpp — no GPU needed, no second rental. The working
set is about 24 GB of disk (merged 8.5 + f16 8.5 + Q8_0 4.3 + Q4_K_M 2.6), and `model-f16.gguf` can
be deleted once the quants exist.

## 9. Serve and check it loads

Two servers, one per card — the box is billed for both:

```bash
../llama.cpp/build/bin/llama-server \
  -m out/model-q8_0.gguf \
  --mmproj out/*mmproj*.gguf \
  -c 32768 -ngl 99 --jinja --parallel 2 \
  --host 0.0.0.0 --port 8080

CUDA_VISIBLE_DEVICES=1 ../llama.cpp/build/bin/llama-server \
  -m out/model-q8_0.gguf \
  --mmproj out/*mmproj*.gguf \
  -c 32768 -ngl 99 --jinja --parallel 2 \
  --host 0.0.0.0 --port 8081
```

`export_gguf.py` names the quants `model-q8_0.gguf` and `model-q4_k_m.gguf`, and copies the stock
projector into the same directory.

**Match precision across the pair you are comparing.** Base f16 against tuned bf16 (both ~8 GB, both
fit one card) or base Q8_0 against tuned Q8_0. Base Q8_0 against tuned bf16 mixes two changes and
cannot attribute the difference. The base quants come from the same script:

```bash
python scripts/export_gguf.py --merged models/Qwen3.5-4B --out-dir out-base \
  --llama-cpp ../llama.cpp --mmproj ../models/mmproj/*mmproj*.gguf
```

`-c 32768` matches the `max_length` trained at. `--jinja` is what makes llama-server use the
checkpoint's own chat template, which is the same one the mask was verified against. `--mmproj`
points at the **stock** Qwen3.5 projector, copied into the export directory by step 8; the merged
checkpoint is text-only by design, and the vision tower rides in beside it rather than inside it.

## 10. Pilot: measure what a case costs

Eval is not free and it is not small. Sampling 400 corpus rows through the real tokenizer gives
**8,565 generated tokens per case at the median, 10,515 at the mean** (p90 20,303, max 48,807) — that
is reasoning, tool-call arguments and summary across every turn. A full 363-case pass is **3.82M
generated tokens**.

Decode on an A16 is bandwidth-bound, so the cost depends on the arm. Measure it before choosing the
split rather than trusting the estimate:

```bash
python scripts/run_arm.py --cases data/cases/eval-v2/prompts.jsonl \
  --name pilot-base --agent-loop --max-calls 4 --limit 10 \
  --endpoint http://127.0.0.1:8080/v1 --model base --workers 4
```

Ten cases costs about $0.10 and answers two questions at once: does the base model loop on greedy
decoding (Run 1's failure mode), and what is the real tok/s at 32k context. Then the same command
with `--name pilot-bf16 --model partcraft` against the merged bf16 server.

**Serve both cards.** The box is $0.942/h whether one card is busy or two, so run a `llama-server`
per card and `--workers 4`. That roughly halves wall clock at identical dollars, and every number
below assumes it.

## 11. Eval: the split follows the measurement

Eval budget is whatever training left — about **$17** after 2 epochs ($42), the preflight ($0.50) and
the pilot ($0.20). Per-case cost is `tokens x $0.942 / (3600 x tok/s x 2 cards)`, so at the measured
`T` tok/s:

| measured bf16 tok/s | $/case | 4 arms x N cases | eval cost |
|---|---|---|---|
| 18 | 0.076 | 95 | $14 |
| 22 | 0.063 | 115 | $17 |
| 30 | 0.046 | 155 | $17 |
| 40 | 0.034 | 210 | $17 |

The base arm is cheaper — it fails fast and writes shorter answers — and Q8_0/Q4_K_M are cheaper per
token than bf16, so the four-arm row above is a slight overestimate.

If the pilot lands below 15 tok/s, spend the budget on the claim that matters instead: bf16 against
base on the full 363-case bank, and the quantized arms on 60 cases each just to show the drop.

```bash
python scripts/run_arm.py \
  --cases data/cases/eval-v2/prompts.jsonl \
  --name partcraft-bf16-agent \
  --agent-loop --max-calls 4 \
  --endpoint http://127.0.0.1:8080/v1 \
  --model partcraft \
  --workers 4
```

Add `--limit N` for the subset the table gives you. `--endpoint` needs the `/v1` suffix: the client
appends `/chat/completions` itself.

`--max-tokens` defaults to 65536. llama-server with `-c 32768` accepts it, vLLM answers HTTP 400
because prompt plus completion exceeds the window — pass `--max-tokens 16384` if you point this at
vLLM.

Decoding settings must be identical across arms or the comparison is between two different
questions. If either arm loops, run **both** with `--repetition-penalty 1.05`, or Qwen3.5's thinking
sampling (`--temperature 0.6 --top-p 0.95`).

Score on `data/cases/eval-v2/prompts.jsonl`, the 363-case five-slice bank (identical case ids to the
five separate files). It is the only set verified to be disjoint from the training corpus:
`data/cases/v2_strat60.jsonl` is **56 of 56 inside `corpus-v2-clean.jsonl`**, so scoring on it
measures memorisation, and `data/cases/eval.jsonl` is Run 1's bank from a different id namespace —
its overlap check proves nothing either way.

`--agent-loop` is what makes the score mean anything: the v2 corpus trains a two-tool agent, and
the single-turn runner asks for one fenced program under a different system prompt, so a v2 model
scored without it fails on a contract it never saw. Run every arm — base, bf16, Q8_0, Q4_K_M — with
the flag and the same `--max-calls`.

Run the base model as a separate arm over the same cases — the pair is the only comparison that
means anything, and `scripts/compare_arms.py` is what prices it. The 11 refusal cases inside the
bank are reported by `refusal_report.py`; they are not wins or losses.

**Eval has to finish before the box is destroyed.** It needs the GPU: this repo's test machine has
no CUDA device, and 3.82M tokens through a CPU at 32k context is weeks. The bf16 merged directory is
what you keep — the GGUF quants can be rebuilt from it anywhere (step 8).

## 12. Shut it down

```bash
# copy adapters/, merged/, out/, results/ and the preflight JSON off the box first
python -m partcraft.dump            # if you want the evidence bundle rebuilt
```

The A16 is $0.942/h whether or not a step is running, so this is the one step that costs money for
nothing. `merged/` is the part worth keeping: every quant is derived from it, and step 8 can rebuild
them anywhere.

## Appendix: what to re-run when something changes

| Change | Re-run |
|---|---|
| new corpus | step 5 (dry run) before anything paid |
| `transformers` or `fla` upgrade | step 4, parity half only |
| different card or provider | step 4 in full, with `--expect-sm` |
| `max_length` increase | step 4 with a smoke run at that length |
| merge or export change | steps 7–9, then one eval case to confirm the projector attaches |
| more cases, same model | step 11 alone, at home if the merged weights are downloaded |
