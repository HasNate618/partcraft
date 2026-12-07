"""A frozen vision judge: a census that states numbers, and a rubric that judges form.

One correct knurled, threaded 65 mm jar cap drew four verdicts from the same model as only the
accompanying text changed: rejected in prose, 2/5 with a surface census, 3/5 once cross-section
areas were added, and 4/5 -- pass, no defects -- the moment the text said a feature existed in a
band "where a thread ridge would sit". The judge was not comparing numbers; it was reporting back
the conclusion the text had already drawn. So the census here states measurements and stops, and
the rubric asks only about form and intent, never about features the kernel has already measured.

The caller owns the HTTP call. Nothing in this module opens a socket or imports an HTTP client.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Mapping
from pathlib import Path

JUDGE_RUBRIC = """You are judging the form of a 3D-printable CAD part.

The user's request was:

<<PROMPT>>

<<CENSUS>>

The census above is the kernel's measurement of the solid. Do not re-derive what it states, and do
not use the image to decide whether a measurable feature is present.

Judge form and intent only:
- Does this read as the object that was requested?
- Do the proportions suit that object?
- Is a requested part of the form missing, or replaced by a different object?

The render draws silhouettes only: a dense band of parallel lines on a cylindrical surface is
knurling or a thread, not a defect.

Return ONLY this JSON object, with no prose and no code fences:
{"matches_object_intent": 1-5, "features_complete": 1-5, "proportions_and_dimensions": 1-5,
 "overall_score": 1-5, "fatal_defects": ["..."], "pass": true, "brief_critique": "..."}

`features_complete` asks whether every part of the requested form appears in the render, not
whether a measurable feature is present. `pass` is true only when overall_score is at least 4,
matches_object_intent is at least 4, and fatal_defects is empty. Name at most three defects and
keep brief_critique under 80 words.
"""

# The labels the census emits, in the order it emits them. A label that has nothing to report is
# left out rather than printed with a placeholder.
CENSUS_FIELDS: tuple[str, ...] = (
    "solid",
    "valid",
    "watertight",
    "bbox",
    "volume",
    "faces",
    "surfaces",
    "cylinders",
    "walls",
    "cavity",
    "bores",
    "feature",
    "sections",
)

CENSUS_CHARTER = (
    "This census is the kernel's measurement of the solid: feature presence is established here, "
    "not in the image."
)

VERDICT_KEYS: tuple[str, ...] = (
    "matches_object_intent",
    "features_complete",
    "proportions_and_dimensions",
    "overall_score",
    "fatal_defects",
    "pass",
    "brief_critique",
)

_SCORE_KEYS = (
    "matches_object_intent",
    "features_complete",
    "proportions_and_dimensions",
    "overall_score",
)


def _number(value: float, places: int = 2) -> str:
    """Fixed decimals so the same measurement always prints the same characters."""
    return f"{float(value):.{places}f}"


def _plural(count: int, noun: str) -> str:
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


def _evidence(value: object) -> str:
    """One evidence value as text; containers stay complete and sorted, never silently dropped."""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return _number(value)
    if isinstance(value, str):
        return value
    return json.dumps(value, sort_keys=True, default=str)


def _feature_lines(features: Mapping | None) -> list[str]:
    """One line per measured feature, sorted by name.

    Two shapes arrive here. The real one is ``partcraft.features.FeatureReport.to_dict()``, a flat
    record whose keys name a feature and whose values are the boolean plus the numbers behind it;
    it gets one line per feature so a reader can audit the predicate. The other is a plain mapping
    of feature name to a boolean or a record carrying ``present``, which is what a future feature
    measured somewhere else would look like.

    A feature recorded as ``None`` was never measured, and an unmeasured feature is omitted rather
    than reported as absent, because absence in the census would read as absence in the part.
    """
    if features is None:
        return []
    if "thread_like" in features or "closed_end" in features:
        return _report_lines(features)

    lines: list[str] = []
    for name in sorted(features, key=str):
        record = features[name]
        if record is None:
            continue
        if isinstance(record, Mapping):
            present = record.get("present")
            if present is None:
                continue
            evidence = " ".join(
                f"{key}={_evidence(record[key])}" for key in sorted(record) if key != "present"
            )
            line = f"feature: {name} present={_evidence(present)}"
            lines.append(f"{line} {evidence}".rstrip())
            continue
        lines.append(f"feature: {name} present={_evidence(record)}")
    return lines


def _report_lines(report: Mapping) -> list[str]:
    """A ``FeatureReport`` as census lines: the predicate, then the numbers behind it."""
    lines: list[str] = []
    closed_end = report.get("closed_end")
    if closed_end:
        lines.append(f"feature: closed_end={closed_end}")

    blind = report.get("blind_bore")
    if blind is not None:
        depth = report.get("bore_depth_mm")
        suffix = f" bore_depth_mm={_number(depth)}" if depth else ""
        lines.append(f"feature: blind_bore={blind}{suffix}")

    thread = report.get("thread_like")
    if thread is not None:
        evidence = report.get("thread_evidence") or {}
        # Keep the numbers that carry the predicate -- the ratio and the surface counts -- and
        # drop the slice bookkeeping, which the verdict record still holds for an audit.
        scalars = {
            key: value
            for key, value in evidence.items()
            if isinstance(value, bool | int | float | str) and not key.endswith("_slice")
        }
        suffix = " ".join(f"{key}={_evidence(scalars[key])}" for key in sorted(scalars))
        lines.append(f"feature: thread_like={thread}" + (f" {suffix}" if suffix else ""))

    holes = report.get("hole_count")
    if holes is not None:
        diameters = ", ".join(_number(item) for item in report.get("hole_diameters_mm") or [])
        suffix = f" diameters {diameters} mm" if diameters else ""
        lines.append(f"feature: holes={holes}{suffix}")
    return lines


def _section_line(measurement: dict, features: Mapping | None = None) -> str:
    """Material area at each measured height, which is a shape, not a judgement.

    ``measure_solid`` slices the middle of the part; ``FeatureReport`` slices from end to end,
    which is where the closed-end evidence lives. The report's profile is preferred when it is
    there, because a judge reading only middle slices cannot tell a cap from a collar.
    """
    profile = (features or {}).get("cross_section_mm2")
    if profile:
        rendered = "; ".join(
            f"{_number(area, 1)} mm2 at z={_number(z)} mm" for z, area in profile
        )
        return "sections: material area perpendicular to z: " + rendered

    sections = sorted(
        measurement.get("sections") or [], key=lambda section: float(section.get("at_mm", 0))
    )
    if not sections:
        return "sections: none measured"
    axis = measurement.get("section_axis") or sections[0].get("axis") or "?"
    rendered_profile = []
    for section in sections:
        material = float(section.get("outer_area_mm2", 0)) - float(
            section.get("inner_area_mm2", 0)
        )
        position = _number(section.get("at_mm", 0))
        rendered_profile.append(f"{_number(material, 1)} mm2 at {axis}={position} mm")
    return f"sections: cross-sections perpendicular to {axis}: " + "; ".join(rendered_profile)


def geometry_census(measurement: dict, features: Mapping | None = None) -> str:
    """The kernel's measurements as labelled lines, and nothing else.

    Every line states a number the kernel found. No line draws a conclusion, because a conclusion
    in this text is what the judge was found to repeat back as its own verdict.
    """
    lines = [CENSUS_CHARTER]
    bbox = measurement.get("bbox_mm") or {}
    surfaces = measurement.get("surface_types") or {}
    cylinders = measurement.get("cylinders") or []
    holes = measurement.get("holes") or []

    lines.append(f"solid: {_plural(measurement.get('solid_count'), 'solid')}")
    lines.append(f"valid: {measurement.get('valid')}")
    lines.append(f"watertight: {measurement.get('watertight')}")
    lines.append(
        f"bbox: X {_number(bbox.get('x', 0))} x Y {_number(bbox.get('y', 0))} "
        f"x Z {_number(bbox.get('z', 0))} mm"
    )
    lines.append(f"volume: {_number(measurement.get('volume_mm3', 0), 1)} mm3")
    lines.append(f"faces: {measurement.get('face_count', 0)} faces")
    surface_text = ", ".join(
        f"{count} {name}" for name, count in sorted(surfaces.items())
    )
    lines.append(f"surfaces: {surface_text or 'none'}")

    radii = sorted(float(cylinder["radius"]) for cylinder in cylinders)
    concave = sum(1 for cylinder in cylinders if cylinder.get("concave"))
    cylinders_line = f"cylinders: {_plural(len(cylinders), 'cylindrical face')}, {concave} concave"
    if radii:
        cylinders_line += f", radii {_number(radii[0])} to {_number(radii[-1])} mm"
    lines.append(cylinders_line)

    walls = measurement.get("min_wall_mm")
    if walls is not None:
        lines.append(f"walls: minimum wall {_number(walls)} mm")

    cavity = measurement.get("has_cavity")
    if cavity is not None:
        fill = measurement.get("fill_ratio")
        suffix = f" fill_ratio={_number(fill)} of the bounding box" if fill is not None else ""
        lines.append(f"cavity: has_cavity={cavity}{suffix}")

    diameters = sorted(float(hole["radius"]) * 2 for hole in holes)
    bores_line = f"bores: {_plural(len(holes), 'recognised bore')}"
    if diameters:
        bores_line += ", diameters " + ", ".join(f"{_number(item)} mm" for item in diameters)
    lines.append(bores_line)

    lines.extend(_feature_lines(features))
    lines.append(_section_line(measurement, features))
    return "\n".join(lines)


def build_judge_messages(
    prompt: str, png_path: Path, measurement: dict, features: Mapping | None = None
) -> list[dict]:
    """One user turn: the rubric with its census, then the render as a base64 data URL.

    The bytes are encoded, never decoded or inspected, so the caller owns the image and the call.
    """
    image = base64.b64encode(Path(png_path).read_bytes()).decode("ascii")
    text = JUDGE_RUBRIC.replace("<<PROMPT>>", prompt).replace(
        "<<CENSUS>>", geometry_census(measurement, features)
    )
    return [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": text},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image}"}},
            ],
        }
    ]


def _verdict_object(text: str) -> dict:
    """The first JSON object in a reply, whether bare, fenced, or buried in prose."""
    decoder = json.JSONDecoder()
    candidates: list[dict] = []
    try:
        parsed = json.loads(text.strip())
    except json.JSONDecodeError:
        parsed = None
    if isinstance(parsed, dict):
        candidates.append(parsed)
    # Scanning for '{' rather than stripping fences also handles a fence a model mislabelled.
    for index, character in enumerate(text):
        if character != "{":
            continue
        try:
            value, _ = decoder.raw_decode(text, index)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            candidates.append(value)
    for candidate in candidates:
        if "overall_score" in candidate:
            return candidate
    if candidates:
        return candidates[0]
    raise ValueError(f"no JSON object in verdict text: {text[:200]!r}")


def _coerce_score(raw: Mapping, key: str) -> int:
    value = raw[key]
    if isinstance(value, bool):
        raise ValueError(f"verdict key {key!r} must be an integer 1-5, found {value!r}")
    try:
        if isinstance(value, int):
            number = value
        else:
            as_float = float(value)
            if not as_float.is_integer():
                raise ValueError(f"verdict key {key!r} must be an integer 1-5, found {value!r}")
            number = int(as_float)
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"verdict key {key!r} must be an integer 1-5, found {value!r}"
        ) from error
    if not 1 <= number <= 5:
        raise ValueError(f"verdict key {key!r} must be an integer 1-5, found {value!r}")
    return number


def _coerce_defects(value: object) -> list[str]:
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"verdict key 'fatal_defects' must be a list, found {value!r}")
    return [str(item) for item in value]


def _coerce_pass(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().lower() in {"true", "false"}:
        return value.strip().lower() == "true"
    raise ValueError(f"verdict key 'pass' must be true or false, found {value!r}")


def parse_verdict(text: str) -> dict:
    """Accept the documented verdict from a clean, fenced, or chatty reply.

    The three ratings and the overall score are integers 1-5, and a string that spells one is
    accepted. Every other key is required, because a verdict missing a key cannot be compared
    against verdict records already on disk.
    """
    raw = _verdict_object(text)
    for key in VERDICT_KEYS:
        if key not in raw:
            raise ValueError(f"verdict is missing required key {key!r}")
    verdict = {key: _coerce_score(raw, key) for key in _SCORE_KEYS}
    verdict["fatal_defects"] = _coerce_defects(raw["fatal_defects"])
    verdict["pass"] = _coerce_pass(raw["pass"])
    verdict["brief_critique"] = str(raw["brief_critique"])
    return verdict


def _score_or_zero(value: object) -> int:
    try:
        return int(float(value))  # from a verdict record already written to disk
    except (TypeError, ValueError):
        return 0


def judge_satisfied(verdict: Mapping) -> bool:
    """Whether the judge is content, which is advice and not an acceptance decision.

    A pipeline that accepts rows on this returns a claim about a model, not about a part: the
    same correct cap drew 2/5 twice and 4/5 once as only the census wording changed. Rows are
    accepted by the kernel, DfAM and the slicer; this only decides whether another repair
    turn is worth asking for.
    """
    return (
        verdict.get("pass") is True
        and _score_or_zero(verdict.get("overall_score")) >= 4
        and _score_or_zero(verdict.get("matches_object_intent")) >= 4
        and not verdict.get("fatal_defects")
    )
