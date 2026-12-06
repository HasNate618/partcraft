"""Keep a language-model user from inventing a dimension.

The scripted user's whole value is that it cannot state a number it was not given: that is what
made the 1.5x fabrication detectable and removable in the first place. Swap in a language model to
make interviews varied, and that guarantee disappears unless something checks every turn.

So a turn is parsed for measurements, converted to millimetres, and each one must equal a card
value within the rounding tolerance. A turn that speaks a number the user was never given is
rejected outright rather than repaired: the fabrication is evidence the generator cannot be
trusted for this case, and silently rewriting the number would hide it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from partcraft.interview import _VALUE_TOLERANCE_MM, Holder, required_numbers
from partcraft.units import parse_measurements


def card_values(holder: Holder) -> tuple[float, ...]:
    return tuple(number.value for number in required_numbers(holder))


def _label_for_value(holder: Holder, value_mm: float, tolerance_mm: float) -> str | None:
    for number in required_numbers(holder):
        if abs(number.value - value_mm) <= tolerance_mm:
            return number.label
    return None


def check_user_turn(
    text: str,
    holder: Holder,
    *,
    tolerance_mm: float = _VALUE_TOLERANCE_MM,
) -> dict:
    """Whether every number in a user turn is one the user was given.

    A number without a unit has to match in millimetres (within tolerance): it cannot be
    reinterpreted after the fact as inches to make a mismatch disappear.
    """
    values = card_values(holder)
    matched: list[dict] = []
    violations: list[dict] = []
    for measurement in parse_measurements(text):
        close = [
            value for value in values if abs(measurement.value_mm - value) <= tolerance_mm
        ]
        record = measurement.to_dict()
        if close:
            record["matches"] = close[0]
            matched.append(record)
        else:
            violations.append(record)
    return {
        "ok": not violations,
        "matched": matched,
        "violations": violations,
        "card_values_mm": list(values),
        "text": text,
    }


class FabricatedNumber(ValueError):
    """A user turn stated a dimension the user was never given."""

    def __init__(self, verdict: dict) -> None:
        self.verdict = verdict
        stated = ", ".join(item["text"] for item in verdict["violations"]) or "?"
        super().__init__(f"user turn invented a dimension: {stated}")


@dataclass
class GuardedUser:
    """A language-model user whose every turn is checked against the card.

    It satisfies the same ``answer`` and ``last_label`` interface as
    :class:`partcraft.interview.SimulatedUser`, so a transcript can be built from either without the
    interviewer knowing which it is talking to.
    """

    holder: Holder
    complete: Callable[[str], str]
    tolerance_mm: float = _VALUE_TOLERANCE_MM
    last_label: str | None = None
    turns: list[dict] = field(default_factory=list)

    def answer(self, question: str, *, reask: bool = False) -> str:
        reply = self.complete(question)
        verdict = check_user_turn(reply, self.holder, tolerance_mm=self.tolerance_mm)
        self.turns.append({"question": question, "reply": reply, "verdict": verdict})
        if not verdict["ok"]:
            raise FabricatedNumber(verdict)
        self.last_label = None
        for item in verdict["matched"]:
            label = _label_for_value(self.holder, item["value_mm"], self.tolerance_mm)
            if label is not None:
                self.last_label = label
                break
        return reply
