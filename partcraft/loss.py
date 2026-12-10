"""Chunked causal cross-entropy: the loss path is the memory problem, not the weights.

`Qwen3.5-4B`'s vocabulary is 248,320 tokens. Materialising a ``[batch, 4096, 248320]`` fp32 tensor
to compute one loss is about 12 GB, which is why a 4-bit 4B model whose weights occupy 4.3 GB ran
out of memory at 4096 positions on a 15 GB card.

Producing the logits in chunks is not enough. Autograd keeps every chunk's logits alive for the
backward pass, so the *retained* total is still ``positions x vocabulary x 4 bytes``: about 4 GB at
4096 positions, whatever the chunk size. Measured, a chunked forward peaked at 5.27 GiB and then
died in backward. The chunk has to span the backward pass too, which means giving autograd an
explicit backward that recomputes one chunk of logits at a time. That is what this module is: the
same arithmetic as a stock causal-LM loss, with a peak bounded by one chunk instead of the sequence.

Three details this must get right, because each one silently produces a wrong number:

* The result is normalised over the whole accumulation window. A function that returns a micro-batch
  mean while the Trainer has stopped dividing by ``gradient_accumulation_steps`` reports a loss
  multiplied by that factor -- we logged a constant 8.383 on a 1.05 loss, which is exactly 8x. A
  loss that is uniformly 8x too large does not look broken; it looks converged.
* Prediction ``t`` is scored against ``labels[t + 1]``, and only positions that carry loss are
  scored. On a chat transcript that is about 48% of tokens.
* The vocabulary head is frozen under QLoRA (``all-linear`` deliberately leaves the output layer
  alone), so the common path needs only the hidden-state gradient. The head gradient is computed
  too when the head is trainable, because a test with a trainable head is the only way to prove the
  backward is correct.

Imported only on a machine with torch; ``partcraft.training`` stays free of it.
"""

from __future__ import annotations

import torch
import torch.nn.functional as F

from partcraft.training import IGNORE_INDEX


def _bounds(length: int, chunk: int):
    for start in range(0, length, chunk):
        yield start, min(start + chunk, length)


class _ChunkedCrossEntropy(torch.autograd.Function):
    """Summed cross-entropy whose backward recomputes logits one chunk at a time."""

    @staticmethod
    def forward(ctx, hidden, weight, labels, chunk, denominator):
        flat_hidden = hidden.reshape(-1, hidden.size(-1))
        flat_labels = labels.reshape(-1)
        total = torch.zeros((), dtype=torch.float32, device=hidden.device)
        for start, stop in _bounds(flat_labels.numel(), chunk):
            chunk_labels = flat_labels[start:stop]
            mask = chunk_labels.ne(IGNORE_INDEX)
            if not bool(mask.any()):
                continue
            # bf16 matmul, then upcast only this chunk: upcasting the weight would be 2.5 GB.
            chunk_rows = flat_hidden[start:stop][mask].to(weight.dtype)
            logits = (chunk_rows @ weight.t()).float()
            total = total + F.cross_entropy(logits, chunk_labels[mask], reduction="sum")
        ctx.save_for_backward(hidden, weight, labels)
        ctx.chunk = chunk
        ctx.denominator = denominator
        return total / denominator

    @staticmethod
    def backward(ctx, grad_output):
        hidden, weight, labels = ctx.saved_tensors
        need_weight = weight.requires_grad
        flat_hidden = hidden.reshape(-1, hidden.size(-1))
        flat_labels = labels.reshape(-1)
        positions, hidden_size = flat_hidden.shape
        grad_hidden = torch.zeros_like(flat_hidden, dtype=torch.float32)
        grad_weight = torch.zeros_like(weight, dtype=torch.float32) if need_weight else None
        scale = grad_output.reshape(()) / ctx.denominator
        for start, stop in _bounds(positions, ctx.chunk):
            chunk_labels = flat_labels[start:stop]
            mask = chunk_labels.ne(IGNORE_INDEX)
            if not bool(mask.any()):
                continue
            rows = flat_hidden[start:stop][mask].to(weight.dtype)
            logits = (rows @ weight.t()).float()
            gradient = torch.log_softmax(logits, dim=-1).exp()
            gradient[torch.arange(gradient.size(0)), chunk_labels[mask]] -= 1.0
            gradient *= scale
            # Fold the cast in once: the matmul against bf16 weights accepts bf16 input.
            gradient = gradient.to(weight.dtype)
            chunk_grad_hidden = torch.zeros(
                stop - start, hidden_size, dtype=torch.float32, device=hidden.device
            )
            # The matmul runs in bf16 against bf16 weights, so its result has to be cast back before
            # it lands in this fp32 accumulator: index_put refuses a bf16 source into a float
            # destination. Under fp32 weights -- which is all the CPU tests could use -- both sides
            # are fp32 and the mismatch never appears.
            chunk_grad_hidden[mask] = (gradient @ weight).float()
            grad_hidden[start:stop] = chunk_grad_hidden
            if grad_weight is not None:
                # Both sides upcast: gradient is bf16 by the fold above, rows is bf16 too, and the
                # accumulator is fp32. Matmul refuses to mix, so the cast has to be explicit.
                grad_weight += gradient.float().t() @ rows.float()
        return (
            grad_hidden.to(hidden.dtype).reshape(hidden.shape),
            None if grad_weight is None else grad_weight.to(weight.dtype),
            None,
            None,
            None,
        )


def chunked_lm_loss(
    last_hidden_state: torch.Tensor,
    head: torch.nn.Module,
    labels: torch.Tensor,
    *,
    chunk: int = 256,
    num_items_in_batch: int | None = None,
) -> torch.Tensor:
    """Token-weighted cross-entropy for a causal LM, with a peak bounded by one chunk.

    ``last_hidden_state`` is the backbone output ``[batch, positions, hidden]``, and ``head`` maps
    hidden to vocabulary. Prediction ``t`` is scored against ``labels[t + 1]``, exactly as a stock
    causal-LM loss does.

    When ``num_items_in_batch`` is given the total is divided by it instead of by the number of
    scored tokens in this micro-batch. That is the contract modern transformers expects from a loss
    function that accepts the argument: the caller accumulates gradients itself, so the returned
    value must already be divided by the size of the window it accumulates over.
    """
    if chunk < 1:
        raise ValueError("chunk must be at least one position")
    if getattr(head, "bias", None) is not None:
        raise TypeError("the chunked loss expects a bias-free vocabulary head")
    shift_labels = labels[:, 1:]
    if shift_labels.size(1) == 0:
        return last_hidden_state.sum() * 0.0
    scored = int(shift_labels.ne(IGNORE_INDEX).sum())
    denominator = num_items_in_batch if num_items_in_batch else max(scored, 1)
    return _ChunkedCrossEntropy.apply(
        last_hidden_state[:, :-1], head.weight, shift_labels, chunk, denominator
    )
