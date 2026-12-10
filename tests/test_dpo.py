"""A preference pair is only a lesson if both answers were answers to the same question.

These tests are cheap and they guard the one failure mode that would corrupt the whole DPO stage
without any visible symptom: rebuilding the prompt instead of recovering it, pairing answers to
different questions, or letting a frozen-bank case into training.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from partcraft.dpo import build_pairs, leakage, write_rows

PAIRS = Path("data/sft/corpus-pairs-rejudged.jsonl")
MANIFEST = Path("data/manifests/corpus-vault.jsonl")
ROWS = Path("data/sft/corpus-vault.jsonl")
PAIR_PROMPTS = Path("data/sft/pair-prompts.jsonl")
HELD_OUT = [
    Path("data/cases/eval.jsonl"),
    Path("data/cases/eval_open_ended.jsonl"),
    Path("data/cases/eval_sampled.jsonl"),
    Path("data/cases/dev.jsonl"),
    Path("data/cases/dev_open_ended.jsonl"),
    Path("data/cases/dev_hard.jsonl"),
    Path("data/cases/dev_complex.jsonl"),
]


@pytest.fixture(scope="module")
def built():
    return build_pairs(PAIRS, [ROWS, PAIR_PROMPTS])


def test_the_two_prompt_sources_agree_on_the_request_itself() -> None:
    """Where both sources have a case, they must name the same request.

    They are not identical: a repair transcript ends with the complaint about the failed program,
    and the manifest does not carry that turn. The request is what has to match, because a pair
    whose arms answer two different requests teaches nothing.
    """
    from_rows, _ = build_pairs(PAIRS, ROWS)
    from_probe, dropped = build_pairs(PAIRS, PAIR_PROMPTS)
    assert dropped == {}
    by_id = {pair.case_id: pair for pair in from_rows}
    overlap = 0
    for pair in from_probe:
        other = by_id.get(pair.case_id)
        if other is None:
            continue
        overlap += 1
        first_user = next(m["content"] for m in pair.messages if m["role"] == "user")
        other_user = next(m["content"] for m in other.messages if m["role"] == "user")
        assert first_user == other_user
    assert overlap > 100, "the two sources should agree on most cases, not a handful"


def test_every_pair_resolves_to_the_prompt_it_answered(built) -> None:
    pairs, dropped = built
    assert len(pairs) > 150, dropped
    assert dropped == {}, dropped
    assert all(pair.messages[-1]["role"] == "user" for pair in pairs)


def test_both_arms_satisfy_the_output_contract(built) -> None:
    pairs, _ = built
    row = pairs[0].to_row()
    assert row["chosen"][0]["content"].startswith("```python")
    assert row["chosen"][0]["content"].rstrip().endswith("```")
    assert row["rejected"][0]["content"].startswith("```python")


def test_a_second_turn_pair_carries_the_first_turn_it_revises(built) -> None:
    pairs, _ = built
    second = [pair for pair in pairs if pair.turn == 2]
    assert second, "the corpus contains two-turn revisions and they must survive into DPO"
    roles = [message["role"] for message in second[0].messages]
    assert roles == ["system", "user", "assistant", "user"]


def test_no_pair_touches_the_frozen_banks(built) -> None:
    pairs, _ = built
    assert leakage(pairs, HELD_OUT) == []


def test_a_pair_whose_prompt_is_missing_is_dropped_rather_than_guessed(tmp_path: Path) -> None:
    pairs_path = tmp_path / "pairs.jsonl"
    pairs_path.write_text(
        '{"case_id": "not-in-the-manifest", "turn": 1, "chosen": "x", "rejected": "y"}\n'
    )
    pairs, dropped = build_pairs(pairs_path, MANIFEST)
    assert pairs == []
    assert dropped == {"no prompt for this case": 1}


def test_the_written_rows_are_trl_conversational(built, tmp_path: Path) -> None:
    pairs, _ = built
    path = write_rows(pairs, tmp_path / "dpo.jsonl")
    import json

    row = json.loads(path.read_text().splitlines()[0])
    assert set(row) >= {"prompt", "chosen", "rejected"}
    assert [message["role"] for message in row["prompt"]][0] == "system"
