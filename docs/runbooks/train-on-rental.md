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
huggingface-cli download Qwen/Qwen3.5-4B --local-dir models/Qwen3.5-4B
```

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

Then the full gate, 20 QLoRA steps at every candidate length, with the real optimizer:

```bash
python scripts/preflight_gpu.py \
  --base models/Qwen3.5-4B \
  --rows data/sft/corpus-v2-clean.jsonl \
  --json results/preflight.json
```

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

## 8. Export Q8_0 GGUF

```bash
git clone https://github.com/ggml-org/llama.cpp && cd llama.cpp
cmake -B build -DGGML_CUDA=ON && cmake --build build -j --target llama-quantize llama-server

python convert_hf_to_gguf.py ../merged/qwen35-partcraft-bf16 \
  --outfile ../out/partcraft-bf16.gguf --outtype f16
./build/bin/llama-quantize ../out/partcraft-bf16.gguf ../out/partcraft-q8_0.gguf Q8_0
```

Then the stock projector, unchanged from base — the tuned model is not trained on images, so it must
not get a tuned projector:

```bash
huggingface-cli download lmstudio-community/Qwen3.5-4B-GGUF \
  --include "*mmproj*" --local-dir ../models/mmproj
```

## 9. Serve and check it loads

```bash
./build/bin/llama-server \
  -m ../out/partcraft-q8_0.gguf \
  --mmproj ../models/mmproj/*mmproj*.gguf \
  -c 32768 -ngl 99 --jinja \
  --host 0.0.0.0 --port 8080
```

`-c 32768` matches the `max_length` trained at. `--jinja` is what makes llama-server use the
checkpoint's own chat template, which is the same one the mask was verified against. `--mmproj`
points at the **stock** Qwen3.5 projector, copied into the export directory by step 8; the merged
checkpoint is text-only by design, and the vision tower rides in beside it rather than inside it.

## 10. Eval

The eval drives the CadQuery loop, so it also needs the CAD toolchain, which `-e '.[train]'` already
installed as base dependencies. Run the arm against the running server:

```bash
python scripts/run_arm.py \
  --cases data/cases/eval-v2/eval.jsonl data/cases/eval-v2/open.jsonl \
          data/cases/eval-v2/sampled-template.jsonl data/cases/eval-v2/sampled-human.jsonl \
          data/cases/eval-v2/refusal.jsonl \
  --name partcraft-q8_0-agent \
  --agent-loop --max-calls 4 \
  --endpoint http://127.0.0.1:8080/v1 \
  --model partcraft \
  --workers 2
```

`--endpoint` needs the `/v1` suffix: the client appends `/chat/completions` itself.

`--max-tokens` defaults to 65536. llama-server with `-c 32768` accepts it, vLLM answers HTTP 400
because prompt plus completion exceeds the window — pass `--max-tokens 16384` if you point this at
vLLM.

Before spending hours on 363 cases, run `--limit 10` on the base model and on the tuned one. Run 1
looped forever on greedy decoding without a repetition penalty, and a thinking model is more prone
to it, not less. If either loops, run both arms with `--repetition-penalty 1.05`, or Qwen3.5's
thinking sampling (`--temperature 0.6 --top-p 0.95`) — both arms, or the comparison is void.

Score on `data/cases/eval-v2/`, the 363-case five-slice bank. It is the only set verified to be
disjoint from the training corpus: `data/cases/v2_strat60.jsonl` is **56 of 56 inside
`corpus-v2-clean.jsonl`**, so scoring on it measures memorisation, and `data/cases/eval.jsonl` is
Run 1's bank from a different id namespace — its overlap check proves nothing either way.

`--agent-loop` is what makes the score mean anything: the v2 corpus trains a two-tool agent, and
the single-turn runner asks for one fenced program under a different system prompt, so a v2 model
scored without it fails on a contract it never saw. Run every arm — base, bf16, Q8_0, Q4_K_M — with
the flag and the same `--max-calls`, or the comparison is between two different questions.

Run the base model as a separate arm over the same cases — the pair is the only comparison that
means anything, and `scripts/compare_arms.py` is what prices it.

## 11. Shut it down

```bash
# copy adapters, merged weights, GGUF, preflight JSON and results/ off the box first
python -m partcraft.dump            # if you want the evidence bundle rebuilt
```

The A16 is $0.942/h whether or not a step is running.

## Appendix: what to re-run when something changes

| Change | Re-run |
|---|---|
| new corpus | step 5 (dry run) before anything paid |
| `transformers` or `fla` upgrade | step 4, parity half only |
| different card or provider | step 4 in full, with `--expect-sm` |
| `max_length` increase | step 4 with a smoke run at that length |
| merge or export change | steps 7–9, then one eval case to confirm the projector attaches |
