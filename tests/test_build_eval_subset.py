"""The frozen subset must keep the bank's mix and be reproducible to the case id."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from build_eval_subset import largest_remainder, stratified_subset  # noqa: E402


def bank():
    rows = []
    for category, n in (("open", 40), ("clips", 30), ("boxes", 30)):
        for i in range(n):
            style = "casual" if i % 2 == 0 else "dimensioned"
            rows.append(
                {
                    "case_id": f"{category}-{i:03d}",
                    "category": category,
                    "prompt_style": style,
                }
            )
    return rows


def test_allocation_sums_to_the_total_and_tracks_the_weights():
    weights = {"a": 40, "b": 30, "c": 30}
    taken = largest_remainder(50, weights)
    assert sum(taken.values()) == 50
    for key, weight in weights.items():
        assert abs(taken[key] - 50 * weight / 100) < 1


def test_the_subset_keeps_every_stratum_in_proportion():
    subset = stratified_subset(bank(), 50, seed=7)
    assert len(subset) == 50
    counts = {}
    for row in subset:
        key = (row["category"], row["prompt_style"])
        counts[key] = counts.get(key, 0) + 1
    # Each (category, style) cell holds 10-20 of 100; at 50 draws it keeps roughly half.
    for key, cells in counts.items():
        assert cells >= 3, key
    assert len(counts) == 6


def test_the_subset_is_seeded_and_sorted():
    rows = bank()
    first = stratified_subset(rows, 50, seed=20261212)
    again = stratified_subset(rows, 50, seed=20261212)
    assert [r["case_id"] for r in first] == [r["case_id"] for r in again]
    assert [r["case_id"] for r in first] == sorted(r["case_id"] for r in first)
    other = stratified_subset(rows, 50, seed=1)
    assert [r["case_id"] for r in first] != [r["case_id"] for r in other]


def test_the_subset_never_invents_cases():
    rows = bank()
    subset = stratified_subset(rows, 25, seed=3)
    assert {r["case_id"] for r in subset} <= {r["case_id"] for r in rows}
