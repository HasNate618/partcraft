"""The held-out bank builder: what it refuses, and why those refusals matter.

The bank is only useful if it is (a) in the corpus's prompt distribution and (b) disjoint from
everything already trained on. Both are gates here, so both are testable without a teacher or a
network: the generator call is the only part that needs the real API.
"""

from __future__ import annotations

import json
import shutil
from collections import Counter
from pathlib import Path

import pytest

from scripts.build_heldout_v3 import (
    Gate,
    held_out_prompts,
    mentions_material,
    stratified_subset,
    subscription_key,
)

# --- the material gate ------------------------------------------------------------


@pytest.mark.parametrize(
    "prompt",
    [
        "A doorstop wedge for a 25 mm gap, printed in PLA.",
        "I want a hook for my coats, PETG preferred.",
        "A 3D-printable tray for the kitchen sink.",
        "Something to hold my phone; I'll print it on my printer.",
        "A nylon bushing for an 8 mm shaft.",
    ],
)
def test_a_material_or_printer_mention_is_refused(prompt):
    """The corpus never names a material -- 0 of 2,578 prompts -- so a bank that does is off-
    distribution, and the tuned model has never seen that phrasing."""
    assert mentions_material(prompt)


@pytest.mark.parametrize(
    "prompt",
    [
        "My desk drawer is a mess of pens, I need an insert tray that splits it into pockets.",
        "A wing nut for an M8 bolt: 40 mm wing span, 16 mm tall body, 8.4 mm clearance hole.",
        "Something to stop the door slamming when the window is open.",
    ],
)
def test_ordinary_prompts_pass_the_material_gate(prompt):
    assert not mentions_material(prompt)


def test_the_gate_counts_each_reason_separately():
    gate = Gate(counts=Counter(), prompts=[])

    assert gate.accept("A pen cup, printed in PLA.", strict_bed=False) is False
    assert gate.accept("A pen cup for a 90 mm desk tidy.", strict_bed=False) is True
    assert gate.counts["material"] == 1


# --- disjointness -----------------------------------------------------------------


def test_an_exact_repeat_of_a_training_prompt_is_refused():
    trained = ["A doorstop wedge for a 25 mm gap under a door: 100 mm long, 40 mm wide."]
    gate = Gate(counts=Counter(), prompts=list(trained))

    assert gate.accept(trained[0], strict_bed=False) is False
    assert gate.counts["duplicate"] == 1


def test_a_near_duplicate_of_a_training_prompt_is_refused():
    """'a cup for pens' and 'a pen cup' are the same case to a model trained on both."""
    trained = [
        "A wall-mount bracket for a 32 mm curtain rod: 90 mm tall back plate, 45 mm standoff."
    ]
    gate = Gate(counts=Counter(), prompts=list(trained))

    worded = (
        "A wall-mount bracket for a 32 mm curtain rod: 90 mm tall back plate, 45 mm standoff, "
        "4 mm walls."
    )
    assert gate.accept(worded, strict_bed=False) is False
    assert gate.counts["near_duplicate_or_held_out"] == 1


def test_an_unrelated_prompt_is_kept_and_then_becomes_held_out():
    gate = Gate(counts=Counter(), prompts=["A soap dish for the kitchen sink: 130 mm long."])

    fresh = "My webcam sits too low, I want a bracket that hooks over the monitor."
    assert gate.accept(fresh, strict_bed=False) is True
    # The second copy is now a duplicate of the first acceptance.
    assert gate.accept(fresh, strict_bed=False) is False


def test_held_out_prompts_reads_both_shapes(tmp_path):
    cases = tmp_path / "cases.jsonl"
    cases.write_text(json.dumps({"case_id": "c1", "prompt": "A pen cup."}) + "\n")
    corpus = tmp_path / "corpus.jsonl"
    corpus.write_text(
        json.dumps(
            {
                "case_id": "v2-0001",
                "messages": [
                    {"role": "system", "content": "ignored"},
                    {"role": "user", "content": "My coats keep ending up on the floor."},
                    {"role": "assistant", "content": "program"},
                ],
                "train_on": [2],
            }
        )
        + "\n"
    )

    prompts = held_out_prompts([Path(cases), Path(corpus)])

    assert prompts == ["A pen cup.", "My coats keep ending up on the floor."]


def test_a_missing_file_is_skipped_rather_than_fatal(tmp_path):
    """The default held-out list names files that a fresh clone may not have."""
    assert held_out_prompts([tmp_path / "absent.jsonl"]) == []


# --- the key ---------------------------------------------------------------------


def test_the_subscription_key_is_never_written_to_the_bank(tmp_path):
    """The key is read at run time; a manifest that recorded it would leak on commit."""
    if shutil.which("vultr") is None:
        pytest.skip("the vultr CLI is a local-only tool and is not installed here")
    key = subscription_key()
    manifest = json.loads((Path("data/cases/eval-v3") / "manifest.json").read_text()) if (
        Path("data/cases/eval-v3") / "manifest.json"
    ).is_file() else {}

    assert key not in json.dumps(manifest)


# --- the stratified subset --------------------------------------------------------


def _bank(casual: int, dimensioned: int) -> list[dict]:
    rows = []
    for index in range(casual):
        rows.append(
            {"case_id": f"heldout3-{index + 1:04d}", "prompt": "x", "prompt_style": "casual",
             "category": "everyday"}
        )
    for index in range(dimensioned):
        rows.append(
            {"case_id": f"heldout3-{casual + index + 1:04d}", "prompt": "y",
             "prompt_style": "dimensioned", "category": "mechanical"}
        )
    return rows


def test_the_subset_keeps_the_style_mix():
    """casual and dimensioned are different tests; a subset must not drift to one."""
    bank = _bank(115, 103)

    subset = stratified_subset(bank, 150, seed=7)
    styles = Counter(row["prompt_style"] for row in subset)

    assert len(subset) == 150
    assert abs(styles["casual"] / 150 - 115 / 218) < 0.03


def test_the_subset_is_deterministic():
    bank = _bank(115, 103)

    first = [row["case_id"] for row in stratified_subset(bank, 150, seed=7)]
    second = [row["case_id"] for row in stratified_subset(bank, 150, seed=7)]

    assert first == second


def test_a_different_seed_picks_a_different_subset():
    bank = _bank(115, 103)

    assert [r["case_id"] for r in stratified_subset(bank, 150, seed=7)] != [
        r["case_id"] for r in stratified_subset(bank, 150, seed=8)
    ]


def test_a_subset_at_least_as_large_as_the_bank_returns_everything():
    bank = _bank(10, 10)

    assert len(stratified_subset(bank, 20, seed=1)) == 20
    assert len(stratified_subset(bank, 99, seed=1)) == 20


# --- the case-row shape ------------------------------------------------------------


def test_to_case_round_trips_through_the_bank_loader(tmp_path):
    """run_arm and compare_arms load through load_cases, which refuses prompt-only rows -- the
    serving shape (case_id+prompt) is not a bank shape. to_case is the bridge, and open_ended
    with spec=None is the established shape for a case nobody authored dimensions for."""
    from partcraft.evaluation import load_cases, validate_cases
    from scripts.build_heldout_v3 import to_case

    row = {
        "case_id": "heldout3-0001",
        "prompt": "A pen cup for a 90 mm desk tidy.",
        "prompt_style": "dimensioned",
        "category": "organizers",
    }
    path = tmp_path / "cases.jsonl"
    path.write_text(json.dumps(to_case(row)) + "\n")

    cases = load_cases(path)
    validate_cases(cases)

    assert len(cases) == 1
    assert cases[0].family == "open_ended"
    assert cases[0].spec is None
    assert cases[0].assertable is False
    assert cases[0].split == "eval"
