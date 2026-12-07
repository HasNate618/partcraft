"""Tests for the frozen vision judge: a census that states numbers, a rubric that judges form."""

from __future__ import annotations

import json

import pytest

from partcraft.vlm_judge import (
    CENSUS_FIELDS,
    JUDGE_RUBRIC,
    build_judge_messages,
    geometry_census,
    judge_satisfied,
    parse_verdict,
)

# A 1x1 PNG header is enough: build_judge_messages base64-encodes the bytes and never decodes.
ONE_PIXEL_PNG = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)

FORBIDDEN_CONCLUSIONS = (
    "means",
    "so the",
    "should",
    "suggests",
    "indicates",
    "therefore",
    "which is where",
)


def cap_measurement() -> dict:
    """The shape measure_solid returns for a knurled cap with a swept helical thread."""
    return {
        "units": "mm",
        "solid_count": 1,
        "valid": True,
        "watertight": True,
        "bbox_mm": {
            "x": 65.0,
            "y": 65.0,
            "z": 24.0,
            "min": [-32.5, -32.5, 0.0],
            "max": [32.5, 32.5, 24.0],
        },
        "volume_mm3": 18345.2,
        "area_mm2": 9876.5,
        "min_wall_mm": 2.1,
        "face_count": 42,
        "surface_types": {"bspline": 10, "cylinder": 12, "plane": 20},
        "cylinder_count": 3,
        "cylinders": [
            {"radius": 32.5, "depth": 24.0, "concave": False, "full_circle": True},
            {"radius": 29.5, "depth": 18.0, "concave": True, "full_circle": True},
            {"radius": 30.0, "depth": 3.0, "concave": False, "full_circle": True},
        ],
        "hole_count": 1,
        "holes": [{"radius": 29.5, "depth": 18.0, "wall_face_count": 1}],
        "fill_ratio": 0.18,
        "section_axis": "z",
        "has_cavity": True,
        "sections": [
            {"axis": "z", "at_mm": 18.0, "outer_area_mm2": 3318.3, "inner_area_mm2": 2734.0},
            {"axis": "z", "at_mm": 6.0, "outer_area_mm2": 3318.3, "inner_area_mm2": 0.0},
            {"axis": "z", "at_mm": 12.0, "outer_area_mm2": 3318.3, "inner_area_mm2": 2734.0},
        ],
    }


def thread_features() -> dict:
    return {
        "thread": {"present": True, "pitch_mm": 3.0, "ridge_count": 4},
        "knurl": {"present": True, "groove_count": 52},
        "unmeasured": None,
    }


def good_verdict() -> dict:
    return {
        "matches_object_intent": 4,
        "features_complete": 4,
        "proportions_and_dimensions": 4,
        "overall_score": 4,
        "fatal_defects": [],
        "pass": True,
        "brief_critique": "reads as a cap",
    }


def location_of(census: str, field: str) -> int:
    """Index of the first census line carrying this label."""
    for index, line in enumerate(census.splitlines()):
        if line.startswith(f"{field}: "):
            return index
    return -1


def test_the_census_is_byte_identical_for_the_same_measurements():
    measurement = cap_measurement()
    first = geometry_census(measurement, thread_features())
    second = geometry_census(json.loads(json.dumps(measurement)), thread_features())
    assert first == second
    assert geometry_census(measurement, thread_features()) == first


def test_the_census_lines_follow_the_declared_field_order():
    census = geometry_census(cap_measurement(), thread_features())
    seen = [
        line.split(":", 1)[0] for line in census.splitlines() if line.split(":", 1)[0].isalpha()
    ]
    labels = [label for label in seen if label in CENSUS_FIELDS]
    assert labels, census
    order = [CENSUS_FIELDS.index(label) for label in labels]
    assert order == sorted(order), census
    assert set(CENSUS_FIELDS) <= set(labels), census


@pytest.mark.parametrize("word", FORBIDDEN_CONCLUSIONS)
def test_the_census_states_numbers_and_never_a_conclusion(word):
    census = geometry_census(cap_measurement(), thread_features())
    assert word not in census.lower()


def test_the_census_reproduces_the_surface_cylinder_and_bore_numbers():
    census = geometry_census(cap_measurement())
    assert "10 bspline" in census
    assert "12 cylinder" in census
    assert "20 plane" in census
    assert "3 cylindrical faces" in census
    assert "1 concave" in census
    assert "radii 29.50 to 32.50 mm" in census
    assert "1 recognised bore" in census
    assert "diameters 59.00 mm" in census
    assert "42 faces" in census
    assert "18345.2 mm3" in census
    assert "X 65.00 x Y 65.00 x Z 24.00 mm" in census


def test_the_census_reports_cross_section_material_area_in_position_order():
    census = geometry_census(cap_measurement())
    profile = census.splitlines()[-1]
    assert profile.startswith("sections: cross-sections perpendicular to z: ")
    assert profile.index("at z=6.00 mm") < profile.index("at z=12.00 mm")
    # The blind end is solid material and the open end is not: a shape, stated without comment.
    assert "3318.3 mm2 at z=6.00 mm" in profile
    assert "584.3 mm2 at z=12.00 mm" in profile


def test_omitting_features_omits_the_feature_lines():
    census = geometry_census(cap_measurement())
    assert "feature:" not in census
    assert "thread" not in census
    assert "knurl" not in census


def test_a_feature_line_states_presence_and_its_evidence_numbers():
    census = geometry_census(cap_measurement(), thread_features())
    assert "feature: knurl present=True groove_count=52" in census
    assert "feature: thread present=True pitch_mm=3.00 ridge_count=4" in census


def test_a_feature_without_a_measurement_gets_no_line():
    census = geometry_census(cap_measurement(), thread_features())
    assert "unmeasured" not in census


def test_a_measurement_only_census_is_still_readable_alone():
    census = geometry_census({"solid_count": 1, "valid": True, "watertight": False})
    assert census.startswith("This census is the kernel's measurement")
    assert "solid: 1 solid" in census
    assert "watertight: False" in census
    assert "surfaces: none" in census
    assert "bores: 0 recognised bores" in census


def test_a_clean_json_verdict_parses():
    verdict = parse_verdict(
        '{"matches_object_intent": 4, "features_complete": 4, "proportions_and_dimensions": 5, '
        '"overall_score": 4, "fatal_defects": [], "pass": true, "brief_critique": "reads as a cap"}'
    )
    assert verdict["overall_score"] == 4
    assert verdict["pass"] is True
    assert verdict["fatal_defects"] == []
    assert verdict["brief_critique"] == "reads as a cap"


def test_a_fenced_json_verdict_parses():
    text = "```json\n" + json.dumps(good_verdict()) + "\n```"
    assert parse_verdict(text)["overall_score"] == 4


def test_a_verdict_inside_prose_parses():
    text = "Here is my assessment.\n" + json.dumps(good_verdict()) + "\nThat is all."
    assert parse_verdict(text)["brief_critique"] == "reads as a cap"


def test_scores_written_as_strings_are_coerced_to_integers():
    coerced = {**good_verdict(), "overall_score": "4", "matches_object_intent": "5"}
    verdict = parse_verdict(json.dumps(coerced))
    assert verdict["overall_score"] == 4
    assert verdict["matches_object_intent"] == 5
    assert isinstance(verdict["overall_score"], int)


def test_an_out_of_range_score_is_refused():
    with pytest.raises(ValueError, match="overall_score"):
        parse_verdict(json.dumps({**good_verdict(), "overall_score": 7}))


def test_a_missing_key_names_the_key_in_the_error():
    incomplete = good_verdict()
    del incomplete["proportions_and_dimensions"]
    with pytest.raises(ValueError, match="proportions_and_dimensions"):
        parse_verdict(json.dumps(incomplete))


def test_a_reply_without_json_is_refused():
    with pytest.raises(ValueError, match="no JSON object"):
        parse_verdict("the part looks fine to me")


@pytest.mark.parametrize(
    "change",
    [
        {"pass": False},
        {"overall_score": 3},
        {"matches_object_intent": 3},
        {"fatal_defects": ["thread replaced by a plain bore"]},
    ],
)
def test_the_accept_rule_rejects_each_boundary_case(change):
    assert judge_satisfied({**good_verdict(), **change}) is False


def test_a_good_verdict_is_accepted():
    assert judge_satisfied(good_verdict()) is True


def test_judge_messages_carry_the_text_then_a_png_data_url(tmp_path):
    png = tmp_path / "card.png"
    png.write_bytes(ONE_PIXEL_PNG)
    messages = build_judge_messages("a knurled jar cap", png, cap_measurement())

    assert len(messages) == 1
    assert messages[0]["role"] == "user"
    blocks = messages[0]["content"]
    assert len(blocks) == 2
    assert blocks[0]["type"] == "text"
    assert blocks[1]["type"] == "image_url"
    assert blocks[1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_judge_messages_embed_the_census_and_the_prompt_verbatim(tmp_path):
    png = tmp_path / "card.png"
    png.write_bytes(ONE_PIXEL_PNG)
    prompt = "A screw-on jar cap, 65 mm, knurled grip, internal thread."
    messages = build_judge_messages(prompt, png, cap_measurement(), thread_features())
    text = messages[0]["content"][0]["text"]

    assert prompt in text
    assert geometry_census(cap_measurement(), thread_features()) in text
    assert "feature: thread present=True" in text


def test_the_rubric_asks_for_form_and_keeps_the_json_contract():
    assert "matches_object_intent" in JUDGE_RUBRIC
    assert "features_complete" in JUDGE_RUBRIC
    assert "proportions_and_dimensions" in JUDGE_RUBRIC
    assert "overall_score" in JUDGE_RUBRIC
    assert "fatal_defects" in JUDGE_RUBRIC
    assert "brief_critique" in JUDGE_RUBRIC
    assert "knurling or a thread, not a defect" in JUDGE_RUBRIC
    assert "http" not in JUDGE_RUBRIC.lower()
    assert "model" not in JUDGE_RUBRIC.lower()


def report_features() -> dict:
    """`partcraft.features.FeatureReport.to_dict()`, which is what the pipeline actually passes."""
    return {
        "closed_end": "+Z",
        "blind_bore": True,
        "bore_depth_mm": 16.5,
        "thread_like": True,
        "thread_evidence": {
            "interior_area_ratio": 1.1552,
            "bspline_faces": 3,
            "cone_faces": 54,
            "slice_indices": [2, 3, 4],
        },
        "hole_count": 1,
        "hole_diameters_mm": [59.0],
        "surface_census": {"bspline": 3, "cone": 54, "cylinder": 52, "plane": 53},
        "cross_section_mm2": [
            [1.0, 530.9],
            [10.0, 598.3],
            [17.0, 3251.0],
            [19.0, 3320.6],
        ],
        "notes": ["end slice areas 530.9 and 3320.6 mm2 give a ratio of 6.25"],
    }


def test_a_feature_report_becomes_one_line_per_predicate_with_its_evidence():
    """A judge must be able to audit which predicate fired, not just read a bare boolean."""
    census = geometry_census(cap_measurement(), report_features())
    assert "feature: closed_end=+Z" in census
    assert "feature: blind_bore=True bore_depth_mm=16.50" in census
    assert "feature: thread_like=True" in census
    assert "interior_area_ratio=1.16" in census
    assert "feature: holes=1 diameters 59.00 mm" in census
    # The generic mapping's wording must not appear for a report.
    assert "present=" not in census
    # A nested list is not evidence a reader can use on one line.
    assert "slice_indices" not in census


def test_the_report_profile_is_preferred_over_the_middle_slices():
    """measure_solid slices the middle; only the report's profile reaches the closed end."""
    census = geometry_census(cap_measurement(), report_features())
    assert "3320.6 mm2 at z=19.00 mm" in census
    assert "sections: material area perpendicular to z:" in census
    # The middle-only profile from the measurement must not be what a judge reads.
    assert "3318.3 mm2" not in census


def test_the_census_reports_the_kernel_minimum_wall_and_cavity():
    census = geometry_census(cap_measurement())
    assert "walls: minimum wall 2.10 mm" in census
    assert "cavity: has_cavity=" in census
