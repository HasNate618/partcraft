"""The padding waste, measured on the corpus shape rather than asserted.

These tests are the arithmetic behind the money argument in the readiness review. They need no
device: the waste is a property of row lengths and batch composition.
"""

from __future__ import annotations

import random

import pytest

from partcraft.batching import padding_multiplier


def corpus_like(n: int = 500, seed: int = 11) -> list[int]:
    """Row lengths shaped like the v2 corpus: median ~13k, a long tail past 50k."""
    rng = random.Random(seed)
    lengths = [int(rng.lognormvariate(9.5, 0.7)) for _ in range(n)]
    lengths[:5] = [51_642, 48_000, 44_000, 40_000, 36_000]
    return lengths


def test_random_batching_wastes_nearly_double_on_a_corpus_shaped_distribution():
    """The number that justifies length grouping at all."""
    lengths = corpus_like()
    order = list(range(len(lengths)))
    random.Random(1).shuffle(order)

    assert padding_multiplier(lengths, 4, order) > 1.7


def test_a_length_sorted_pass_is_close_to_no_waste():
    """The floor the sampler is trying to reach."""
    lengths = corpus_like()
    order = sorted(range(len(lengths)), key=lambda index: lengths[index])

    assert padding_multiplier(lengths, 4, order) < 1.2


def test_a_single_fixed_pad_is_far_worse_than_either():
    """Padding the whole corpus to its longest row is the trap this replaces."""
    lengths = corpus_like()
    batch = 4
    fixed = max(lengths) * len(lengths) / sum(lengths)

    assert fixed > 4.0
    assert padding_multiplier(lengths, batch, sorted(range(len(lengths)),
                                                     key=lambda i: lengths[i])) < 1.2


def test_equal_rows_cost_exactly_one():
    assert padding_multiplier([100] * 8, 4, list(range(8))) == 1.0


def test_an_empty_pass_is_one_not_a_division_by_zero():
    assert padding_multiplier([], 4, []) == 1.0


def test_a_batch_size_below_one_is_refused():
    with pytest.raises(ValueError, match="batch_size"):
        padding_multiplier([1, 2, 3], 0, [0, 1, 2])
