"""Reading dimensions out of prose, in millimetres.

The corpus needs one canonical unit because geometry does: a card stores millimetres, and a person
says "three eighths of an inch". Everything that reads a number out of a sentence goes through
here, so the conversion happens once.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

MM_PER_INCH = 25.4
_UNIT_MM = {
    "mm": 1.0,
    "millimetre": 1.0,
    "millimetres": 1.0,
    "millimeter": 1.0,
    "millimeters": 1.0,
    "cm": 10.0,
    "centimetre": 10.0,
    "centimetres": 10.0,
    "centimeter": 10.0,
    "centimeters": 10.0,
    "in": MM_PER_INCH,
    "inch": MM_PER_INCH,
    "inches": MM_PER_INCH,
    '"': MM_PER_INCH,
    "''": MM_PER_INCH,
}

# Spelled-out numbers are only converted when a unit follows, so "one of the holes" stays a
# pronoun and "sixty millimetres" becomes a claim the gate can check. Without this a fabricated
# answer typed in words would sail through.
_NUMBER_WORDS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90,
}
_UNIT_WORDS = (
    "mm|cm|in|inch|inches|millimetres|millimetre|millimeters|millimeter|"
    "centimetres|centimetre|centimeters|centimeter"
)
_WORD_NUMBER = re.compile(
    r"(?P<word>(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)"
    r"(?:[\s-](?:one|two|three|four|five|six|seven|eight|nine))?"
    r"|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen"
    r"|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen)\s+(?P<unit>" + _UNIT_WORDS + r")",
    re.IGNORECASE,
)

# A bare number with no unit is read as millimetres, because that is how a person answers "how
# thick is it" after the interviewer has already said mm.
_NUMBER = re.compile(
    r"(?P<m_thread>M\d+(?:\.\d+)?)"
    r"|(?P<hash>#\d+)"
    r"|(?P<thread>\d+(?:\.\d+)?\s*-\s*\d+(?:\.\d+)?)"
    r"|(?P<fraction>\d+\s*/\s*\d+)\s*(?P<fraction_unit>mm|cm|in|inch|inches|\"|'')?"
    r"|(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>mm|cm|in|inch|inches|millimetres|millimetre|"
    r"millimeters|millimeter|centimetres|centimetre|centimeters|centimeter|\"|'')?",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Measurement:
    """A number the user said, converted to millimetres when a unit was given."""

    text: str
    value_mm: float
    unit: str | None

    def to_dict(self) -> dict:
        return {"text": self.text, "value_mm": self.value_mm, "unit": self.unit}


def _digitise_number_words(text: str) -> str:
    def replace(match: re.Match) -> str:
        parts = re.split(r"[\s-]+", match.group("word").lower())
        if len(parts) == 1:
            value = _NUMBER_WORDS[parts[0]]
        else:
            value = _NUMBER_WORDS[parts[0]] + _NUMBER_WORDS[parts[1]]
        return f"{value} {match.group('unit')}"

    return _WORD_NUMBER.sub(replace, text)


def parse_measurements(text: str) -> tuple[Measurement, ...]:
    """Every dimension a sentence states, ignoring thread callouts such as ``M3`` or ``1/4-20``."""
    text = _digitise_number_words(text)
    found: list[Measurement] = []
    for match in _NUMBER.finditer(text):
        if match.group("m_thread") or match.group("hash") or match.group("thread"):
            continue
        if match.group("fraction"):
            numerator, denominator = match.group("fraction").replace(" ", "").split("/")
            if float(denominator) == 0:
                continue
            value = float(numerator) / float(denominator)
            unit = match.group("fraction_unit")
        else:
            value = float(match.group("value"))
            unit = match.group("unit")
        if unit is None:
            found.append(Measurement(text=match.group(0).strip(), value_mm=value, unit=None))
            continue
        scale = _UNIT_MM.get(unit.lower())
        if scale is None:
            continue
        found.append(
            Measurement(
                text=match.group(0).strip(), value_mm=value * scale, unit=unit.lower()
            )
        )
    return tuple(found)
