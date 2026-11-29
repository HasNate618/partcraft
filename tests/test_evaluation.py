import hashlib
import json
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

import pytest

from partcraft.evaluation import (
    NUMBER_RE,
    Case,
    case_from_spec,
    load_cases,
    normalize_prompt,
    numeric_signature,
    score_case,
    validate_cases,
)
from partcraft.specs import PartSpec


def plate_spec(**changes) -> PartSpec:
    data = {
        "kind": "plate",
        "use_case": "",
        "units": "mm",
        "L": 40.0,
        "W": 25.0,
        "T": 4.0,
        "height": None,
        "arms": None,
        "holes": [],
        "cuts": [],
        "print": {
            "intent": False,
            "printer": "prusa_mk4_checked-in-profile",
            "material": "PLA",
            "bed": [250.0, 210.0, 210.0],
            "mating": None,
        },
        "notes": "",
        "missing": [],
    }
    data.update(changes)
    return PartSpec.from_dict(data)


def plate_measurement() -> dict:
    return {
        "units": "mm",
        "solid_count": 1,
        "valid": True,
        "watertight": True,
        "volume_mm3": 4000.0,
        "bbox_mm": {
            "x": 40.0,
            "y": 25.0,
            "z": 4.0,
            "min": [-20.0, -12.5, 0.0],
            "max": [20.0, 12.5, 4.0],
        },
        "hole_count": 0,
        "holes": [],
    }


def attempt(*, ok: bool, measurement: dict | None = None, code: str | None = None) -> dict:
    return {
        "ok": ok,
        "measurement": measurement,
        "error": None if code is None else {"code": code},
    }


def assertable_case(prompt: str = "Make a plate.") -> Case:
    return Case("dev-plate-001", "dev", 1, "plate", True, plate_spec(), prompt)


def test_load_cases_parses_spec_and_prompt(tmp_path):
    path = tmp_path / "cases.jsonl"
    path.write_text(
        json.dumps(
            {
                "case_id": "dev-plate-001",
                "split": "dev",
                "tier": 1,
                "family": "plate",
                "assertable": True,
                "spec": plate_spec().to_dict(),
                "prompt": "Make a plate.",
            }
        )
        + "\n"
    )
    (case,) = load_cases(path)
    assert case.spec == plate_spec()
    assert case.prompt == "Make a plate."
    assert case.case_id == "dev-plate-001"
    assert case.split == "dev"
    assert case.tier == 1
    assert case.family == "plate"
    assert case.assertable is True


def test_load_cases_parses_open_ended_case(tmp_path):
    path = tmp_path / "cases.jsonl"
    path.write_text(
        json.dumps(
            {
                "case_id": "dev-open-001",
                "split": "dev",
                "tier": 2,
                "family": "open_ended",
                "assertable": False,
                "spec": None,
                "prompt": "Make a phone stand.",
            }
        )
        + "\n"
    )
    (case,) = load_cases(path)
    assert case.spec is None
    assert case.family == "open_ended"
    assert case.assertable is False


def test_load_cases_skips_blank_lines(tmp_path):
    path = tmp_path / "cases.jsonl"
    path.write_text("\n" + json.dumps({
        "case_id": "dev-open-001",
        "split": "dev",
        "tier": 2,
        "family": "open_ended",
        "assertable": False,
        "spec": None,
        "prompt": "Make a phone stand.",
    }) + "\n\n")
    (case,) = load_cases(path)
    assert case.case_id == "dev-open-001"


def test_open_ended_case_has_no_spec_and_scores_execution_only():
    case = Case("dev-open-001", "dev", 2, "open_ended", False, None, "Make a phone stand.")
    score = score_case(
        case, {"execution": {"ok": True}, "print_verdict": {"print_ready": True}}
    )
    assert score["exec"] is True
    assert score["spec_pass"] is None
    assert score["error_code"] is None
    assert score["unasserted_count"] == 0
    assert score["print_ready"] is True


def test_assertable_case_passes_against_matching_measurement():
    receipt = {"execution": {"ok": True, "measurement": plate_measurement()}}
    score = score_case(assertable_case(), receipt)
    assert score["exec"] is True
    assert score["spec_pass"] is True
    assert score["unasserted_count"] == 0
    assert score["case_id"] == "dev-plate-001"
    assert score["tier"] == 1
    assert score["family"] == "plate"


def test_assertable_case_reports_failure_without_dropping_it():
    receipt = {"execution": {"ok": True, "measurement": plate_measurement()}}
    case = Case(
        "dev-plate-002", "dev", 1, "plate", True, plate_spec(L=41.0), "Make a plate."
    )
    score = score_case(case, receipt)
    assert score["exec"] is True
    assert score["spec_pass"] is False


def test_spec_pass_requires_status_pass_not_unasserted():
    # An unanchored hole leaves the position checks unasserted, so the aggregate
    # status is "unasserted" and the case is not a spec pass.
    hole = {
        "d": 5.0,
        "count": 1,
        "arrangement": "single",
        "anchor": None,
        "spacing": None,
        "direction": None,
    }
    case = Case(
        "dev-plate-003", "dev", 1, "plate", True, plate_spec(holes=[hole]), "Make a plate."
    )
    score = score_case(case, {"execution": {"ok": True, "measurement": plate_measurement()}})
    assert score["spec_pass"] is False
    assert score["unasserted_count"] > 0


def test_missing_measurement_cannot_pass_a_spec_check():
    score = score_case(assertable_case(), {"execution": {"ok": True}})
    assert score["spec_pass"] is False


def test_score_case_is_total_when_evidence_is_missing():
    score = score_case(assertable_case(), {})
    assert score["exec"] is None
    assert score["spec_pass"] is False
    assert score["error_code"] is None
    assert score["print_ready"] is None
    assert score["attempt_count"] == 0
    assert score["first_exec"] is None
    assert score["first_spec_pass"] is None
    assert score["final_exec"] is None
    assert score["final_spec_pass"] is None


def test_open_ended_missing_evidence_is_none_not_pass():
    case = Case("dev-open-001", "dev", 2, "open_ended", False, None, "Make a phone stand.")
    score = score_case(case, {})
    assert score["exec"] is None
    assert score["spec_pass"] is None
    assert score["print_ready"] is None


def test_print_ready_false_and_absent_are_distinct():
    case = Case("dev-open-001", "dev", 2, "open_ended", False, None, "Make a phone stand.")
    refused = score_case(case, {"print_verdict": {"print_ready": False}})
    assert refused["print_ready"] is False
    absent = score_case(case, {"print_verdict": None})
    assert absent["print_ready"] is None
    malformed = score_case(case, {"print_verdict": {"verdict": "passed"}})
    assert malformed["print_ready"] is None


def test_error_code_comes_from_final_execution():
    receipt = {"execution": {"ok": False, "error": {"code": "syntax_error"}}}
    score = score_case(assertable_case(), receipt)
    assert score["exec"] is False
    assert score["error_code"] == "syntax_error"
    assert score["spec_pass"] is False


def test_first_and_final_attempts_separate_a_repaired_failure():
    receipt = {
        "execution": {"ok": True, "measurement": plate_measurement()},
        "attempts": [
            attempt(ok=False, code="syntax_error"),
            attempt(ok=True, measurement=plate_measurement()),
        ],
    }
    score = score_case(assertable_case(), receipt)
    assert score["attempt_count"] == 2
    assert score["first_exec"] is False
    assert score["first_spec_pass"] is None
    assert score["final_exec"] is True
    assert score["final_spec_pass"] is True


def test_first_spec_pass_is_false_when_first_attempt_was_wrong_not_unexecuted():
    wrong = plate_measurement()
    wrong["bbox_mm"]["x"] = 50.0
    receipt = {
        "execution": {"ok": True, "measurement": plate_measurement()},
        "attempts": [
            attempt(ok=True, measurement=wrong),
            attempt(ok=True, measurement=plate_measurement()),
        ],
    }
    score = score_case(assertable_case(), receipt)
    assert score["first_exec"] is True
    assert score["first_spec_pass"] is False
    assert score["final_spec_pass"] is True


def test_open_ended_attempt_spec_pass_is_none_never_false():
    case = Case("dev-open-001", "dev", 2, "open_ended", False, None, "Make a phone stand.")
    receipt = {
        "execution": {"ok": True},
        "attempts": [attempt(ok=False, code="timeout"), attempt(ok=True)],
    }
    score = score_case(case, receipt)
    assert score["first_spec_pass"] is None
    assert score["final_spec_pass"] is None
    assert score["first_exec"] is False
    assert score["final_exec"] is True


def test_case_from_spec_sets_family_and_assertable():
    case = case_from_spec(
        plate_spec(), case_id="dev-plate-001", split="dev", tier=1, prompt="Make a plate."
    )
    assert case.family == "plate"
    assert case.assertable is True
    assert case.spec == plate_spec()


def test_validate_cases_accepts_a_well_formed_case():
    validate_cases([assertable_case()])
    validate_cases(
        [Case("dev-open-001", "dev", 2, "open_ended", False, None, "Make a phone stand.")]
    )


def test_validate_cases_rejects_duplicate_ids():
    with pytest.raises(ValueError, match="unique"):
        validate_cases([assertable_case(), assertable_case()])


def test_validate_cases_rejects_unknown_split():
    case = Case("x", "train", 1, "plate", True, plate_spec(), "Make a plate.")
    with pytest.raises(ValueError, match="split"):
        validate_cases([case])


@pytest.mark.parametrize("tier", [0, 4])
def test_validate_cases_rejects_tiers_outside_one_to_three(tier):
    case = Case("x", "dev", tier, "plate", True, plate_spec(), "Make a plate.")
    with pytest.raises(ValueError, match="tier"):
        validate_cases([case])


def test_validate_cases_rejects_servo_family():
    case = Case("x", "dev", 1, "servo", False, None, "Make a servo mount.")
    with pytest.raises(ValueError, match="servo"):
        validate_cases([case])


def test_validate_cases_requires_spec_iff_assertable():
    assertable_without_spec = Case("x", "dev", 1, "plate", True, None, "Make a plate.")
    with pytest.raises(ValueError, match="spec"):
        validate_cases([assertable_without_spec])
    open_with_spec = Case("y", "dev", 2, "open_ended", False, plate_spec(), "Make a stand.")
    with pytest.raises(ValueError, match="spec"):
        validate_cases([open_with_spec])


def test_validate_cases_rejects_open_ended_as_assertable_family():
    case = Case("x", "dev", 2, "open_ended", True, plate_spec(), "Make a stand.")
    with pytest.raises(ValueError, match="open_ended"):
        validate_cases([case])


def test_validate_cases_rejects_family_that_disagrees_with_spec():
    case = Case("x", "dev", 1, "block", True, plate_spec(), "Make a plate.")
    with pytest.raises(ValueError, match="family"):
        validate_cases([case])


def test_validate_cases_rejects_a_non_spec_object():
    case = Case("x", "dev", 1, "plate", True, "x", "Make a plate.")
    with pytest.raises(ValueError, match="x: spec must be a PartSpec"):
        validate_cases([case])


def test_validate_cases_rejects_empty_prompt():
    case = Case("x", "dev", 1, "plate", True, plate_spec(), "   ")
    with pytest.raises(ValueError, match="prompt"):
        validate_cases([case])


def test_normalize_prompt_is_stable_and_strips_politeness():
    assert normalize_prompt("Please  Create  a PLATE.") == "create a plate."
    assert normalize_prompt("Could you make a plate?") == "make a plate?"
    assert normalize_prompt("Kindly, make a plate.") == "make a plate."
    assert normalize_prompt("Ｍａｋｅ　ａ plate") == "make a plate"


def test_numeric_signature_is_family_and_numbers_only():
    assert numeric_signature("plate", "Please make a 40 mm plate, 25 wide.") == (
        "plate",
        ("40", "25"),
    )
    assert numeric_signature("plate", "make a 40 mm plate, 25 wide.") == numeric_signature(
        "plate", "Please make a 40 mm plate, 25 wide."
    )
    assert numeric_signature("block", "make a 40 mm plate, 25 wide.") != numeric_signature(
        "plate", "make a 40 mm plate, 25 wide."
    )


CASES_DIR = Path(__file__).parent.parent / "data" / "cases"
DEV_PATH = CASES_DIR / "dev.jsonl"
DEV_OPEN_PATH = CASES_DIR / "dev_open_ended.jsonl"
EVAL_PATH = CASES_DIR / "eval.jsonl"
EVAL_OPEN_PATH = CASES_DIR / "eval_open_ended.jsonl"


def dev_cases() -> tuple[Case, ...]:
    return load_cases(DEV_PATH)


def eval_cases() -> tuple[Case, ...]:
    return load_cases(EVAL_PATH)


def all_cases() -> tuple[Case, ...]:
    return (
        dev_cases()
        + load_cases(DEV_OPEN_PATH)
        + eval_cases()
        + load_cases(EVAL_OPEN_PATH)
    )


def expected_prompt_numbers(spec: PartSpec) -> set[float]:
    """User-facing spec numbers; derived values and coordinates are excluded.

    A U-bracket's overall width is ``gap + 2 * thickness`` and is never spoken.
    Hole cardinality is the total count across groups, so a single hole needs no
    numeral; anchor offsets appear as magnitudes because a prompt gives a
    direction ("12 mm right of centre") rather than a signed coordinate.
    """
    numbers = {spec.L, spec.W, spec.T}
    if spec.height is not None:
        numbers.add(spec.height)
    if spec.arms is not None:
        numbers.discard(spec.W)
        numbers.update({spec.arms.height, spec.arms.thickness, spec.arms.gap})
    total_holes = sum(hole.count for hole in spec.holes)
    if total_holes > 1:
        numbers.add(total_holes)
    for hole in spec.holes:
        numbers.add(hole.d)
        if hole.spacing is not None:
            numbers.add(hole.spacing)
        if hole.anchor is not None:
            numbers.update(abs(value) for value in hole.anchor.offset if value)
    return {float(value) for value in numbers}


def prompt_numbers(prompt: str) -> set[float]:
    return {float(token) for token in NUMBER_RE.findall(prompt)}


def hole_centres(spec: PartSpec, hole) -> list[tuple[float, float, float]]:
    """Resolve a hole group to part-frame centres (z is measured from the bottom)."""
    first, second = hole.anchor.offset
    if hole.arrangement == "single":
        deltas = [0.0]
    else:
        deltas = [
            (index - (hole.count - 1) / 2) * hole.spacing for index in range(hole.count)
        ]
    face = hole.anchor.face[0]
    centres = []
    for delta in deltas:
        x = y = z = 0.0
        if face == "Z":
            x, y = first, second
            if hole.direction == "X":
                x += delta
            elif hole.direction == "Y":
                y += delta
        elif face == "X":
            y, z = first, second
            if hole.direction == "Y":
                y += delta
            elif hole.direction == "Z":
                z += delta
        else:
            x, z = first, second
            if hole.direction == "X":
                x += delta
            elif hole.direction == "Z":
                z += delta
        centres.append((x, y, z))
    return centres


def part_half_extents(spec: PartSpec) -> tuple[float, float]:
    if spec.kind == "u_bracket":
        return spec.W / 2, spec.L / 2
    return spec.L / 2, spec.W / 2


def face_z_range(spec: PartSpec, face: str) -> tuple[float, float] | None:
    if face == "Z":
        return None
    if spec.kind == "u_bracket" and face == "X":
        return spec.T, spec.T + spec.arms.height
    if spec.kind == "l_bracket" and face == "X":
        return 0.0, spec.height
    return 0.0, spec.T


def test_case_files_have_the_exact_planned_counts():
    assert len(dev_cases()) == 32
    assert len(load_cases(DEV_OPEN_PATH)) == 8
    assert len(eval_cases()) == 48
    assert len(load_cases(EVAL_OPEN_PATH)) == 12


def test_assertable_family_strata_are_exact():
    dev_counts = Counter(case.family for case in dev_cases())
    eval_counts = Counter(case.family for case in eval_cases())
    assert dev_counts == {"plate": 8, "block": 8, "l_bracket": 8, "u_bracket": 8}
    assert eval_counts == {"plate": 12, "block": 12, "l_bracket": 12, "u_bracket": 12}
    assert all(case.assertable for case in dev_cases() + eval_cases())
    for path in (DEV_OPEN_PATH, EVAL_OPEN_PATH):
        assert all(
            case.family == "open_ended" and not case.assertable and case.spec is None
            for case in load_cases(path)
        )


def test_no_case_spec_asserts_a_cut():
    for case in all_cases():
        if case.spec is not None:
            assert not case.spec.cuts, case.case_id


def test_tier_coverage_has_tier_two_per_family_and_four_tier_three_cases():
    tiers = {case.tier for case in all_cases()}
    assert tiers == {1, 2, 3}
    for family in ("plate", "block", "l_bracket", "u_bracket"):
        assert any(
            case.family == family and case.tier == 2 for case in all_cases()
        ), f"{family} needs a tier-2 case"
    tier_three = [case for case in all_cases() if case.tier == 3 and case.assertable]
    assert len(tier_three) >= 4
    assert len({case.family for case in tier_three}) == 4


def test_all_case_ids_are_unique_and_files_validate():
    validate_cases(all_cases())
    ids = [case.case_id for case in all_cases()]
    assert len(ids) == len(set(ids)) == 100


def test_every_spec_round_trips_through_json():
    for case in all_cases():
        if case.spec is not None:
            assert PartSpec.from_dict(case.spec.to_dict()) == case.spec


def test_every_prompt_states_exactly_its_spec_numbers():
    for case in all_cases():
        if case.spec is None:
            continue
        assert prompt_numbers(case.prompt) == expected_prompt_numbers(
            case.spec
        ), case.case_id


def test_prompts_contain_no_hedge_words():
    hedge_words = ("roughly", "about", "approximately", "around", "rough")
    for case in all_cases():
        lowered = case.prompt.lower()
        for word in hedge_words:
            assert not re.search(rf"\b{word}\b", lowered), (case.case_id, word)


def test_every_anchored_hole_lies_inside_its_part_extent():
    audited = 0
    for case in all_cases():
        if case.spec is None:
            continue
        spec = case.spec
        x_limit, y_limit = part_half_extents(spec)
        for hole in spec.holes:
            if hole.anchor is None:
                continue
            radius = hole.d / 2
            face = hole.anchor.face[0]
            z_range = face_z_range(spec, face)
            for x, y, z in hole_centres(spec, hole):
                if face == "Z":
                    assert abs(x) + radius <= x_limit + 1e-9, case.case_id
                    assert abs(y) + radius <= y_limit + 1e-9, case.case_id
                elif face == "X":
                    assert abs(y) + radius <= y_limit + 1e-9, case.case_id
                    assert z - radius >= z_range[0] - 1e-9, case.case_id
                    assert z + radius <= z_range[1] + 1e-9, case.case_id
                else:
                    assert abs(x) + radius <= x_limit + 1e-9, case.case_id
                    assert z - radius >= z_range[0] - 1e-9, case.case_id
                    assert z + radius <= z_range[1] + 1e-9, case.case_id
                audited += 1
    assert audited >= 50


def test_plate_and_block_cross_bores_leave_two_mm_of_material():
    checked = 0
    for case in all_cases():
        if case.spec is None or case.spec.kind not in ("plate", "block"):
            continue
        spec = case.spec
        for hole in spec.holes:
            if hole.anchor is None or hole.anchor.face[0] not in ("X", "Y"):
                continue
            radius = hole.d / 2
            face = hole.anchor.face[0]
            for x, y, z in hole_centres(spec, hole):
                if face == "X":
                    assert abs(y) + radius <= spec.W / 2 - 2.0 + 1e-9, case.case_id
                else:
                    assert abs(x) + radius <= spec.L / 2 - 2.0 + 1e-9, case.case_id
                assert z - radius >= 2.0 - 1e-9, case.case_id
                assert spec.T - z - radius >= 2.0 - 1e-9, case.case_id
                checked += 1
    assert checked >= 5


def test_u_bracket_prompts_never_state_the_derived_overall_width():
    for case in all_cases():
        if case.spec is None or case.spec.kind != "u_bracket":
            continue
        assert float(case.spec.W) not in prompt_numbers(case.prompt), case.case_id


def test_prompts_carry_no_printer_constraints_or_default_bed_size():
    forbidden_words = ("bed", "nozzle", "printer", "minimum wall", "minimum hole", "0.4 mm")
    for case in all_cases():
        lowered = case.prompt.lower()
        for word in forbidden_words:
            assert word not in lowered, (case.case_id, word)
        assert not prompt_numbers(case.prompt) & {250.0, 210.0}, case.case_id


def test_print_intent_is_at_most_half_the_assertable_cases():
    for cases in (dev_cases(), eval_cases(), all_cases()):
        assertable = [case for case in cases if case.assertable]
        intended = sum(bool(case.spec.print.intent) for case in assertable)
        assert intended <= len(assertable) / 2


def test_no_case_mentions_the_servo_fixture():
    for case in all_cases():
        assert "servo" not in case.family.lower()
        assert "servo" not in case.case_id.lower()
        assert "servo" not in case.prompt.lower()
    for path in (DEV_PATH, DEV_OPEN_PATH, EVAL_PATH, EVAL_OPEN_PATH):
        assert "servo" not in path.read_text().lower()


def test_dev_and_eval_prompts_do_not_leak_by_hash_number_or_wording():
    dev = dev_cases() + load_cases(DEV_OPEN_PATH)
    eval_ = eval_cases() + load_cases(EVAL_OPEN_PATH)

    def prompt_hash(case: Case) -> str:
        return hashlib.sha256(normalize_prompt(case.prompt).encode()).hexdigest()

    assert not {prompt_hash(case) for case in dev} & {prompt_hash(case) for case in eval_}
    assert not {
        numeric_signature(case.family, case.prompt) for case in dev
    } & {numeric_signature(case.family, case.prompt) for case in eval_}
    for dev_case in dev:
        for eval_case in eval_:
            ratio = SequenceMatcher(
                None,
                normalize_prompt(dev_case.prompt),
                normalize_prompt(eval_case.prompt),
            ).ratio()
            assert ratio < 0.92, (dev_case.case_id, eval_case.case_id, ratio)


def test_leakage_guard_catches_a_near_duplicate_with_one_changed_number():
    dev = "Make a 60 mm by 40 mm plate that is 5 mm thick, with no holes."
    held_out = "Make a 60 mm by 41 mm plate that is 5 mm thick, with no holes."
    assert normalize_prompt(dev) != normalize_prompt(held_out)
    assert numeric_signature("plate", dev) != numeric_signature("plate", held_out)
    assert (
        SequenceMatcher(None, normalize_prompt(dev), normalize_prompt(held_out)).ratio()
        >= 0.92
    )


def test_leakage_guard_catches_a_changed_word_with_identical_numbers():
    dev = "Make a 90 mm by 30 mm plate that is 3 mm thick, with no holes."
    held_out = "Make a 90 mm by 30 mm plate that is 3 mm thick, without holes."
    assert normalize_prompt(dev) != normalize_prompt(held_out)
    assert numeric_signature("plate", dev) == numeric_signature("plate", held_out)
    assert (
        SequenceMatcher(None, normalize_prompt(dev), normalize_prompt(held_out)).ratio()
        >= 0.92
    )


def test_validate_cases_rejects_nonassertable_case_with_assertable_family():
    case = Case("x", "dev", 2, "plate", False, None, "Make a plate.")
    with pytest.raises(ValueError, match="open_ended"):
        validate_cases([case])


def test_nested_attempt_execution_yields_first_and_final_spec_pass():
    """The pilot path nests execution per attempt; the rates must survive that shape."""
    execution = attempt(ok=True, measurement=plate_measurement())
    receipt = {
        "execution": execution,
        "print_verdict": None,
        "attempts": [{"execution": execution, "print_verdict": None}],
    }
    record = score_case(assertable_case(), receipt)
    assert record["first_exec"] is True
    assert record["final_exec"] is True
    assert record["first_spec_pass"] is True
    assert record["final_spec_pass"] is True
