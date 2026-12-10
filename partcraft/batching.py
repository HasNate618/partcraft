"""How much of the compute is spent on padding.

The collator pads every batch to its own longest row. With rows drawn at random, one 51,642-token
transcript in a batch of 800-token ones makes all of them 51,642 tokens long, and the forward,
backward and recompute are paid on the padding. On the v2 corpus that is the difference between
roughly 1.8x and 1.1x the real content, which is the same order as every other optimisation
combined -- so it is worth a number rather than a comment.

This is measurement only. The sampler that does the grouping is transformers' own
`LengthGroupedSampler`, selected with `train_sampling_strategy="group_by_length"`, which already
infers lengths from a dataset whose items carry `input_ids` and handles the distributed case.
"""

from __future__ import annotations

from collections.abc import Sequence


def padding_multiplier(lengths: Sequence[int], batch_size: int, order: Sequence[int]) -> float:
    """Compute paid per token of real content, for one pass in ``order``.

    One is perfect: every batch happens to hold rows of equal length. Pass the natural index order
    to measure a perfectly length-sorted run, or a shuffled order to measure what random batching
    costs.
    """
    if not lengths:
        return 1.0
    if batch_size < 1:
        raise ValueError("batch_size must be at least one row")
    paid = 0
    content = 0
    for start in range(0, len(order), batch_size):
        batch = order[start : start + batch_size]
        longest = max(lengths[index] for index in batch)
        paid += longest * len(batch)
        content += sum(lengths[index] for index in batch)
    return paid / content if content else 1.0
