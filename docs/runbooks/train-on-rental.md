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

| | 1xA16 | 2xA16 |
|---|---|---|
| Throughput | ~237 tok/s/card measured (run 1); 267.5 measured on the v2 stack | ~2x that, via DDP -- measured at 260 tok/s/card |
| Context | 24,576 is the measured ceiling | **identical** |
| Weights per card | 4-bit 4B, 3.1 GiB allocated | **identical** |

DDP gives each rank a full replica and a different batch. It splits neither the model nor the
sequence, so `max_length` is the same number whether one card is plugged in or two. DDP buys
throughput, never context.

### The context ceiling, as measured on the box

These are measurements from `vcg-a16-12c-120g-32vram` (15.36 GB per card, 14.6 GiB usable), not
estimates. Every row was a fresh process, because an OOM in one length leaves memory behind and
poisons the next:

| max_length | flag | result |
|---|---|---|
| 32,768 | none | OOM, peak 13.75 GiB |
| 28,672 | none | OOM, peak 14.18 GiB |
| 24,576 | none | OOM |
| 32,768 | `--park-checkpoints` | OOM in backward |
| **24,576** | **`--park-checkpoints`** | **fits: 11.21 GiB peak, 267.5 tok/s** |

Two different things consume memory, and only one of them can be moved off the card.

**The checkpointed layer inputs** are one `[seq, 2560]` bf16 tensor per layer, `seq x 2560 x 2 x 32`
bytes -- 5.0 GiB at 32768. They are stored by `ctx.save_for_backward` inside the checkpoint
function, which **`torch.autograd.graph.saved_tensors_hooks` does not see**. That is why
`--offload-activations` recovered 0.7 GiB of a 5 GiB problem: measured, it does almost nothing while
checkpointing is on. `--offload-checkpoints` rewires each layer's `_gradient_checkpointing_func`
instead, reaches the inputs directly, and drops the forward peak from 13.75 to **7.49 GiB**.

**One layer's recompute** is what is left, and it cannot be moved: the MLP at 32768 needs
`gate` + `up` + `silu(gate) * up`, about 1.8 GiB, plus their gradients, all at once inside the
backward pass. That is the allocation that fails at 32768 with parking on. Chunking the MLP along
the token axis would cut it to ~0.45 GiB and is the only route to 32768 without sequence
parallelism.

```bash
python scripts/preflight_gpu.py --base models/Qwen3.5-4B --rows data/sft/corpus-v2-clean.jsonl \
  --steps 3 --lengths 24576 --park-checkpoints --skip-model-parity --no-offload-retry
```

`--skip-model-parity` matters: the parity check loads a bf16 4B model (8.6 GiB) to compare fla
against the reference, and on a 14.6 GiB card that OOMs and leaves the block allocated. Any length
measured after it inherits the damage. Run parity on its own, in its own process.

**The other route is context parallelism**, and it is not a flag. fla implements GDN context
parallelism (`fla/ops/cp/`, alias KCP) that partitions the sequence across ranks and all-gathers
`(S_ext, M)` affine state summaries. It requires Ampere or newer and uses TF32x3 there, so an A16
qualifies. What it lacks is wiring: transformers' Qwen3.5 class threads no `cp_context` into its 24
Gated Delta Net layers or its causal conv, so using it means patching the modeling code, building a
custom loop, and proving the boundary-state exchange with a CP-versus-single-card gradient check --
while giving up the 2x DDP throughput. Reach for it only if 24,576 is genuinely not enough.

### What the corpus gives up at each length

| max_length | rows kept | share | trained tokens |
|---|---|---|---|
| 16,384 | 1,555 | 60.3% | 10.62M |
| 20,480 | 1,900 | 73.7% | 14.52M |
| **24,576** | **2,204** | **85.5%** | **17.17M** |
| 28,672 | 2,326 | 90.2% | 18.66M |
| 32,768 | 2,408 | 93.4% | 20.04M |

At 24,576, **14.5% of rows are dropped**, which is above `check_drops`' 10% refusal threshold, so
the run needs `--allow-drops` -- deliberately, knowing the number, not as a way round the check.
The dropped rows are the ones carrying aborted-turn pairs at the 15% sample rate; lowering that
rate would recover them if more rows were ever needed.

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

Cheap half first: card, sm_86, fla version, and both Gated Delta Net parity checks. No training.

**Run parity in its own process.** It loads a bf16 4B model (8.6 GiB) to compare fla against the
reference implementation, and on a 14.6 GiB card that can OOM. The OOM path does not free the model,
so every length measured afterwards in the same process is measured against a poisoned card. This
is not hypothetical: it produced two false "does not fit" rows before it was found.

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
  --steps 3 --lengths 24576 \
  --park-checkpoints --skip-model-parity --no-offload-retry \
  --json results/preflight.json
```

The defaults are `--steps 20 --lengths 8192,16384,24576,32768,65536`, which is about 3.5 hours and
$3.30, and measures lengths this run never trains at. Three steps at the one length that matters give
the same peak VRAM and tok/s in about ten minutes.

`--park-checkpoints` is required for a truthful number above ~16k: without it the checkpointed
inputs sit on the card and the result is an OOM that says nothing about whether training fits.
`--no-offload-retry` keeps one row per length instead of two, and `--skip-model-parity` keeps the
parity model out of the measurement (step 4 covers parity).

Note that transformers 5.x does not import fla. It decorates its own `torch_chunk_gated_delta_rule`
with `use_kernel_func_from_hub_with_fallback`, which picks the kernel at call time and **falls back
to the reference PyTorch implementation silently** when the package is missing, unsupported on the
device, or has an unexpected signature. So the risk on a current stack is not wrong gradients, it is
a 3x-slower run that looks fine. `gdn_bindings()` therefore includes `torch_`-prefixed names -- the
decorated function is the only binding there is -- and throughput is the check that matters: the
measured 267.5 tok/s on this box is above the 237 tok/s reference anchor, so the fast path is live.

Under two ranks, the same gate measures what training will actually do to each card — two
processes, two 4-bit models, two sets of activations, one NCCL pair:

```bash
torchrun --nproc_per_node=2 scripts/preflight_gpu.py \
  --base models/Qwen3.5-4B \
  --rows data/sft/corpus-v2-clean.jsonl \
  --lengths 24576 --park-checkpoints --skip-model-parity --no-offload-retry \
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
  --dry-run --max-length 24576
```

Prints `rows`, `dropped`, `tokens`, `longest` and `retained_fraction` for each budget from 8192 to
24576. A row longer than the budget is **dropped whole**, never truncated — truncation is what
amputated the system prompt in run 1. Pick the smallest budget with `dropped` at or near zero.

The corpus as it stands: 2,578 rows, 37.60M tokens, longest ~51.6k. At the measured ceiling of
24,576 that is **2,204 rows (85.5%), 17.17M trained tokens**, and 374 rows dropped. Re-run this the
moment the corpus is rebuilt; the numbers move every time.

The dry run tells you what a length costs in rows. Step 0 tells you whether the card can run it.
Those are different questions and only the second one needs a GPU.

## 6. Train

This is the command that was measured running on the box, not a projection:

```bash
torchrun --nproc_per_node=2 scripts/train_lora.py \
  --rows data/sft/corpus-v2-clean.jsonl \
  --base models/Qwen3.5-4B \
  --out adapters/r32 \
  --load-4bit --loss-chunk 256 \
  --max-length 24576 \
  --rank 32 --alpha 64 \
  --epochs 2 --grad-accum 8 \
  --offload-checkpoints --allow-drops
```

What it prints in the first minute, and what those lines mean:

| line | expected |
|---|---|
| `checkpoint offload: rewired 33 layers` | 32 decoder layers plus the backbone; if this says 0 the flag did nothing |
| `gpu allocated after load` | ~3.1 GiB |
| `optimizer steps: 274, warmup: 8` | 2 epochs x 137 steps; warmup is 3% and is divided by `WORLD_SIZE` |
| `peak vram after step 1` | **6.6 GiB** allocated; `nvidia-smi` will read ~13.5 GiB reserved |

`--offload-checkpoints` is not optional on 16 GB, and neither is `--load-4bit` or `--loss-chunk`:
the vocabulary is 248,320 tokens, so a full-length fp32 logits tensor is ~12 GB at 4096 positions
before any model state. Do **not** pass `--merged` to a `torchrun` invocation -- both ranks would
merge into the same directory.

`--allow-drops` is deliberate: 14.5% of rows exceed 24,576, and the alternative is not training on
them silently. If the refusal fires, read the count it prints and decide, rather than adding the flag
to make it quiet.

At 260 tok/s/card measured, one epoch of 17.17M tokens is ~8.9 h and two epochs is ~17.8 h, about
$17 on this plan. Checkpoints are written at each epoch end, so stopping after epoch 1 costs nothing
but the second epoch.

Watch `peak vram after step 1`. If it is within ~1 GiB of the card, lower `--max-length` before hour
four rather than after.

## 7. Merge, on one card

```bash
CUDA_VISIBLE_DEVICES="" python scripts/train_lora.py \
  --rows data/sft/corpus-v2-clean.jsonl \
  --base models/Qwen3.5-4B \
  --out adapters/r32 \
  --merge-only \
  --merged merged/qwen35-partcraft-bf16
```

`CUDA_VISIBLE_DEVICES=""` is load-bearing, not decoration: peft's adapter load ignores the
`torch_device="cpu"` it is handed and falls back to inferring CUDA whenever a GPU is visible, so a
mid-training merge (as done for the epoch-1 checkpoint) dies with a CUDA OOM of a few MiB while the
training ranks hold the cards. Hiding the GPUs makes the CPU merge deterministic.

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

Two servers, one per card — the box is billed for both. Serve **full precision first**: the headline
pair is tuned f16 against base f16, and the quants are a secondary question to spend leftover budget
on. `export_gguf.py` writes `model-f16.gguf` beside `model-q8_0.gguf` and `model-q4_k_m.gguf`, and
copies the stock projector into the same directory.

```bash
../llama.cpp/build/bin/llama-server \
  -m out/model-f16.gguf \
  --mmproj out/*mmproj*.gguf \
  -c 24576 -ngl 99 --jinja --parallel 2 \
  --host 0.0.0.0 --port 8080

CUDA_VISIBLE_DEVICES=1 ../llama.cpp/build/bin/llama-server \
  -m out/model-f16.gguf \
  --mmproj out/*mmproj*.gguf \
  -c 24576 -ngl 99 --jinja --parallel 2 \
  --host 0.0.0.0 --port 8081
```

**Match precision across the pair you are comparing.** Tuned f16 against base f16 (both ~8 GB, both
fit one card), or tuned Q8_0 against base Q8_0. Tuned bf16 against base Q8_0 mixes two changes and
cannot attribute the difference.

The stock base checkpoint cannot go through `export_gguf.py` directly: its config is
`Qwen3_5ForConditionalGeneration`, which `verify_config` refuses (a vision-bearing config bypasses
the no-MTP guard). Make the same text-only copy training merges into, then export that. CPU-only, so
it can run while training still has the GPUs:

```bash
CUDA_VISIBLE_DEVICES="" python - <<'EOF'
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

model = AutoModelForCausalLM.from_pretrained("models/Qwen3.5-4B", dtype=torch.bfloat16)
model.save_pretrained("merged/base-textonly")
AutoTokenizer.from_pretrained("models/Qwen3.5-4B").save_pretrained("merged/base-textonly")
EOF

python scripts/export_gguf.py --merged merged/base-textonly --out-dir out-base \
  --llama-cpp ../llama.cpp --mmproj ../models/mmproj/*mmproj*.gguf
```

`-c 24576` matches the `max_length` trained at -- serving at a larger window than the model was
trained on invites the model into territory it has never seen. `--jinja` is what makes llama-server use the
checkpoint's own chat template, which is the same one the mask was verified against. `--mmproj`
points at the **stock** Qwen3.5 projector, copied into the export directory by step 8; the merged
checkpoint is text-only by design, and the vision tower rides in beside it rather than inside it.

## 10. Pilot: measure what a case costs

Eval is not free and it is not small. Sampling 400 corpus rows through the real tokenizer gives
**8,565 generated tokens per case at the median, 10,515 at the mean** (p90 20,303, max 48,807) — that
is reasoning, tool-call arguments and summary across every turn, so a 150-case arm is on the order
of **1.6M generated tokens** single-shot — agent mode spends more, which is what the pilot measures.

Decode on an A16 is bandwidth-bound, so the cost depends on the arm. Measure it before committing
the budget rather than trusting an estimate. Pilot the **tuned** arm first — it is the artifact
being evaluated, and if money runs out mid-eval its numbers are the ones that exist:

```bash
python scripts/run_arm.py --cases data/cases/eval-v3/cases-150.jsonl \
  --name pilot-tuned-f16 --agent-loop --max-calls 4 --limit 10 \
  --temperature 0.6 --top-p 0.95 --top-k 20 --presence-penalty 0.0 \
  --endpoint http://127.0.0.1:8080/v1 http://127.0.0.1:8081/v1 --model partcraft --workers 8
```

Ten cases answers two questions at once: does the model loop on greedy decoding (Run 1's failure
mode), and what is the real per-case token cost in agent mode. Then the same command as
`--name pilot-base-f16 --model base` against the base servers.

**Dispatch is dynamic, not a static split.** Passing both endpoints to one `run_arm.py` invocation
routes each case to whichever server is least busy — the next free card takes the next case, so a
card that drew the short cases never idles waiting for its preset half to be declared done. Every
endpoint must serve the same weights under the same settings; `arm.json` records the endpoint list
and the dispatch rule. `--workers 8` keeps both `--parallel 2` servers fed.

## 11. Eval: tuned f16 first, then base f16, same everything

The bank is `data/cases/eval-v3/cases-150.jsonl` — the frozen 150-case stratified subset in the
full case shape the loaders require. These are open-ended cases (`spec: null`): nobody authored
dimensions to check against, so **geometry is unscored** and the headline rates are execution and
print-ready. Report per style by joining `case_id` to `prompts-150.jsonl` (`casual` vs
`dimensioned` are different tests). Do not substitute eval-v2's `prompts.jsonl` (prompt-only rows
the loader refuses, 49% templated phrasing the corpus never uses) or `v2_strat60.jsonl` (56 of 56
inside the training corpus — scoring on it measures memorisation).

Budget is whatever training left (~$30 expected) divided by the pilot's measured cost. At
~10.5k generated tokens/case (single-shot corpus-turn figure; the pilot measures the agent-mode
reality) the 150-case pair is roughly $15–25 at 22 tok/s aggregate. If the pilot says the pair does
not fit, shrink by making a smaller stratified subset file — **not** `--limit N`, which takes a
prefix and therefore whole categories.

```bash
# tuned first (full precision, both cards, dynamic dispatch). Sampling per spec I5.
python scripts/run_arm.py \
  --cases data/cases/eval-v3/cases-150.jsonl \
  --name tuned-f16 \
  --agent-loop --max-calls 4 \
  --temperature 0.6 --top-p 0.95 --top-k 20 --presence-penalty 0.0 \
  --endpoint http://127.0.0.1:8080/v1 http://127.0.0.1:8081/v1 \
  --model partcraft --workers 8

# then base, identical settings, against the base f16 servers
python scripts/run_arm.py \
  --cases data/cases/eval-v3/cases-150.jsonl \
  --name base-f16 \
  --agent-loop --max-calls 4 \
  --temperature 0.6 --top-p 0.95 --top-k 20 --presence-penalty 0.0 \
  --endpoint http://127.0.0.1:8080/v1 http://127.0.0.1:8081/v1 \
  --model base --workers 8
```

`--endpoint` needs the `/v1` suffix: the client appends `/chat/completions` itself. `--resume`
re-runs only unfinished cases, so a crashed arm costs the remainder, not a restart.

`--agent-loop` is what makes the score mean anything: the v2 corpus trains a two-tool agent, and
the single-turn runner asks for one fenced program under a different system prompt, so a v2 model
scored without it fails on a contract it never saw. Every arm gets the flag and the same
`--max-calls`.

Decoding settings must be identical across arms or the comparison is between two different
questions, and they are not ours to choose freely: spec I5
(`docs/specs/partcraft-v2-freeform-thinking.md`) binds base and tuned evaluation arms to thinking
mode with thinking-safe sampling — `--temperature 0.6 --top-p 0.95 --top-k 20
--presence-penalty 0.0`, thinking **on** (the CLI default; do not pass `--disable-thinking`).
Greedy (`--temperature 0.0`, the `run_arm.py` defaults) is explicitly banned by I5 because it
causes repetition loops in thinking mode. The teacher reference arm is exempt (A3: I5 binds the
student arms; a teacher's sampling is a curation knob) — which is one more reason it is a
reference, not a controlled arm.

`--max-tokens` defaults to 65536. llama-server with `-c 24576` accepts it, vLLM answers HTTP 400
because prompt plus completion exceeds the window — pass `--max-tokens 16384` if you point this at
vLLM.

```bash
python scripts/compare_arms.py tuned-f16 base-f16 --baseline base-f16 \
  --cases data/cases/eval-v3/cases-150.jsonl
```

`compare_arms.py` prices the pair (exact McNemar per comparison) and refuses arms that did not
answer the whole bank. Quantized arms (Q8_0, Q4_K_M — serve those files on both cards, same
settings, full 150) come only after the f16 pair is banked and only if the pilot's arithmetic
leaves room. Refusals are not in eval-v3; the 11 eval-v2 refusal cases are reported separately by
`refusal_report.py` and are not wins or losses.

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
| `max_length` increase | step 4 with `--park-checkpoints` at that length, in a fresh process |
| `transformers` upgrade | step 4 parity alone, then check `peak vram after step 1` -- the checkpoint API this offload hooks has already changed once |
| merge or export change | steps 7–9, then one eval case to confirm the projector attaches |
| more cases, same model | step 11 alone, at home if the merged weights are downloaded |
