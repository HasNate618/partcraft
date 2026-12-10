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
| **cleaned, measured** | **34.91M** | **20.5 h** | **$19** |
| cleaned, 2 epochs | 69.82M | 41.0 h | **$39** |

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
- `merge_adapter` targets `Qwen3_5ForConditionalGeneration` and refuses a checkpoint
  without `visual.*`, but the only GGUF that loads was built text-only
  (`Qwen3_5ForCausalLM` + stock mmproj). Needs a `--text-only` path.
- The mask bug behind `v2-1892` is explained by the same aborted turns: an empty
  assistant message followed directly by the next assistant turn is what produces two
  consecutive assistant messages. Cleaning the corpus removes most of it; the
  consecutive-assistant alignment still needs a real fix in `partcraft/training.py`.

## What is ready vs not

| Piece | State |
|---|---|
| Curated corpus | done — 2,434 + 144 rows, but 70% dead tokens (above) |
| Clean held-out eval | `eval.jsonl` 48, `eval_sampled.jsonl` 175, `eval_open_ended.jsonl` 12 |
| Paired delta + McNemar | `partcraft/compare.py` — merged into main |
| GGUF from Run 1 | 6 files; split q8_0 + q4_k_m + mmproj load on a laptop |
| GGUF export script | done — `scripts/export_gguf.py`, checks testable without llama.cpp |
| Loss test coverage | fixed locally; **still skipped in CI** — torch is behind `[train]` |
| Mask fix | done — message-index alignment and the role-header leak |
| Length grouping | done — `train_sampling_strategy="group_by_length"` |
| Corpus in git | not tracked; `corpus-v2-clean.manifest.json` pins its sha256 |

## Open decisions

1. **Clean the corpus (Variant F) or train it raw.** Raw fits the budget at ~$43–50;
   cleaned is ~$20 and makes 64k unnecessary. Cleaning needs its own gate.
2. **Mask fix**: resolve consecutive-assistant alignment, prove on all 2,578 rows, commit.
3. **Merge/GGUF fork**: text-only export plus the stock projector, or multimodal and
   regenerate the mmproj.
4. **Preflight first** (~$3) to confirm the per-token cost at 32k/64k on the real box.
