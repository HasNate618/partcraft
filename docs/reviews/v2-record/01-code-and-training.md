# 01 — Code and Training: the v2 path end to end

> Scope: repository layout, the v2 training path, the agent loop, the eval
> harness, and GGUF export. Every behavioural claim below was read against
> the code at the working tree's `HEAD` (`5a57181a`, "eval: refusal-11 in
> loader shape for the stage2 refusal check"); file paths and line numbers
> refer to that tree. Commit hashes are from `git log --oneline`. Anything
> not verifiable from the code alone is marked **UNVERIFIED** — in
> particular, training-run commands actually executed, token counts not
> recomputed here, and any conversion actually performed on a GPU box.

---

## 1. Repository layout

```
partcraft/            the importable package (pyproject.toml: hatch packages=["partcraft"])
  training.py         mask construction (torch-free)          loss.py        chunked CE (torch-only)
  batching.py         padding measurement only                offload.py     checkpoint parking
  agent_loop.py       build/edit protocol, census wording     agent_arms.py  scored conversation driver
  arms.py             eval arms, EndpointPool                 executor.py    bounded CadQuery subprocess
  curation.py         offline corpus-building loop            pipeline.py    execute→slice→receipt glue
  print_judge.py      pinned PrusaSlicer judging              prompts.py     the one CAD_SYSTEM_PROMPT
  worker.py           in-subprocess measure + DfAM            teacher.py / repair.py / checking.py …
  web/  backends/  profiles/partcraft-default.ini
scripts/              CLIs: clean_corpus.py, train_lora.py, run_arm.py, export_gguf.py,
                      build_*.py, curate_*.py, collect_rft_rollouts.py, preflight_gpu.py, …
tests/                71 test files (test_training.py, test_loss.py, test_clean_corpus.py, …)
docs/                 specs/  reviews/  runbooks/  research/
data/                 sft/ (corpus-v2.jsonl, corpus-v2-clean.jsonl + manifest), cases/ (eval banks)
results/ adapters/ gguf/ prototypes/   run evidence and outputs, not source
```

Two structural decisions shape everything below:

- **Pure logic is torch-free; torch is an extra.** `pyproject.toml` puts
  `torch`, `transformers>=5.6.2,<6`, `peft`, `bitsandbytes` behind the
  `[train]` extra "on purpose: the pinned CAD environment must not pay
  three gigabytes of torch on every test run." `partcraft/training.py`
  therefore tokenises and masks without importing torch, and
  `partcraft/loss.py` is "imported only on a machine with torch."
  Consequence recorded in commit `46688eb3`: `test_loss.py` skips via
  `importorskip(torch)`, bare CI never ran it, and a real loss bug
  shipped undetected (see §2.3).
- **The mask is the product.** `training.py`'s module docstring states
  the thesis plainly: "The whole risk of this stage is the mask… Getting
  that wrong does not raise; it quietly teaches the student to write
  broken programs, and the loss curve looks better than the model does."
  Most of the fix history in §2 is a sequence of masks that were wrong
  in ways that did not raise.

### The v2 training path, end to end

```
data/sft/corpus-v2.jsonl (+ corpus-v2-over64k.jsonl)
   │  scripts/clean_corpus.py            (§2.1  "Variant F")
   ▼
data/sft/corpus-v2-clean.jsonl + .manifest.json (sha256-pinned)
   │  scripts/train_lora.py --dry-run    retention_table / check_drops (§2.6)
   │  partcraft/training.py: load_rows → build_examples (concurrent)
   │     build_example → _render_text (TOOL_SPECS injected)
   │                   → _turn_spans (prefix route ⇒ marker route ⇒ refuse)
   │                   → labels = -100 except train_on spans
   ▼
ChunkedLossTrainer.compute_loss        (scripts/train_lora.py)
   │  _backbone_and_head (DDP-unwrapped) → backbone forward
   │  [--offload-activations / --offload-checkpoints, §2.5]
   │  partcraft/loss.py: chunked_lm_loss normalise by num_items_in_batch (§2.3)
   │  batching: train_sampling_strategy="group_by_length"             (§2.4)
   ▼
adapter (model.save_pretrained) → merge_adapter (--merge-only, CPU)   (§2.6)
   ▼
scripts/export_gguf.py: convert --no-mtp → dump → verify → quantise   (§5)
```

---

## 2. The v2 training path

### 2.1 Corpus cleaning — `scripts/clean_corpus.py` ("Variant F")

**Naming caveat.** The label "Variant F" occurs in exactly one place in
the tree: `docs/reviews/v2-finetune-readiness.md:160` ("Clean the corpus
(Variant F) — done, 2,578 rows, 37.60M tokens, 93.4% fitting at 32768").
No variant A–E definition exists in code or docs that the author could
find (`grep -rn "Variant"` over `docs/ scripts/ partcraft/` returns only
that line). **UNVERIFIED:** what F was selected *against*. What can be
verified is the rule set the shipped cleaner implements, in
`clean_row` (`scripts/clean_corpus.py:78`):

1. **Drop everything after the last training target** (`clean_row`,
   the `range(last + 1, len(messages))` loop): no gradient depends on it.
2. **Drop an (aborted assistant, nudge) pair** when *all* of: neither
   message is in `train_on`; the assistant message is empty with no
   tool calls (`_is_aborted_assistant:41`); the next message is a
   `<tool_response>` user turn containing `"You ran out of output space"`
   (`NUDGE:33`, `_is_nudge:50`); and the following assistant turn carries
   fresh reasoning ≥ `MIN_FRESH_REASONING = 500` characters
   (`clean_row:34`, `_fresh_reasoning:58`). The rationale: a retry with
   its own reasoning is a fresh thought, so the dead turn is pure
   conditioning cost (~63% of corpus bytes per the docstring, all
   `label=-100`).
3. **Strip `reasoning_content` from non-target assistant turns** —
   except turns kept under rule 2's residue (below). Context, not
   targets; inference does not re-feed earlier thinking either.

**The recovery-behaviour carve-out** (the part that makes this "Variant
F" rather than "delete all dead turns"). Deleting every pair removed
the only context in which post-truncation recovery is learned.
`KEEP_PAIR_RATE = 0.15` (`:38`): 15% of rows keep their aborted pairs
whole, selected by `sampled_in:64` — the first 4 bytes of
`sha256(case_id)`, explicitly *not* Python's salted `hash()`, so reruns
sample identically. A kept pair's aborted turn also keeps its
`reasoning_content` (`keep_reasoning` set in `clean_row`), because
without it the transcript jumps from a dead turn straight to code.
`main:188` accepts multiple `--in` inputs, appends `--keep-pair-rate`
and `--min-fresh-reasoning`, refuses duplicate `case_id`s, and writes a
manifest beside the output (`<out>.manifest.json`, or `--manifest`)
recording output sha256, row/target counts, input hashes, and cleaner
settings. The checked-in manifest
(`data/sft/corpus-v2-clean.manifest.json`) records **2,578 rows, 6,641
train targets, 123,559,187 bytes, 355 trailing messages dropped, 1,524
aborted pairs dropped, 2,152 reasoning fields stripped**, from inputs
`corpus-v2.jsonl` + `corpus-v2-over64k.jsonl`. (Token counts from the
readiness doc are **UNVERIFIED** here — not recomputed.)

**The gate** is `_refuse_if_targets_moved:159`: after cleaning, every
`train_on` message must be byte-identical to the original (dict
equality), at its new index, with the same target count, or the row
raises and nothing is written. This is the property the whole script
exists to protect — rules may changed indices and context, never a
target.

History: `4e14d218` introduced the cleaner (three lossless edits +
byte-identity gate; 150/150 sampled rows verified identical trained
token ids through the real training path); `1c4d064f` kept dead-turn
thinking in kept pairs (614 rows), pinned the corpus by manifest hash
when it outgrew GitHub's limit, and took the corpus out of git;
`64e6e914` added the deterministic 15% keep-sample (860 rows keep the
pair, per its message; 120/120 dropped-tail rows verified identical).

### 2.2 Mask construction — `partcraft/training.py`

`load_rows:66` is the first gate: JSONL parse errors, missing/empty
`messages` or `train_on`, out-of-range indices, and — critically —
any `train_on` index whose role is not `assistant` all raise. Training
on a user turn "teaches the model to write requests."

**Rendering.** `_render_text:133` calls the tokenizer's chat template
with `tools=TOOL_SPECS` (imported from `partcraft.agent_loop`) and
`enable_thinking`, stepping down through four argument combinations
for templates that accept only some of them. Passing the tools is load-
bearing (commit `070c0469`): without the definitions in the rendered
system prompt the student learns to emit `<tool_call>` blocks for tools
it was never shown. `_template_messages:94` bridges the wire format:
stored transcripts carry `tool_calls[].function.arguments` as a JSON
*string*, which Qwen3.5's template indexes as a mapping and rejects —
every tool row would have silently become a zero-example row (commit
`30c8c849`). Arguments are parsed to dicts; unparseable arguments are
preserved as `{"_unparsed": …}` rather than invented-empty, so the row
stays honest. A prefix the template refuses (e.g. system-only: Qwen
raises "No user query found") yields `None` per-prefix, not per-row —
that distinction is what makes the next step possible.

**Placing turns: two routes, then refusal.** `_turn_spans:334` must
express every message's span in character offsets of the *full*
rendering, then convert to token offsets.

- *Prefix route* (`_prefix_offsets:196`): render `messages[:k]` for
  each k; the spans are valid only if each prefix is a literal string
  prefix of the full text. Qwen3.5 is **not** prefix-consistent — it
  opens a thinking block only for turns after the last query — so this
  route returns `None` for exactly the rows that matter.
- *Marker route* (`_marker_offsets:285`): find `<|im_start|>(role)\n`
  markers in the full text and match the role sequence against
  `rendered_roles(messages):240`, which folds a run of `tool` messages
  into the single `user`/`<tool_response>` turn Qwen actually emits.
  A mismatch returns `None`. If both routes fail, `_turn_spans` raises:
  "refusing to guess where the trainable turn begins."
- *Token conversion* (`_token_bounds:308`): one encode with
  `return_offsets_mapping=True`, then `bisect_right` per boundary —
  replacing one re-encode per boundary (quadratic; commit `355d479d`),
  with the per-boundary encode kept as fallback when a tokenizer
  exposes no offsets, and a test asserting the two agree.

**The `rendered_turns` fix** (`rendered_turns:262`, commit `ea822b21`).
The marker route counts *rendered turns*; `train_on` counts
*messages*. When a tool run collapses to one rendered turn, the marker
route returned fewer spans than messages while `build_example` indexed
spans by message index — 73 corpus rows hit it: 69 raised `IndexError`
and **4 silently trained on the neighbouring turn (the user's next
question) with nothing raising**. `rendered_turns` maps each message
index to its rendered turn, built the same way as `rendered_roles` so
the two cannot drift, and `_turn_spans` expands marker spans back
through it (`offsets = [rendered[turn] for turn in rendered_turns(…)]`).
Out-of-range `train_on` indices are also refused by name rather than
wrapping onto the last turn (negative-index hazard).

**The marker-offset fixes.** Two, and they compound:

1. `070c0469` — a turn's span *started* at its `<|im_start|>` marker,
   so loss covered the role header the template itself emits.
   Starts now skip to just after the header's closing newline
   (`_marker_offsets`, "Loss on `<|im_start|>assistant` teaches the
   model to emit a role header"). The prefix route has the parallel
   guard (`_prefix_offsets`, assistant spans starting at `<` advance
   past the first newline).
2. `6aa7ab46` — a turn *ended* at the next turn's content start, which
   put `<|im_start|>user\n` inside the previous span. Ends now stop
   at the next marker's *start* (`ends = [start for start, _ in
   hits[1:]] + [len(full_text)]`). Commit message: 62 of 2,578 rows
   render by marker and were affected; found by reading trained spans
   back through the real tokenizer.

Current code (`training.py:285–305`) embodies both: starts after the
header newline, ends at the next marker.

**From spans to labels.** `build_example:398` tokenises the full
rendering (`add_special_tokens=False`); rows longer than
`max_length` return `None` — **dropped, never truncated** (cutting the
tail teaches an answer to an unseen question; cutting the head
amputates the system prompt). Labels are `IGNORE_INDEX = -100`
everywhere except inside `train_on` spans; a row with zero trained
tokens also returns `None`. `build_examples:445` tokenises
concurrently (`ThreadPoolExecutor`, ≤8 workers — "the tokenizer is
Rust and releases the GIL"; commit `58751938`, "eleven of twelve cores
were idle"), preserves row order via `pool.map`, and counts drops
under exactly two keys, `"longer than the context"` and `"nothing to
train on"` — the former named to match what `check_drops` tells the
user. `retention_table:498` re-tokenises uncapped (`NO_CAP = 10^9`)
and buckets kept rows by candidate budget, so `--max-length` is
chosen from measured survival, not percentiles.

### 2.3 Chunked loss — `partcraft/loss.py`, incl. the bf16 history

The problem (`loss.py:1–30` docstring): Qwen3.5-4B's 248,320-token
vocabulary makes a `[batch, 4096, 248320]` fp32 logits tensor ~12 GB.
Chunking the forward is insufficient because autograd retains every
chunk's logits for backward (~4 GB at 4096 positions regardless of
chunk size; measured 5.27 GiB peak then death in backward).
`_ChunkedCrossEntropy:43` is therefore a custom `torch.autograd.Function`
whose forward sums cross-entropy over chunks of *labelled positions
only* (`labels != -100` rows are gathered before the projection), and
whose backward **recomputes one chunk of logits at a time** from the
saved hidden states/weight/labels. Peak memory is bounded by one
chunk, not the sequence. `chunked_lm_loss:109` shifts labels
(`labels[:,1:]` scored by `last_hidden_state[:,:-1]`), requires a
bias-free head, and divides by `num_items_in_batch` when given —
the modern-transformers contract under which the Trainer stops
dividing by `gradient_accumulation_steps` itself. Ignoring that
produced a logged constant 8.383 on a 1.05 loss (exactly 8× at
`grad_accum=8`): "uniformly wrong looks converged" (`3e033d8d`).

**bf16 dtype-bug history** (three distinct bugs, easily conflated):

1. `1eb919d8` "Cast both operands in the chunked matmul" — a bf16
   hidden state against an fp32 head is an error, not a cast. The fix
   casts chunk rows to `weight.dtype` before the projection
   (`chunk_rows = flat_hidden[start:stop][mask].to(weight.dtype)`,
   current `loss.py` forward). Caught on the box, where torch exists.
2. `810f93a3` "The parity check gave up before it started" — the
   *backward* bf16 bug. The backward matmul runs bf16 (`gradient` is
   cast to `weight.dtype`), but its result was assigned into an fp32
   accumulator: `index_put` refuses bf16-into-float. Tests could not
   see it because CPU tests ran fp32 weights on both sides. Current
   code casts explicitly at both landing spots: `(gradient @ weight).float()`
   into `chunk_grad_hidden`, and `gradient.float().t() @ rows.float()`
   into `grad_weight` (`loss.py:89–102`, comments intact).
3. `b726249b` "Keep the vocabulary head in bf16" — not a crash but a
   2× cost: `prepare_model_for_kbit_training` upcasts the head to
   fp32 (248320×2560: 2.54 GiB vs 1.27), and since the loss casts rows
   *to* the weight dtype, the projection degraded from a bf16 Tensor
   Core matmul to slow SIMT. `keep_head_in_bf16` (`train_lora.py:176`,
   gated on `--load-4bit`) casts the head back; its decision half
   (`head_needs_bf16:167`) is torch-free so the test runs without a GPU.

Adjacent history worth recording: `4bb193f3` stopped the loss crashing
on the *second* loss-carrying chunk — a loop counter shadowed by a
tensor accumulator (`scored += rows` where `rows` was a tensor);
the existing fixture had loss on one chunk only, so 0 + tensor was
harmless, and the fix deleted the dead counter (backward scales by
the caller's denominator). `46688eb3` corrects the record: the bug
*does* crash, and CI never ran the test because torch is an extra
(§1). **UNVERIFIED:** gradient-equivalence claims against a
full-logits reference are asserted in commit messages (`1eb919d8`:
"14 loss tests now pass there, including gradient equivalence");
not re-run in this review — the tests here require a torch install.

### 2.4 Batching — `partcraft/batching.py` + `group_by_length`

`batching.py` (37 lines) contains **no sampler**. It contains one
measurement, `padding_multiplier:19`: paid tokens (each batch padded
to its longest row × rows) over real content, for a given order —
1.0 is perfect. The docstring quantifies the stakes on the v2 corpus:
random batching ≈1.8× real content, length-grouped ≈1.1×, pad-to-max
≈4.9× (commit `39b3c3ba`; the 51,642-token transcript among 800-token
rows is its motivating example).

The grouping itself is transformers' `LengthGroupedSampler`, selected
in `train_lora.py`'s `TrainingArguments` as
`train_sampling_strategy="group_by_length"` (`train_lora.py:563`) —
the transformers-5 spelling; the old `group_by_length` boolean no
longer exists (`pyproject.toml` pins `transformers>=5.6.2` for exactly
this reason). Lengths are inferred from the `input_ids` the dataset
already returns; the distributed case is handled by transformers.
Same commit (`39b3c3ba`) deliberately leaves
`ddp_find_unused_parameters=True`: `target_modules="all-linear"`
adapts the vision tower (`visual.*`), a text-only batch never touches
those parameters, and disabling the check fails the second rank's
all-reduce.

### 2.5 Checkpoint parking — `partcraft/offload.py`

Two mechanisms with the same goal and different reach; conflating
them is the documented trap.

**`offload_activations:67`** (commits `41a2edbd`, `a999d93f`): wraps
the forward in `torch.autograd.graph.saved_tensors_hooks`. The pack
hook detaches tensors ≥ `min_bytes` (default 1 MiB,
`should_offload:59` — CUDA and large enough to repay PCIe latency)
to pinned host memory; the unpack hook returns each to its device
when backward asks. `OffloadStats:35` records tensors/GiB/pinned so a
run reports what actually moved instead of trusting the flag. It is
wired only around the backbone forward in
`ChunkedLossTrainer.compute_loss`, and `train_lora.py` refuses
`--offload-activations` combined with `--stock-loss` — the stock loss
projects the whole sequence through the vocabulary, "the allocation
offload exists to avoid."

**`offload_checkpoints:115`** (commit `e90878e4`): gradient
checkpointing stores each layer's *input* via `ctx.save_for_backward`
inside the checkpoint Function, which `saved_tensors_hooks` does not
see — measured, the first mechanism recovered 0.7 GiB of a 5 GiB
problem at 32768. `offload_checkpoints` therefore rewires each
module's `_gradient_checkpointing_func` to a custom
`OffloadedCheckpoint` autograd Function: forward parks the layer
input in pinned CPU memory (`pin_memory=True`, `copy_`) and runs
under `no_grad`; backward copies one layer's input back, restores
the forward RNG state (`fork_rng` + saved CPU/CUDA states), recomputes
the layer, and backprops through the recomputation. Small tensors
stay on device (`stays_on_device`). The function returns the rewired
layer count — the runbook expects "rewired 33 layers" (32 decoder
layers + backbone) and treats 0 as a silent no-op
(`docs/runbooks/train-on-rental.md`, step 6). What parking cannot
move is one layer's recompute peak (MLP gate+up+silu ≈1.8 GiB at
32768) — the measured wall that keeps 32768 out of reach on a 16 GiB
card even with parking on; 24,576 fits at 11.21 GiB peak. Those
measurements are from the runbook/commit messages (**UNVERIFIED**
here, not re-measured). The design point both mechanisms share:
where a tensor lives changes, arithmetic does not — "turn it on,
compare gradients, and require them to be identical."

### 2.6 Training driver — `scripts/train_lora.py`

**Flags** (`build_parser:268`; defaults as coded):

| flag | default | notes |
|---|---|---|
| `--rows` / `--out` | required | SFT JSONL in, adapter dir out |
| `--base` | `Qwen/Qwen3.5-4B` | |
| `--merged` / `--merge-only` | none | also merge / merge-only-and-stop |
| `--rank` / `--alpha` / `--dropout` | 32 / 64 / 0.05 | LoRA |
| `--epochs` / `--learning-rate` | 3.0 / 1e-4 | cosine, warmup-ratio 0.03 |
| `--batch-size` / `--grad-accum` | 1 / 8 | |
| `--max-length` | 32768 | rows dropped whole, never truncated |
| `--allow-drops` | off | override the 10% refusal (below) |
| `--dry-run-lengths` | `8192,12288,16384,20480,24576` | retention budgets |
| `--seed` | 20261205 | |
| `--load-4bit` | off | NF4 QLoRA, bf16 compute, double-quant |
| `--device-map` | `single` | `single` = this rank's card; `auto` shards |
| `--stock-loss` | off | stock loss instead of chunked |
| `--loss-chunk` | 256 | trained positions per projection |
| `--merge-device` | `cpu` | see merge path |
| `--multimodal` | off | merge into vision class (see below) |
| `--offload-activations` / `--offload-checkpoints` | off | §2.5 |
| `--offload-min-mb` | 8 | MiB floor for parking |
| `--dry-run` | off | tokenise/mask/count, no device (`dry_run:658`) |

**Drop refusal** (`check_drops:232`, `DROP_TOLERANCE = 0.10`, commit
`9276afa2`): without `--allow-drops`, losing >10% of rows to
`--max-length` exits before training. Run 1's default 4096 kept 443
of 2,578 rows with only a summary line as symptom. The refusal names
counts per reason, because "raise --max-length" is the right fix only
for too-long rows, not for nothing-to-train rows.

**The DDP-unwrap fix** (`_unwrap:200`, `_backbone_and_head:210`,
commit `e90878e4`). `ChunkedLossTrainer.compute_loss` needs the
backbone and vocabulary head separately (only trained positions are
projected). Under `torchrun`, DDP wraps the model and proxies
`forward()` only — no `get_base_model`, `.model`, or `.lm_head` — so
every rank exited with `TypeError`; single-process runs never
revealed it because there is no wrapper. `_unwrap` strips `.module`
when present; `_backbone_and_head` then unwraps PEFT's `get_base_model`
and reads `.model` / `.lm_head`, raising loudly if either is absent.
Related placement history: `c0ab1e2b` gave each rank its own card via
`LOCAL_RANK` (`_device_index:47`, `_placement:52`) instead of both
ranks hardcoding `cuda:0` (Trainer cannot move a quantised model
afterwards). Checkpointing is enabled *after* PEFT wraps the model,
for the mirror-image reason: peft's rewrap would otherwise leave the
wrapped model recomputing nothing (12 GB of activations, OOM).

**Merge path** (`merge_adapter:597`). `--merge-only` exists because
under `torchrun --nproc_per_node=2` both ranks would merge the same
adapter into the same directory simultaneously, each needing the
whole ~8 GiB bf16 base on its card (commit `70a976c5`). The merge:
loads the base in bf16 on `--merge-device` (CPU by default —
`14e35738`: model + snapshot = 16 GiB on a 15 GiB card; CPU has
120 GB and takes seconds), snapshots `state_dict`, merges via
`PeftModel.merge_and_unload()`, then **counts changed tensors**
(`merge_changed_weights:152`) and **refuses a partial merge**
(`merge_shortfall:137` vs `modules_in_adapter:113` — each adapted
module contributes exactly one changed weight; peft's partial-match
path otherwise "ships the base model plus a fragment"). Zero changed
tensors also refuses, naming the likely cause: class mismatch.

Two compounding merge traps, both in current code:

- *Class trap* (`merge_class:59`, commits `6aa7ab46`, `14e35738`):
  training loads `AutoModelForCausalLM` (layers at `model.layers.*`);
  merging into `Qwen3_5ForConditionalGeneration` (`model.language_model.*`)
  matches no keys, peft does not raise, and the output is the base
  model wearing the adapter's name. Text-only is therefore the default;
  `--multimodal` opts into the declared architecture and is then
  refused if no `visual.*` tensors result.
- *Adapter-device trap* (`adapter_device:102`, commit `86dda9ec`):
  `--merge-device cpu` moves only the base; peft's
  `load_peft_weights` defaults to `infer_device()` = CUDA whenever a
  GPU is visible, so on a mid-training box the merge OOM'd on device 0
  — fixed by deriving the adapter device from the merge placement.
  The runbook additionally hides GPUs entirely during the CPU merge
  (`65f65211`).

Tokenisation in the driver uses `enable_thinking=True` for both the
dry run and training (`main`, `build_examples` call) — the corpus is
trained with thinking on; commit `e04ed23b` records stopping the
script from switching thinking off and dropping the vision tower.

---

## 3. The agent loop

### 3.1 Protocol — `partcraft/agent_loop.py`

The split is the design: **the model decides what to try and when it
is done; the harness holds the program and owns acceptance.** The
model cannot see a slice failure or a thin wall, so it never decides
whether a part is acceptable (commit `dc053aa0`).

- `TOOL_SPECS` (top of file): two tools. `build(program)` — complete
  CadQuery source assigning one watertight solid to `result`;
  `edit(old, new)` — replace one exact passage and rebuild.
- `ProgramState:85`: the single canonical program plus build/edit
  counters. The program lives in the harness, not the model — a
  retyped program reopens every untouched line to transcription error.
- `resolve:154`: `build` strips an optional markdown fence
  (`strip_fence:97`); `edit` goes through `apply_edit:115`, which
  refuses zero matches ("editing a program it is not looking at") and
  multiple matches (ambiguous) rather than guessing. `parse_arguments:138`
  accepts JSON string or object. All refusals raise `ToolRefused` and
  change nothing.
- `census_text:185` (`CENSUS_VERSION = 2`): the observation the model
  reads back — **verdict first** ("PASS: printable, all gate checks
  clear" / "FAIL wall_printable: 0.40mm … needs >= 0.80mm"), then
  bbox/volume/solid/valid/watertight in fixed order and units.
  `wall_printable`, `holes_printable`, and `fits_bed` are **advisory**:
  measured and reported, but they do not fail the gate (a 520 mm riser
  is a legitimate request). Commit `723f2583` stamps the wording
  version so pre-change rows cannot be pooled with post-change rows
  as if one teaching signal. `failure_text:274` renders kernel errors
  with stage/code/message and the last 15 traceback lines.
- `finished:328`: the loop ends when a reply has no tool calls **and**
  non-empty content — an empty tool-free reply is a truncation, not a
  decision (`4f174a70`; it had ended 20 of 50 pilot cases with no
  build attempted). `nudge_turn:317` wraps harness nudges in
  `<tool_response>` so Qwen keeps prior reasoning (a bare user turn
  would silently drop every thinking block before it). `assistant_turn:287`
  preserves `reasoning_content` and tool calls — "a transcript that
  drops it produces rows with nothing to learn from."

### 3.2 Scored conversation — `partcraft/agent_arms.py`

`run_conversation:58` drives one case through a caller-supplied
`chat(messages, tools=…)` transport (no transport owned here;
`TeacherClient.chat` in production, fakes in tests).

- **System-prompt sourcing** (`agent_arms.py:37`):
  `AGENT_SYSTEM = CAD_SYSTEM_PROMPT`, *imported* from
  `partcraft.prompts` — never restated. `prompts.py:17` defines the
  five-line prompt (expert CAD engineer; build before answering; one
  fenced program assigning a watertight solid to `result`; finish with
  a summary once the gate passes) and `CAD_SYSTEM_PROMPT_SHA256:30`.
  This is spec invariant I4 ("Teacher distillation, SFT formatting,
  evaluation, and the web app must all quote `CAD_SYSTEM_PROMPT`
  verbatim"). History: `0c686e8f` introduced the loop with the prompt
  as a constant; `80932577` found the constant was two of the corpus's
  five lines — prompt drift against the training distribution — and
  made it byte-identical, with a test.
- **Budget discipline:** every requested call is answered even past
  `max_calls` (default `DEFAULT_MAX_CALLS = 4`): a turn ending with
  tool calls and no results is a shape the model never saw and some
  servers reject outright; over-budget calls get a "not run: budget
  spent" tool result. `ToolRefused` is answered with the refusal text,
  not fatal — the corpus contains those refusals and recovering from
  one is trained behaviour.
- **One execution per call** (`80932577`): `resolve` mutates the
  program, then `_build:161` executes once; both the verdict text and
  the pass decision read that same result (running twice doubled
  eval wall-clock — kernel plus raycast DfAM per build).
- **`stop_on_pass`** (`run_conversation(..., stop_on_pass=False)`,
  commit `b7ee0723`): opt-in; ends the case at the first build that
  clears `_cleared:171` (`result.ok` and `dfam_pass`), answering any
  remaining calls in the turn with "not run: the build already passed"
  so the transcript stays well-formed, `stopped = "passed"`. Off by
  default because eval arms must see the loop exactly as trained,
  rebuilds included; on for rejection-sampled rollout collection, so
  a trace cannot contain a post-PASS rebuild.
- **Scoring the right program** (`80932577`): `result.program` is the
  last *passing* program if one exists (`scored = "passing"`), else
  the last written (`"last"`). Scoring the final edit penalised
  exactly the iterate-and-fix behaviour training teaches.
- **`verdict_for:214` / `gate_from:180`:** what the model is told after
  a call. `verdict_for` returns the note plus `failure_text` (kernel
  error) or `census_text(measurement, gate_from(result))`. `gate_from`
  builds the gate dict `census_text` reads from the executor's DfAM
  result only — this harness runs kernel + DfAM and has **no slicer**,
  so the reported verdict is weaker than the corpus rows carried
  (kernel + DfAM + pinned slicer). Two details: `printable` carries
  `dfam_pass` and is the only non-advisory check in the dict (a gate
  of only advisory checks read "PARTIAL: not gated" on every failure);
  measured wall/hole numbers ride along in `wall_readings_mm` /
  `min_hole_diameter_mm` / `warnings` so a failure says what to change.
  Pre-fix (`80932577`), `verdict_for` read `.gate` off the executor —
  which has `.dfam` — so the model was told "not gated" on every turn.

---

## 4. The eval harness

### 4.1 Runner — `scripts/run_arm.py`, incl. I5 sampling flags

`run_arm` scores one model configuration over the frozen bank
(`load_cases`, split enforced: `--split eval|dev`, mixed banks are a
parser error). It is deliberately *not* curation: one answer per case
(`--max-attempts 1`; `>1` wires `partcraft.repair.repair_prompt` for a
repair arm, identically for base and tuned — the loop alone is the
control). `--agent-loop` swaps the generator for the §3.2 conversation
(commit `0499f58f`); results land in `results/arms/<name>/` with
`arm.json` recording the full settings (and, multi-endpoint, the
endpoint list and dispatch rule).

**I5 sampling flags** (`_extra_body:32`, parser ~`:75–85`, commit
`8d9d7913`). Spec I5 (`docs/specs/partcraft-v2-freeform-thinking.md:196`)
binds base *and* tuned eval arms to thinking-safe sampling:
`temperature=0.6, top_p=0.95, top_k=20, presence_penalty=0.0`,
`enable_thinking=True`, `max_tokens ≥ 12288` — never greedy, which
loops in thinking mode. The mechanism matters more than the numbers:
`--top-k` and `--presence-penalty` (plus `--repetition-penalty`) are
sent in the request body via `_extra_body` **only when passed**
(defaults `None`, field omitted entirely), alongside always-sent
`top_p` and `chat_template_kwargs.enable_thinking` when
`--disable-thinking` is set. The CLI's own defaults stay greedy
(`temperature=0.0`, `top_p=1.0`) — so an I5-conformant arm is one whose
*command line* carries the I5 values (the runbook now binds them,
`8d9d7913`); an arm that omits the flags runs greedy while `arm.json`
honestly says so. The module docstring in `_extra_body` is the point:
"an arm whose settings are written down but never sent is an arm that
quietly ran under different decoding." That bug class is real in this
history — `teacher_for` (`arms.py:226`, commit `614debb6`) previously
recorded temperature on every result while `TeacherConfig` defaults
sent 0.2 to every arm.

Also in `run_arm`: `--temperature/--top-p/--repetition-penalty`
parser flags were added after being missing (`f336bf57` "Give the arm
runner the arguments it already reads" — the code raised
`AttributeError` before sending a request); `--resume` continues
completed cases; progress prints every 25 cases.

### 4.2 Endpoint pool — `partcraft/arms.py`

`EndpointPool:319` (commit `cd802074`): least-busy dynamic dispatch
over identical servers. `acquire()` under a lock increments the
minimum in-flight counter and returns that endpoint; `release()`
decrements; `snapshot()` exposes counts. The alternative — a static
split of the bank — idles whichever card drew the shorter cases while
the other finishes its half. Invariants the code enforces by
construction:

- One `run_arm` invocation builds one `TeacherClient` per endpoint
  with *identical* settings (`dataclasses.replace(arm, endpoint=…)`);
  the pool may choose **where** a case runs, never **how** it is
  answered. `arm.json` records `endpoints` + dispatch rule, so the
  routing is auditable from the artifact.
- `generate_with_agent_pool:372` dispatches **per case, at
  conversation start**: a whole agent conversation stays on one
  endpoint. Switching mid-conversation would discard the prefix cache
  and re-prefill every tool turn, and tool state is per-conversation.
- Single-endpoint runs keep the historical path (`generate_with` /
  `generate_with_agent`) byte-for-byte behaviours.

`_run_agent_case:281` bridges the loop back to the scorer's expected
shape: the program is handed back **fenced**
(`` ```python … ``` ``) because `extract_program` rejects raw Python —
unfenced, every case scored as `contract_violation` (`80932577`); a
case with no program returns the model's last words
(`_last_content:259`) so a refusal scores as a refusal, with
`finish_reason="agent_no_program"`.

### 4.3 The gate chain — `executor.py` + `curation.py` + `print_judge.py`

There are two consumers of the same judges, and they differ in whether
the slicer runs. Precision here matters for reading scores.

**Common stem — `partcraft/executor.py`.** `execute:48` runs model
CadQuery in a bounded subprocess (`worker.py`, isolated env, rlimits
on address space/CPU/file size, wall-clock timeout with process-group
kill). With `model_output=True` it first applies the output contract
(`contract.extract_program`: exactly one fenced block) — failure is
`contract_violation` at stage `contract`, returned, not raised. The
worker (`worker.py:151–168`) executes, measures (`measure.measure_solid`:
valid/watertight/volume/bbox), checks DfAM (`check_dfam`, wall floor
overridable via `PARTCRAFT_MIN_WALL_MM` for living hinges), and writes
a `receipt.json`; the parent parses it into `ExecutionResult`
(`ok`, `measurement`, `dfam`, `error`, paths). No receipt → timeout /
signal classification (`timeout`, `kernel_exception`, protocol
`contract_violation`). **The executor never slices.**

**Path A — agent-loop turns (§3.2): kernel + DfAM only.** `verdict_for`
sees `result.dfam`; there is no slicer in the live loop. A "PASS" seen
by the model during eval is therefore a weaker claim than a PASS in a
training row (which carried the slicer verdict too) — stated in
`gate_from`'s docstring, and the reason eval PASS and corpus PASS are
not the same predicate.

**Path B — scored attempts (arms + curation): kernel → spec → slicer.**
`arms.run_case:74` reuses `curation`'s record shapes wholesale
(`ATTEMPTS_FILE`, `INDEX_FILE`, `execute_attempt`, `index_payload` —
"a report that reads one shape and a runner that writes another is
how a comparison quietly stops comparing"). Per attempt,
`curation.execute_attempt:715`:

1. `pipeline.run_program` → `executor.execute` with
   `slice_part=False` (curation owns the slicing decision).
2. If executed ok and the case has a spec: `checking.check_spec`
   against measured geometry. If the case is open-ended (`spec=None`):
   prompt expectations (`prompt_checks.extract_expectations` /
   `check_expectations`) and archetype shape checks instead.
3. **Only if ok and no spec failure**: `pipeline.slice_existing_run`
   → `print_judge.judge_print:242` — pinned headless PrusaSlicer
   (`profiles/partcraft-default.ini`, one thread per instance,
   isolated config home), G-code parsed by role
   (`parse_gcode:60`: part/support/skirt filament, M82/M83/G92
   handling), summary/warnings/stability warnings extracted.
   `print_ready` = slicer exit 0 **and** G-code produced **and**
   `dfam_pass` **and** no hard warnings. Slicer-unavailable and
   exceeds-bed are distinguished from `slice_error` — "your mesh is
   not manifold" must not be said of a part that is merely large.
4. `_attempt_outcome:492` folds it into one verdict: expected+observed
   refusal ⇒ `success`; transport error, kernel failure, spec fail,
   prompt-claim fail, or archetype fail ⇒ `failed`; where print is
   required (`_print_required`), anything but `print_ready is True`
   ⇒ `failed`. `_feedback_for:400` decides repair eligibility and
   packet kind (execution / spec / claim / shape / print / visual),
   refusing to spend repairs on refusals and withheld (program-less)
   replies. Truncation does not spend a repair
   (`MAX_TRUNCATION_RETRIES = 2`, `curation.py:83`).

Two framing facts: `CURATABLE_SPLITS = {"dev", "train"}` — the eval
split is frozen and *must never be curated* ("the leak is undetectable
after the fact"); and nothing on the runtime path imports `curation`
(module docstring) — corpus building and serving are separate codes
sharing only the judges.

---

## 5. GGUF export — `scripts/export_gguf.py`

The merged text-only bf16 checkpoint → `model-f16.gguf` →
`model-q8_0.gguf` + `model-q4_k_m.gguf` (`QUANTS:30`), with the stock
`mmproj` copied beside them (`--mmproj`, `136f53af`: previously it
recorded a path instead of copying, leaving the reader to find the
sidecar themselves). The exporter's stance: "every check that decides
whether the result is usable is text parsing, so it is testable on a
laptop" — conversion needs a pinned llama.cpp checkout (revision
recorded via `git rev-parse HEAD` into `export.manifest.json`), but
refusing a bad file needs only its dump.

**The two traps** (module docstring; `5ef93d5c` "Make the two GGUF
conversion traps mechanical instead of remembered"):

1. llama.cpp's Qwen3.5 converter can fuse `ssm_beta`/`ssm_alpha` into
   one tensor where the installed runtime looks for them separately.
2. A `Qwen3_5ForConditionalGeneration` config bypasses the converter's
   "text model has no MTP head" guard → `block_count 33` for 32 layers
   → runtime asks for `blk.32`.

**`verify_dump:90`** is the mechanical check (expected: 32 blocks,
24 Gated-Delta-Net layers, `EXPECTED_BLOCKS:28` / `EXPECTED_SSM:29`):

- `parse_block_count:69` — `block_count` from the dump; wrong count
  names the MTP cause and the `--no-mtp` remedy.
- `tensor_names:75` — names are the tokens ending in `.weight`
  *anywhere on the line*. The original anchored to line start, matching
  only the fixture format the tests invented; the real dumper prints
  `index | bytes | shape | dtype | name`, so a healthy file read as
  zero tensors / "not a hybrid model" (`f71eb042`).
- SSM layout: **either** fused (24 × `ssm_beta_alpha`) **or** split
  (48 × `ssm_beta`/`ssm_alpha`) is accepted, provided the count matches
  the layout — which one is right depends on the llama.cpp revision
  that built the loader; HEAD's fused form "verified on a real Q8_0,
  which served coherent output" (`86dda9ec` relaxed the earlier
  split-only rule). No SSM tensors at all ⇒ not a hybrid model.
  Phantom `blk.32.*` tensors are refused.
- `verify_config:129` runs *before* conversion: any
  `ForConditionalGeneration` architecture is refused ("merge without
  `--multimodal`"), as is a missing `architectures` field.

**`--no-mtp` history.** The flag existed as advice in error text
before it existed in the invocation. `f71eb042` finally passes it
unconditionally to `convert_hf_to_gguf.py`: without it the converter
adds the MTP head (`block_count 33`) and `verify_dump` correctly
refused a file the exporter itself had just produced — "how the
epoch-2 export failed on the box."

**`--apply-patches` / `PATCHES:34`** (the legacy split-SSM source edit
to a pinned `conversion/qwen.py`): `apply_patch:143` is idempotent
(already-patched ⇒ no-op) and, since `f71eb042`, `compile()`-checks the
patched text before writing — a patch whose anchor context moved
previously produced an `IndentationError` *inside the converter*,
pointing at the wrong file; now it refuses here and advises
`--no-mtp` instead. `86dda9ec` had left the guard as known-debt
("it needs an ast.parse guard"); `f71eb042` closed it with `compile()`.
If the target file is missing entirely, `--apply-patches` now exits
loudly instead of silently doing nothing (`136f53af`).

**`verify_dump` being called at all** is its own history line:
`136f53af` — the verifier was "written, tested and never called; the
export wrote a manifest listing the checks and left them for a
reader." Now `main:174` dumps the just-converted f16 and refuses to
quantise a file whose layout is wrong. `_dump_command:46` locates
the dumper (`gguf-dump` console script first, legacy
`gguf-py/scripts/gguf_dump.py` second; `86dda9ec` — upstream removed
the script, and hardcoding it made verification fail on conversions
that had worked, "the worst kind of check"). `--dry-run` prints every
command and skips dump/verify/quantise side effects (still writes the
manifest).

**Residual inconsistency (verified in current code):** the manifest's
`verify` list still reads `"24 * 2 split ssm_beta/ssm_alpha tensors, no
fused ones"` (`main`, manifest construction), while `verify_dump`
accepts the fused layout. The manifest text describes the pre-`86dda9ec`
rule. Flagged, not fixed — this section is read-only research.

**UNVERIFIED:** no conversion was run for this review (no pinned
llama.cpp checkout exercised); all export claims rest on code +
`tests/test_export_gguf.py` fixtures + commit-message measurements.

---

## Appendix — fix commits cited

| hash | fix |
|---|---|
| `e038384e` | Train only turns that produced a gate-accepted part |
| `070c0469` | Tool definitions into rendered prompt; loss starts after role header |
| `30c8c849` | Wire-format tool args parsed for Qwen3.5 template; mask proven against it |
| `6aa7ab46` | Marker-route turn ends at next marker (not content start); text-only merge default, zero-change refusal |
| `ea822b21` | `rendered_turns` — mask stays in message indices when tool runs collapse |
| `355d479d` | One-pass token bounds via offset mapping (was quadratic re-encode) |
| `58751938` | Concurrent tokenisation (11 of 12 cores idle) |
| `1eb919d8` | Cast both operands in chunked matmul (bf16 rows vs fp32 head) |
| `3e033d8d` | Loss path fixed; `num_items_in_batch` normalisation (8× loss bug) |
| `4bb193f3` | Chunked loss crash on second loss-carrying chunk (shadowed counter) |
| `46688eb3` | Correction: loss bug does crash; CI never ran the loss tests |
| `810f93a3` | Backward bf16 `index_put` cast (invisible under fp32 CPU tests) |
| `b726249b` | Keep vocab head in bf16 (Tensor Cores; 2.54→1.27 GiB) |
| `39b3c3ba` | `group_by_length` sampling; DDP unused-parameter check left on |
| `41a2edbd` | `offload_activations` — saved tensors to host via hooks |
| `a999d93f` | `--offload-activations` flag (refused with `--stock-loss`) |
| `e90878e4` | `offload_checkpoints` rewires checkpoint fn; DDP unwrap for head/backbone |
| `9276afa2` | Refuse >10% silent row drops (`check_drops`) |
| `4e14d218` | `clean_corpus.py` — three lossless edits + byte-identity gate |
| `1c4d064f` | Kept pairs keep their thinking; corpus hash-pinned, out of git |
| `64e6e914` | Deterministic 15% keep-sample of aborted pairs (recovery behaviour) |
| `14e35738` | CPU merge; refuse partial merges by tensor count |
| `70a976c5` | `--merge-only` on one card after two-rank training |
| `86dda9ec` | Adapter device follows merge device; `gguf-dump` discovery; fused-SSM acceptance |
| `c0ab1e2b` | Per-rank `LOCAL_RANK` device placement |
| `dc053aa0` | Agent loop protocol: harness-held program, gate owns acceptance |
| `0c686e8f` | Scored agent conversation (`agent_arms.py`) |
| `0499f58f` | `--agent-loop` flag on `run_arm` |
| `80932577` | Agent arm scores fenced/passing program; `gate_from` from DfAM; prompt byte-identical to corpus |
| `b7ee0723` | Opt-in `stop_on_pass` for rollout collection |
| `cd802074` | `EndpointPool` dynamic dispatch (least-busy, per-case) |
| `8d9d7913` | `top_k`/`presence_penalty` flags for spec I5 |
| `5ef93d5c` | GGUF traps made mechanical (`verify_dump`/`verify_config`) |
| `136f53af` | Export actually calls `verify_dump`; `--mmproj` copies |
| `f71eb042` | Real dump format parsing; `--no-mtp` in invocation; compile-checked patches |

Hashes verified with `git log --oneline` / `git show` against the
files above. Measurement claims quoted from commit messages and
`docs/runbooks/train-on-rental.md` are **UNVERIFIED** by re-execution.
