# V2 fine-tune readiness — the current issue

Date: 2026-12-10. Revised after review. Status: **the budget is no longer the blocker.**

The first version of this document said $60 was 30–60% short of the full corpus. That
was wrong, and it was wrong for one reason: the throughput anchor was off by 2×. With
the corrected anchor, the full corpus fits the budget on 2× A16. What remains is code
that must be fixed before spending, and a corpus that is 70% dead tokens.

## Correction 1: Run 1 measured 237 tok/s per card, not 117

`results/train.log` line 1 records one epoch: `tokens: 948800` for 647 examples, so
1,466.5 tokens per row, not the ~720 that was assumed. The run did 2 epochs in
7,992 s, which is 1,897,600 tokens / 7,992 s = **237.4 tok/s on one A16**.

The 117 figure divided one epoch of tokens by two epochs of wall clock. It has been
propagated through this document and through every budget estimate built on it.

Revised budget, using the measured rate and no credit for `fla`:

| corpus | tokens | 1 epoch, 2×A16 @ 474 tok/s | cost |
|---|---:|---:|---:|
| raw combined | 77.09M | 45.3 h | $43 |
| **cleaned, measured** | **37.60M** | **22.1 h** | **$21** |
| cleaned, 2 epochs | 75.20M | 44.2 h | **$42** |

One card costs the same in dollars and twice the wall clock (31.3 h for one epoch), because the
price ratio is exactly the card ratio. Two epochs of the full cleaned corpus fit in $60 with room.

$60 buys 63.7 h. **The full corpus fits at one epoch.** The remaining risk is that
per-token cost rises at 32k–64k context, which only the preflight can settle — but the
margin is now wide enough that a 40% slowdown still fits.

## Correction 2: 70% of the corpus is reasoning the loss never sees

Measured over both corpus files, counting `reasoning_content` and `content`:

| corpus | all chars | in `train_on` | untrained |
|---|---:|---:|---:|
| `corpus-v2.jsonl` | 199.1M | 59.4M (**29.8%**) | 139.8M (70.2%) |
| `corpus-v2-over64k.jsonl` | 33.4M | 4.5M (**13.5%**) | 28.9M (86.5%) |

The cause is the aborted-turn pattern. 1,667 of 2,434 rows (68.5%) and **144 of 144**
over-64k rows contain an assistant turn that ran out of output space — tens of
thousands of characters of truncated `reasoning_content`, no tool call — followed by
the harness nudge (`<tool_response>You ran out of output space before calling a tool…`).

Two things make that expensive rather than harmless:

1. The nudge arrives as a `user` message whose content **starts with `<tool_response>`**,
   and Qwen3.5's template only strips prior `think` blocks when it can see a plain user
   query. So the dead reasoning is **rendered into the prompt**.
2. It carries `label = -100`, so none of it is trained on.

Verified directly rather than argued: on 25 sampled rows, the untrained assistant's
`reasoning_content` appears verbatim in the rendered prompt **25 of 25 times**. Example:
`v2-0001` has an untrained assistant turn with 47,112 characters of reasoning that
renders into 174,863 characters of context.

So the model pays to forward, checkpoint and recompute ~70% of its tokens in order to
compute a loss on the other 30%. That is where the run time and the VRAM go.

## The clean-up that makes 64k fit without dropping a row

Dropping rows is unnecessary. Three edits are lossless with respect to every `train_on`
turn:

1. Drop messages after `max(train_on)` — no gradient depends on them.
2. Drop the `(aborted assistant, nudge)` pair when the follow-up turn writes its own
   reasoning (median 16,809 characters), because the model is not being taught to
   continue from a dead turn.
3. Strip `reasoning_content` from **untrained** failed attempts, keeping their
   `tool_calls` and the tool response. This also matches inference, where prior turns'
   think blocks are not re-fed.

Reported effect (to be re-measured with our tokenizer before it is believed): 78.19M →
36.91M tokens, longest row 51,642, **100% of 2,578 rows under 65,536**, 96.4% under
32,768. That removes the 131k requirement entirely.

This is a dataset change, so it needs the same gate as any other: every `train_on` turn
must survive byte-identical, and the mask must be re-verified on all 2,578 rows.

## Correction 3: the `loss.py` bug crashes, and the reason it survived is worse

`partcraft/loss.py` shadowed its own counter inside the chunk loop: `rows` started as a count, was
reassigned to a `[n, hidden]` tensor, and was then accumulated into the count. With two non-empty
chunks the second one tries to broadcast its shape onto the first and raises
`RuntimeError: output with shape [1, 6] doesn't match the broadcast shape [2, 6]`.

Fixed by deleting the accumulator, which was never read — `backward` scales by the caller's
`denominator`. `test_uneven_chunks_where_some_hold_no_loss_at_all` puts loss on a scattered tail
with a hole, so chunks differ in size and one is empty, which is what a real transcript looks like.
It fails on the old code and passes on the new.

The reason it survived is the part that matters: **`tests/test_loss.py` never runs.** It opens with
`pytest.importorskip("torch")`, torch is behind the `[train]` extra, and CI runs a bare
`uv run pytest -q` (`.github/workflows/ci.yml:36`). So the file reports `1 skipped` locally and in
CI, and the chunked loss — the module that decides what the model is taught — has had no automated
coverage at all. It was verified once, by hand, on the rented box.

Measured now, with CPU torch in a throwaway environment: 15 loss tests pass.

## Other confirmed gaps

- Length grouping is now on, via transformers 5's `train_sampling_strategy="group_by_length"`.
  The old `group_by_length=True` boolean no longer exists in this version.
- `ddp_find_unused_parameters` stays **True**. Turning it off, as recommended, would fail the
  second rank: `target_modules="all-linear"` adapts the vision tower too, and a text-only batch
  never gives those parameters a gradient.
- `merge_adapter` now targets `AutoModelForCausalLM` — the class training loads — and merges on
  the CPU, because it needs two bf16 copies of the base at once (16 GiB on a 15 GiB card). It
  refuses a merge that changed fewer tensors than the adapter adapts, which is what a partial peft
  match looks like. `--multimodal` opts into `Qwen3_5ForConditionalGeneration` if `visual.*` is ever
  needed in the checkpoint; the shipping path is text-only plus the stock mmproj.
- The mask bug behind `v2-1892` is explained by the same aborted turns: an empty
  assistant message followed directly by the next assistant turn is what produces two
  consecutive assistant messages. Cleaning the corpus removes most of it; the
  consecutive-assistant alignment still needs a real fix in `partcraft/training.py`.

## What is ready vs not

| Piece | State |
|---|---|
| Curated corpus | done — 2,434 + 144 rows, but 70% dead tokens (above) |
| Clean held-out eval | `data/cases/eval-v2/prompts.jsonl`, 363 cases, verified disjoint from the corpus |
| Paired delta + McNemar | `partcraft/compare.py` — merged into main |
| GGUF from Run 1 | 6 files; split q8_0 + q4_k_m + mmproj load on a laptop |
| GGUF export script | done — `scripts/export_gguf.py`, checks testable without llama.cpp |
| Loss test coverage | fixed locally; **still skipped in CI** — torch is behind `[train]` |
| Mask fix | done — message-index alignment and the role-header leak |
| Length grouping | done — `train_sampling_strategy="group_by_length"` |
| Corpus in git | not tracked; `corpus-v2-clean.manifest.json` pins its sha256 |

## Eval is the second-largest cost, and it was not planned

Measured by tokenizing 400 corpus rows: the model must **generate 8,565 tokens per case at the
median and 10,515 at the mean** (p90 20,303, max 48,807) — reasoning, tool-call arguments and
summary across every turn. A full 363-case pass is **3.82M generated tokens**.

Decode on an A16 is bandwidth-bound, so this is not small:

| arm | size | est. tok/s | GPU-h for 363 | cost |
|---|---|---|---|---|
| bf16 merged | 8.0 GB | ~22 | 48 | $45 |
| Q8_0 | 4.3 GB | ~38 | 28 | $26 |
| Q4_K_M | 2.6 GB | ~55 | 19 | $18 |

Four arms on the full bank is $108–181, more than the entire budget. The plan is therefore a
measured split: run a 10-case pilot per arm on the box, read the real tok/s, and size the subset from
`tokens x $0.942 / (3600 x tok/s x 2 cards)`. At 22 tok/s that is ~115 cases for all four arms inside
the ~$17 that two epochs of training leaves; at 40 tok/s it is ~210. Below 15 tok/s, spend the budget
on bf16 against base on the full bank and take the quantized arms on 60 cases.

Eval has to happen on the box before it is destroyed: the development machine has no CUDA device,
and 3.82M tokens through a CPU at 32k context is weeks. The merged bf16 directory is the artifact
worth keeping — every quant is derived from it, on any CPU, afterwards.

## Decisions taken

1. **Clean the corpus (Variant F)** — done, 2,578 rows, 37.60M tokens, 93.4% fitting at 32768.
   Aborted-turn pairs are kept at a deterministic 15% sample so the recovery behaviour stays in the
   data as conditioning.
2. **Mask fix** — done: message-index alignment through `rendered_turns()`, and the role-header leak
   in `_marker_offsets`. Both proven on the real tokenizer across the corpus.
3. **Text-only merge plus the stock mmproj** — done; `export_gguf.py` verifies the dump at runtime.
4. **Preflight, scoped** — the parity half only (`--skip-smoke`, ~$0.10). The 20-step length sweep
   was $3.30 to measure lengths this run never trains at.
