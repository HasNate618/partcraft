"""Tests for the sampled eval bank and its leakage guard."""

from __future__ import annotations

import json

from partcraft.evaluation import load_cases
from partcraft.requests import RequestSpec
from scripts.build_eval_bank import EVAL_SEED, build, remove_leaks


def test_the_bank_is_built_from_a_seed_the_sampler_never_trains_on():
    cases = build(40)

    assert len(cases) == 40
    assert {case.split for case in cases} == {"eval"}
    assert EVAL_SEED != 0


def test_a_case_the_corpus_already_asks_is_dropped():
    train = build(20)
    leaked = (train[0],)
    fresh = build(30, seed=EVAL_SEED + 1)

    kept, dropped = remove_leaks(fresh + leaked, train)

    assert dropped == leaked
    assert leaked[0] not in kept


def test_a_reworded_training_request_is_dropped_too():
    """Sampled cases share a vocabulary, so the guard has to read past exact matches."""
    train = build(20)
    original = train[0]
    reworded = type(original)(
        case_id="req-reworded",
        split=original.split,
        tier=original.tier,
        family=original.family,
        assertable=original.assertable,
        spec=original.spec,
        prompt=original.prompt.replace("I need", "I want"),
        request=original.request,
        followup=original.followup,
    )

    kept, dropped = remove_leaks((reworded,), train)

    assert kept == ()
    assert dropped == (reworded,)


def test_collisions_are_dropped_rather_than_aborting_the_build(tmp_path, monkeypatch):
    train_path = tmp_path / "train.jsonl"
    out_path = tmp_path / "eval.jsonl"
    train_cases = build(30)
    from partcraft.casebuilder import write_cases

    write_cases(train_path, train_cases)

    import scripts.build_eval_bank as module

    monkeypatch.setattr(
        module,
        "build",
        lambda count, seed=EVAL_SEED: train_cases[:2] + build(count, seed=EVAL_SEED + 5),
    )

    assert module.main(["--count", "10", "--train", str(train_path), "--out", str(out_path)]) == 0

    written = load_cases(out_path)
    assert written
    assert all(case.case_id not in {c.case_id for c in train_cases} for case in written)
    assert len(written) <= 10


def test_an_eval_case_keeps_the_request_that_produced_it(tmp_path):
    out = tmp_path / "bank.jsonl"
    from partcraft.casebuilder import write_cases

    write_cases(out, build(5))
    cases = load_cases(out)

    assert all(isinstance(case.request, RequestSpec) for case in cases)
    assert json.loads(out.read_text().splitlines()[0])["split"] == "eval"
