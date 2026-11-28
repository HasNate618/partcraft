import random
import re

import pytest

from partcraft.sampler import servo_mount_spec
from partcraft.specs import PartSpec
from partcraft.verbalizer import verbalize


def _spec(kind: str, **changes) -> PartSpec:
    data = servo_mount_spec().to_dict()
    data.update(kind=kind, holes=[], notes="")
    if kind != "u_bracket":
        data["arms"] = None
    data.update(changes)
    return PartSpec.from_dict(data)


def test_servo_verbalizer_speaks_user_dimensions_not_derived_width():
    prompt = verbalize(servo_mount_spec())
    assert "40 mm" in prompt
    assert "50 mm" in prompt
    assert "48 mm" not in prompt


def test_optional_noise_preserves_critical_numbers():
    prompt = verbalize(servo_mount_spec(), noise=True, rng=random.Random(5))
    assert "40" in prompt and "50" in prompt
    assert "arms" in prompt and "holes" in prompt


@pytest.mark.parametrize(
    ("kind", "dimensions"),
    [
        ("plate", ("length", "width", "thickness")),
        ("block", ("length", "width", "thickness")),
        ("l_bracket", ("length", "width", "thickness")),
    ],
)
def test_flat_family_verbalizers_include_all_dimensions(kind, dimensions):
    prompt = verbalize(_spec(kind, L=42, W=27, T=5))
    for label, value in zip(dimensions, (42, 27, 5), strict=True):
        assert f"{label} {value} mm" in prompt


def test_u_bracket_verbalizer_includes_arms_and_base_but_not_width():
    prompt = verbalize(_spec("u_bracket", L=70, W=52, T=6))
    assert "gap 40 mm" in prompt
    assert "thickness 4 mm" in prompt
    assert "height 30 mm" in prompt
    assert "base length 70 mm" in prompt
    assert "base thickness 6 mm" in prompt
    assert "52 mm" not in prompt


def test_verbalizer_describes_empty_single_and_line_holes_with_anchors():
    single = _spec(
        "plate",
        holes=[
            {
                "d": 3.0,
                "count": 1,
                "arrangement": "single",
                "anchor": {"face": "Y+", "offset": [1.5, -2.0]},
                "spacing": None,
            }
        ],
    )
    prompt = verbalize(single)
    assert "1 hole" in prompt
    assert "3 mm diameter" in prompt
    assert "Y+" in prompt
    assert "1.5 mm" in prompt and "-2 mm" in prompt

    line = _spec(
        "block",
        holes=[
            {
                "d": 4.0,
                "count": 3,
                "arrangement": "line",
                "anchor": {"face": "Z-", "offset": [0.0, 2.5]},
                "spacing": 12.0,
            }
        ],
    )
    prompt = verbalize(line)
    assert "3 holes" in prompt
    assert "4 mm diameter" in prompt
    assert "12 mm apart" in prompt
    assert "Z-" in prompt
    assert "0 mm" in prompt and "2.5 mm" in prompt

    assert "no holes" in verbalize(_spec("plate")).lower()


def test_verbalizer_appends_notes_verbatim():
    notes = "Keep the 12.5 mm ledge; finish by hand."
    assert verbalize(_spec("plate", notes=notes)).endswith(notes)


def test_noise_preserves_every_number_unit_and_notes_and_is_deterministic():
    spec = servo_mount_spec()
    clean = verbalize(spec)
    noisy = verbalize(spec, noise=True, rng=random.Random(5))
    assert noisy != clean
    assert re.findall(r"\d+(?:\.\d+)?", noisy) == re.findall(r"\d+(?:\.\d+)?", clean)
    assert re.findall(r"\bmm\b", noisy) == re.findall(r"\bmm\b", clean)
    assert noisy.endswith(spec.notes)
    assert verbalize(spec, noise=True) == verbalize(spec, noise=True)


def test_noise_false_ignores_rng_without_consuming_it():
    rng = random.Random(9)
    state = rng.getstate()
    assert verbalize(servo_mount_spec(), noise=False, rng=rng) == verbalize(servo_mount_spec())
    assert rng.getstate() == state
