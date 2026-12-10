"""The chunked loss must be the same loss, to the last gradient.

This is the test that would have caught the constant-8.383-loss bug. The function is compared
against a plain full-length cross-entropy on both the value and the gradients, across chunk sizes
and with the `num_items_in_batch` scaling that modern transformers relies on.
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch", reason="torch is a training extra, not a test dependency")

import torch.nn.functional as F  # noqa: E402

from partcraft.loss import chunked_lm_loss  # noqa: E402
from partcraft.training import IGNORE_INDEX  # noqa: E402

VOCAB, HIDDEN, POSITIONS = 13, 6, 11


def _fixture(seed: int = 7):
    generator = torch.Generator().manual_seed(seed)
    hidden = torch.randn(1, POSITIONS, HIDDEN, generator=generator, requires_grad=True)
    head = torch.nn.Linear(HIDDEN, VOCAB, bias=False)
    with torch.no_grad():
        head.weight.copy_(torch.randn(VOCAB, HIDDEN, generator=generator))
    labels = torch.randint(0, VOCAB, (1, POSITIONS), generator=generator)
    # A chat row: the prompt is read, not trained. Two positions carry loss at the end.
    labels[:, : POSITIONS - 2] = IGNORE_INDEX
    return hidden, head, labels


def _reference(hidden, head, labels):
    logits = head(hidden[:, :-1]).float()
    return F.cross_entropy(
        logits.reshape(-1, VOCAB), labels[:, 1:].reshape(-1), ignore_index=IGNORE_INDEX
    )


@pytest.mark.parametrize("chunk", [1, 2, 3, 5, 10, 64])
def test_the_chunked_loss_equals_the_reference_to_the_last_digit(chunk: int) -> None:
    hidden, head, labels = _fixture()
    expected = _reference(hidden, head, labels)
    actual = chunked_lm_loss(hidden, head, labels, chunk=chunk)
    assert actual.item() == pytest.approx(expected.item(), abs=1e-6)


@pytest.mark.parametrize("chunk", [1, 4, 64])
def test_the_gradients_do_not_depend_on_the_chunk_size(chunk: int) -> None:
    reference_hidden, reference_head, labels = _fixture()
    expected = _reference(reference_hidden, reference_head, labels)
    expected.backward()
    expected_hidden = reference_hidden.grad.clone()
    expected_weight = reference_head.weight.grad.clone()

    hidden, head, labels = _fixture()
    actual = chunked_lm_loss(hidden, head, labels, chunk=chunk)
    actual.backward()

    assert torch.allclose(hidden.grad, expected_hidden, atol=1e-6)
    assert torch.allclose(head.weight.grad, expected_weight, atol=1e-6)


def test_a_window_denominator_scales_the_sum_not_the_mean() -> None:
    """The bug that made the logged loss 8x too large: the divisor is the window, not the batch."""
    hidden, head, labels = _fixture()
    scored = int(labels[:, 1:].ne(IGNORE_INDEX).sum())
    mean = chunked_lm_loss(hidden, head, labels, chunk=4)
    scaled = chunked_lm_loss(hidden, head, labels, chunk=4, num_items_in_batch=scored * 8)
    assert scaled.item() == pytest.approx(mean.item() / 8, rel=1e-6)


def test_a_bfloat16_forward_still_matches_the_reference() -> None:
    """Training runs in bf16; the equivalence has to survive the cast."""
    hidden, head, labels = _fixture()
    expected = _reference(hidden, head, labels)
    mixed = torch.nn.Linear(HIDDEN, VOCAB, bias=False)
    with torch.no_grad():
        mixed.weight.copy_(head.weight)
    actual = chunked_lm_loss(hidden.bfloat16(), mixed.bfloat16(), labels, chunk=3)
    assert actual.item() == pytest.approx(expected.item(), abs=2e-2)


def test_the_head_gradient_is_chunk_independent() -> None:
    """A trainable head is the only way to prove the custom backward is correct end to end."""
    reference_hidden, reference_head, labels = _fixture()
    _reference(reference_hidden, reference_head, labels).backward()
    expected_weight = reference_head.weight.grad.clone()

    hidden, head, labels = _fixture()
    chunked_lm_loss(hidden, head, labels, chunk=2).backward()

    assert torch.allclose(head.weight.grad, expected_weight, atol=1e-5)


def test_a_batch_with_nothing_to_score_returns_a_differentiable_zero() -> None:
    hidden, head, labels = _fixture()
    labels[:] = IGNORE_INDEX
    loss = chunked_lm_loss(hidden, head, labels, chunk=4)
    assert loss.item() == 0.0
    loss.backward()
    assert hidden.grad is not None


def test_a_chunk_of_zero_positions_is_refused() -> None:
    hidden, head, labels = _fixture()
    with pytest.raises(ValueError):
        chunked_lm_loss(hidden, head, labels, chunk=0)


def test_uneven_chunks_where_some_hold_no_loss_at_all():
    """The chunk boundary lands inside the prompt, so chunks differ in size and one is empty.

    A fixture with loss on only the last two positions exercises exactly one non-empty chunk, which
    is why a shadowed accumulator inside the chunk loop survived here. Real transcripts put loss on
    a scattered tail, so chunks of different sizes and wholly-empty chunks are the normal case.
    """
    hidden, head, labels = _fixture()
    with torch.no_grad():
        generator = torch.Generator().manual_seed(3)
        labels[:] = torch.randint(0, VOCAB, labels.shape, generator=generator)
        labels[:, :4] = IGNORE_INDEX   # chunk 0 empty at small sizes
        labels[:, 7:9] = IGNORE_INDEX  # a hole in the middle, so later chunks shrink
    reference = _reference(hidden, head, labels)

    for chunk in (2, 3, 5, 7):
        hidden.grad = None
        loss = chunked_lm_loss(hidden, head, labels, chunk=chunk)
        assert torch.allclose(loss, reference, atol=1e-6), f"chunk={chunk} changed the value"
        gradient = torch.autograd.grad(loss, hidden)[0]
        expected = torch.autograd.grad(reference, hidden, retain_graph=True)[0]
        assert torch.allclose(gradient, expected, atol=1e-5), f"chunk={chunk} changed the gradient"


def _head(torch, weight):
    """The bias-free vocabulary head the chunked loss expects, around a given weight matrix."""
    module = torch.nn.Module()
    module.weight = torch.nn.Parameter(weight)
    return module


def test_bf16_weights_backward_does_not_mix_dtypes():
    """The GPU failure, reproduced on CPU: index_put refuses bf16 into the fp32 accumulator.

    Every other test here uses fp32 weights, where ``gradient @ weight`` is already fp32 and the
    dtype mismatch cannot occur. On the rented box the 4-bit weights dequantise to bf16, and the
    first backward pass raised "Index put requires the source and destination dtypes match".
    """
    torch = pytest.importorskip("torch")

    torch.manual_seed(0)
    hidden = torch.randn(2, 5, 32, dtype=torch.bfloat16, requires_grad=True)
    head = _head(torch, torch.randn(64, 32, dtype=torch.bfloat16))
    labels = torch.randint(0, 64, (2, 5))
    labels[0, :2] = IGNORE_INDEX

    loss = chunked_lm_loss(hidden, head, labels, chunk=3)
    loss.backward()

    assert hidden.grad is not None and hidden.grad.dtype == torch.bfloat16
    assert head.weight.grad is not None and head.weight.grad.dtype == torch.bfloat16
    assert torch.isfinite(hidden.grad.float()).all()
    assert torch.isfinite(head.weight.grad.float()).all()


def test_bf16_gradients_match_the_fp32_reference():
    """The cast must not change the answer, only its dtype."""
    torch = pytest.importorskip("torch")

    torch.manual_seed(1)
    hidden = torch.randn(1, 4, 32)
    weight = torch.randn(64, 32)
    labels = torch.randint(0, 64, (1, 4))

    def grads(h, w):
        h = h.clone().requires_grad_(True)
        head = _head(torch, w)
        chunked_lm_loss(h, head, labels, chunk=3).backward()
        return h.grad.float(), head.weight.grad.float()

    fp32_hidden, fp32_weight = grads(hidden, weight)
    bf16_hidden, bf16_weight = grads(hidden.bfloat16(), weight.bfloat16())

    torch.testing.assert_close(bf16_hidden, fp32_hidden, atol=5e-2, rtol=5e-2)
    torch.testing.assert_close(bf16_weight, fp32_weight, atol=5e-2, rtol=5e-2)
