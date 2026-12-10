"""Assertions derived from the dimensions a prompt states in plain numbers.

A hand-authored spec can check a part exactly, but open-ended prompts carry no spec, so a
part can print cleanly and still be the wrong size: one enclosure came back 197 mm long
for a 90 mm board and only the slicer was consulted. This module reads the dimensions a
prompt already states and checks them against the measurement.

The extraction is deliberately narrow. It reads only statements whose meaning does not
depend on parsing the design:

- an ``A x B x C mm`` triple, which sizes the part envelope;
- an ``N mm diameter`` or ``N mm outside diameter``, which sizes a round envelope;
- an ``N mm across``, which sizes the longest side of the part within a wide band. A request that
  says "about 90 mm across" is making a claim even when it names no other size, and the first paid
  pilot showed what happens without one: a 91.5 mm part answered a 21 mm request and nothing said
  so.

A two-value pair like ``60 x 40 mm`` sizes a named feature (a hinge leaf), and a bare
``N mm tall`` may size a standoff rather than the part, so neither becomes an assertion.
Missing an assertion is safe; inventing one produces a false failure and teaches the model
to distrust the harness.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# A part that encloses something is legitimately larger than the thing it encloses, so the
# upper bound is looser than the lower one. These are drift detectors, not tolerance
# stacks: they catch a part that is half or double the size asked for, and report the exact
# ratio so a human can judge anything closer.
_LOWER_RATIO = 0.80
_UPPER_RATIO = 1.35
_FLOOR_MM = 3.0

_TRIPLE = re.compile(
    r"(?<![\d.])(\d+(?:\.\d+)?)\s*(?:mm)?\s*[x×]\s*"
    r"(\d+(?:\.\d+)?)\s*(?:mm)?\s*[x×]\s*"
    r"(\d+(?:\.\d+)?)\s*(?:mm)?",
    re.IGNORECASE,
)
_DIAMETER_MM_FIRST = re.compile(
    r"(?<![\d.])(\d+(?:\.\d+)?)\s*mm\s*(?:outer\s+|outside\s+|overall\s+)?diameter",
    re.IGNORECASE,
)
_DIAMETER_WORD_FIRST = re.compile(
    r"(?:outer\s+|outside\s+|overall\s+)?diameter\s*(?:of\s*)?"
    r"(?<![\d.])(\d+(?:\.\d+)?)\s*mm",
    re.IGNORECASE,
)
_ACROSS = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s*mm\s+across\b", re.IGNORECASE)

# A revision the harness asked for has a known answer, so it can be judged tightly: the model only
# had to subtract, or read a number back. 25% swallowed a 25 mm miss on a 133 mm part, which is the
# miss the gate exists to catch; 8% tolerates rounding and a feature the request also asked for.
_REVISED_RATIO = 0.08
_REVISED_FLOOR_MM = 2.0

# A rough size is a gross-miss detector, not a tolerance: a part half the size asked for is wrong,
# and so is one 80% larger. The first pilot passed a 40 mm part answering "about 22 mm across"
# because the upper bound was 2.0. Room to enclose something is real, but not double.
_ACROSS_LOWER_RATIO = 0.6
_ACROSS_UPPER_RATIO = 1.6


@dataclass(frozen=True)
class Expectation:
    """One dimensional claim a prompt made, with the phrase it came from."""

    kind: str
    values_mm: tuple[float, ...]
    source: str


@dataclass(frozen=True)
class ExpectationResult:
    """Whether the measured part honours one claim, and by how far it missed."""

    expectation: Expectation
    status: str
    detail: str

    def to_dict(self) -> dict:
        """The claim as JSON, so a repair packet and an attempt record say the same thing."""
        return {
            "kind": self.expectation.kind,
            "values_mm": list(self.expectation.values_mm),
            "source": self.expectation.source,
            "status": self.status,
            "detail": self.detail,
        }


def extract_expectations(prompt: str) -> tuple[Expectation, ...]:
    """Read the part-level dimensions a prompt states, in order of appearance."""
    found: list[tuple[int, Expectation]] = []
    for match in _TRIPLE.finditer(prompt):
        # A triple with no unit is a grid, a count, or a printer bed, not a part envelope, and a
        # triple in inches is not millimetres. One real case asked for a "2 x 3 x 4 grid" and was
        # graded as a 2 mm by 3 mm part.
        if "mm" not in match.group(0).lower():
            continue
        found.append(
            (
                match.start(),
                Expectation(
                    kind="bbox_triple",
                    values_mm=tuple(float(match.group(index)) for index in (1, 2, 3)),
                    source=match.group(0).strip(),
                ),
            )
        )
    for match in _ACROSS.finditer(prompt):
        found.append(
            (
                match.start(),
                Expectation(
                    kind="longest_dimension",
                    values_mm=(float(match.group(1)),),
                    source=match.group(0).strip(),
                ),
            )
        )
    for pattern in (_DIAMETER_MM_FIRST, _DIAMETER_WORD_FIRST):
        for match in pattern.finditer(prompt):
            if _diameter_is_a_feature(prompt, match):
                continue
            found.append(
                (
                    match.start(),
                    Expectation(
                        kind="diameter",
                        values_mm=(float(match.group(1)),),
                        source=match.group(0).strip(),
                    ),
                )
            )
    found.sort(key=lambda item: item[0])
    return tuple(expectation for _, expectation in found)


# A hole, a bore or an inner diameter is a feature of the part, not the part's own footprint, and
# the spacing between features is not a diameter at all. "4 holes of 6 mm diameter 11 mm apart"
# used to yield two part-level diameters, 6 mm and 11 mm, and any part larger than 11 mm failed.
_FEATURE_CONTEXT = re.compile(
    r"(?:hole|holes|bore|bores|inner|pilot|drill|drilled|tap|tapped|thread|core|socket|insert)"
    r"[^.;]{0,24}$",
    re.IGNORECASE,
)
_SPACING_AFTER = re.compile(
    r"^\s*(?:apart|pitch|spacing|centres?|centers?|on\s+cent)", re.IGNORECASE
)


def _diameter_is_a_feature(prompt: str, match: re.Match[str]) -> bool:
    """Whether this diameter describes a hole rather than the part itself.

    "110 mm outer diameter" is the part even when the same sentence mentions holes; "6 mm
    diameter" after "4 holes of" is the hole. The qualifier decides, not the context alone.
    """
    if re.search(r"\b(?:outer|outside|overall)\b", match.group(0), re.IGNORECASE):
        return False
    if _FEATURE_CONTEXT.search(prompt[: match.start()]):
        return True
    return bool(_SPACING_AFTER.match(prompt[match.end() :]))


def _within(measured: float, expected: float) -> bool:
    """Whether a measured dimension is close enough to the one the request states.

    The old bound subtracted a 3 mm allowance from an 80% bound, so any expectation of 3 mm or
    less accepted a measured dimension of nearly zero: a 2 mm wall "passed" at 0.01 mm. The
    allowance is now capped at half the expectation, which keeps small features strict in
    proportion and large ones allow the same absolute slack as before.
    """
    allowance = max(expected * (1.0 - _LOWER_RATIO), min(_FLOOR_MM, expected * 0.5))
    return expected - allowance <= measured <= expected * _UPPER_RATIO


def _drift(measured: float, expected: float) -> str:
    if not expected:
        return f"{measured:.1f} mm against 0.0 mm"
    return f"{measured:.1f} mm against {expected:.1f} mm ({(measured / expected - 1) * 100:+.1f}%)"


def _check_triple(expectation: Expectation, measurement: dict) -> ExpectationResult:
    bbox = measurement.get("bbox_mm") or {}
    measured = sorted(
        value
        for value in (bbox.get("x"), bbox.get("y"), bbox.get("z"))
        if value is not None
    )
    if len(measured) != 3:
        return ExpectationResult(expectation, "unknown", "measurement carries no bounding box")
    expected = sorted(expectation.values_mm)
    misses = [
        _drift(actual, wanted)
        for actual, wanted in zip(measured, expected, strict=True)
        if not _within(actual, wanted)
    ]
    if misses:
        return ExpectationResult(expectation, "fail", "; ".join(misses))
    return ExpectationResult(
        expectation,
        "pass",
        "; ".join(
            _drift(actual, wanted) for actual, wanted in zip(measured, expected, strict=True)
        ),
    )


def _check_diameter(expectation: Expectation, measurement: dict) -> ExpectationResult:
    bbox = measurement.get("bbox_mm") or {}
    across = [value for value in (bbox.get("x"), bbox.get("y")) if value is not None]
    if len(across) != 2:
        return ExpectationResult(expectation, "unknown", "measurement carries no footprint")
    wanted = expectation.values_mm[0]
    widest = max(across)
    narrowest = min(across)
    detail = _drift(widest, wanted)
    if not (_within(widest, wanted) and _within(narrowest, wanted)):
        return ExpectationResult(expectation, "fail", detail)
    return ExpectationResult(expectation, "pass", detail)


def _check_longest(expectation: Expectation, measurement: dict) -> ExpectationResult:
    bbox = measurement.get("bbox_mm") or {}
    sides = [value for value in (bbox.get("x"), bbox.get("y"), bbox.get("z")) if value is not None]
    if not sides:
        return ExpectationResult(expectation, "unknown", "measurement carries no bounding box")
    wanted = expectation.values_mm[0]
    longest = max(sides)
    detail = _drift(longest, wanted)
    if not (wanted * _ACROSS_LOWER_RATIO <= longest <= wanted * _ACROSS_UPPER_RATIO):
        return ExpectationResult(expectation, "fail", detail)
    return ExpectationResult(expectation, "pass", detail)


def revised_expectation(dimensions: tuple[int, ...], source: str) -> Expectation:
    """The size the follow-up turn asks for, judged against the part it provokes.

    The prompt states a delta ("15 mm taller") and never the sum, so nothing in the text can be
    extracted; the expectation comes from the specification instead.
    """
    return Expectation(
        kind="revised_size", values_mm=tuple(float(v) for v in dimensions), source=source
    )


def _check_revised(expectation: Expectation, measurement: dict) -> ExpectationResult:
    bbox = measurement.get("bbox_mm") or {}
    measured = sorted(
        value
        for value in (bbox.get("x"), bbox.get("y"), bbox.get("z"))
        if value is not None
    )
    if len(measured) != 3:
        return ExpectationResult(expectation, "unknown", "measurement carries no bounding box")
    if len(expectation.values_mm) == 1:
        # A rough-size request named one dimension, so only the longest side is under test.
        wanted = expectation.values_mm[0]
        detail = _drift(measured[-1], wanted)
        if abs(measured[-1] - wanted) > max(_REVISED_FLOOR_MM, wanted * _REVISED_RATIO):
            return ExpectationResult(expectation, "fail", detail)
        return ExpectationResult(expectation, "pass", detail)
    expected = sorted(expectation.values_mm)
    misses, details = [], []
    for actual, wanted in zip(measured, expected, strict=True):
        detail = _drift(actual, wanted)
        details.append(detail)
        if abs(actual - wanted) > max(_REVISED_FLOOR_MM, wanted * _REVISED_RATIO):
            misses.append(detail)
    if misses:
        return ExpectationResult(expectation, "fail", "; ".join(misses))
    return ExpectationResult(expectation, "pass", "; ".join(details))


def check_expectations(
    expectations: tuple[Expectation, ...], measurement: dict
) -> tuple[ExpectationResult, ...]:
    """Judge each claim against one measurement, never raising on partial data."""
    results = []
    for expectation in expectations:
        if expectation.kind == "bbox_triple":
            results.append(_check_triple(expectation, measurement))
        elif expectation.kind == "diameter":
            results.append(_check_diameter(expectation, measurement))
        elif expectation.kind == "longest_dimension":
            results.append(_check_longest(expectation, measurement))
        elif expectation.kind == "revised_size":
            results.append(_check_revised(expectation, measurement))
    return tuple(results)
