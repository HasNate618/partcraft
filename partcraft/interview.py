"""Interview transcripts: a simulated user, the interviewer, and the recall gate.

A one-shot prompt hides the thing that actually goes wrong. A user says "a bracket for my
cable", the model invents a width, and nothing in the record shows whether the number came
from the user or from the model. An interview makes that visible: the user holds the spec and
answers only what is asked, one value per answer, in their own words, and every number is
recorded with its origin.

The gate is deliberately harsh. A transcript passes only when every dimension the spec stores
was typed by the user. Confirmation never upgrades an origin, because a model repeating its own
default back to the user is not evidence about the part.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from partcraft.specs import PartSpec
from partcraft.units import parse_measurements

UserPolicy = Literal["cooperative", "evasive", "vague_units", "wrong_dimension"]

# Weights chosen so the corpus is mostly easy and still contains every failure the interview
# exists to survive: a user who withholds, one who gives the wrong unit, one who is wrong.
POLICY_WEIGHTS: dict[str, float] = {
    "cooperative": 0.55,
    "evasive": 0.20,
    "vague_units": 0.15,
    "wrong_dimension": 0.10,
}

_MM_PER_INCH = 25.4

_ORDINALS = {
    "first": 1,
    "second": 2,
    "third": 3,
    "fourth": 4,
    "fifth": 5,
    "sixth": 6,
    "seventh": 7,
    "eighth": 8,
}

CLARIFICATION_PREFIX = "Sorry, which dimension"

# A user-typed value only counts as stating the dimension if it agrees with the stored one. The
# tolerance absorbs the rounding a user does when converting units, and nothing else: 105 mm is
# not a rounded 70 mm.
_VALUE_TOLERANCE_MM = 0.6

# Feature nouns a question can name. The user holds dimensions for the part as a whole, so a
# question about "the diameter of the gasket groove" is one they cannot answer — answering it with
# the envelope diameter would invent a feature dimension and record it as user-supplied truth.
# Only sub-features whose dimension is genuinely a different number from the one the user holds.
# "wall" and "base" are deliberately absent: "what is the wall thickness" is the thickness.
_FEATURE_NOUNS = (
    "groove",
    "lip",
    "rim",
    "bore",
    "boss",
    "rib",
    "flange",
    "gasket",
    "thread",
    "fillet",
    "chamfer",
    "countersink",
    "slot",
    "notch",
    "prong",
    "divider",
    "pocket",
)

# Question wording a user can answer. Order matters: the first keyword found in the question
# decides which stored dimension the user speaks about.
_LABEL_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("arm height", ("arm", "tall")),
    ("gap", ("gap", "clear", "inside", "opening", "inner")),
    ("thickness", ("thick",)),
    ("width", ("wide", "width")),
    ("length", ("long", "length", "deep", "depth")),
    ("hole diameter", ("hole", "diameter", "drill", "bore")),
    ("height", ("height", "tall")),
)


@dataclass(frozen=True)
class RequiredNumber:
    """One dimension the spec stores and the user therefore has to say out loud."""

    label: str
    value: float
    unit: str = "mm"


@dataclass(frozen=True)
class HiddenDimension:
    """One number the user is holding in their head, not a field on a part spec."""

    label: str
    value: float
    unit: str = "mm"


@dataclass(frozen=True)
class Brief:
    """A request plus the dimensions its author has in mind.

    A real user arrives with a handful of numbers and a vague intent, which is not a
    ``PartSpec``: the spec knows the whole part, the user knows what they measured. Complex
    requests have no spec at all, so this is the only ground truth an interview can be held
    against.
    """

    case_id: str
    prompt: str
    hidden: tuple[HiddenDimension, ...]


Holder = PartSpec | Brief


@dataclass(frozen=True)
class NumberMention:
    """A number as it appeared in the conversation, with where it came from."""

    value: float
    unit: str | None
    origin: str
    label: str | None = None


@dataclass(frozen=True)
class Turn:
    role: str
    content: str
    loss: bool = False


@dataclass(frozen=True)
class Transcript:
    turns: tuple[Turn, ...]
    numbers: tuple[NumberMention, ...]
    policy: str


def required_numbers(holder: Holder) -> tuple[RequiredNumber, ...]:
    """Every dimension the user must state, in the order an interview would ask for them.

    Only stored dimensions appear. A U-bracket's overall width is derived from its gap and arm
    thickness, so asking the user for it would invent a fourth number that contradicts the
    three they gave.
    """
    if isinstance(holder, Brief):
        return tuple(
            RequiredNumber(label=item.label, value=item.value, unit=item.unit)
            for item in holder.hidden
        )
    spec = holder
    missing = {field.lower() for field in spec.missing}
    numbers: list[RequiredNumber] = []

    def add(label: str, value: float | None) -> None:
        if value is None or label.lower() in missing:
            return
        numbers.append(RequiredNumber(label=label, value=float(value)))

    add("length", spec.L)
    # A U-bracket's overall width is its gap plus two arm thicknesses, so asking the user for
    # it would invite a fourth number that contradicts the three they already gave.
    if spec.kind != "u_bracket":
        add("width", spec.W)
    add("thickness", spec.T)
    if spec.arms is not None:
        add("gap", spec.arms.gap)
        add("arm thickness", spec.arms.thickness)
        add("arm height", spec.arms.height)
    else:
        add("height", spec.height)
    for index, hole in enumerate(spec.holes, start=1):
        label = "hole diameter" if len(spec.holes) == 1 else f"hole {index} diameter"
        add(label, hole.d)
    return tuple(numbers)


def _label_for_question(question: str) -> str | None:
    lower = question.lower()
    for label, keywords in _LABEL_KEYWORDS:
        if any(keyword in lower for keyword in keywords):
            return label
    return None


def _format(value: float) -> str:
    return f"{value:g}"


@dataclass
class SimulatedUser:
    """The spec holder. Answers only what is asked, one value per answer, in their own words."""

    spec: Holder
    policy: str
    rng: random.Random
    _answered: set[str] = field(default_factory=set)
    _pending: str | None = None
    last_label: str | None = None

    def _lookup(self, question: str) -> RequiredNumber | None:
        """Return the dimension the question asked about, or nothing.

        Never fall back to "the next unasked dimension": that lets an uninformative question look
        like a successful one, and the label recorded would be attributed to whatever happened to
        be outstanding rather than to what the user was asked.
        """
        numbers = required_numbers(self.spec)
        # A label the user is actually holding wins over the keyword table, so "diameter" on a
        # brief and "arm thickness" on a spec both resolve. Longest first, because "arm
        # thickness" contains "thickness".
        lower = question.lower()
        named = [noun for noun in _FEATURE_NOUNS if noun in lower]
        for number in sorted(numbers, key=lambda item: -len(item.label)):
            if number.label.lower() in lower:
                if any(noun not in number.label.lower() for noun in named):
                    # The question names a feature this user was not given a dimension for.
                    return None
                return number
        wanted = _label_for_question(question)
        if wanted is None:
            return None
        if wanted == "hole diameter":
            numbered = self._numbered_hole(question, numbers)
            if numbered is not None:
                return numbered
        for number in numbers:
            if number.label == wanted:
                return number
        return None

    def _numbered_hole(
        self, question: str, numbers: tuple[RequiredNumber, ...]
    ) -> RequiredNumber | None:
        """Resolve "hole 1", "the first hole" or "hole two" to that hole's stored diameter."""
        words = {label.label for label in numbers}
        for word, index in _ORDINALS.items():
            if word in question.lower():
                candidate = f"hole {index} diameter"
                if candidate in words:
                    return next(item for item in numbers if item.label == candidate)
        for token in question.replace(",", " ").split():
            digits = "".join(character for character in token if character.isdigit())
            if digits:
                candidate = f"hole {int(digits)} diameter"
                if candidate in words:
                    return next(item for item in numbers if item.label == candidate)
        return None

    def answer(self, question: str, *, reask: bool = False) -> str:
        number = self._lookup(question)
        if number is None:
            pending = self._pending_number()
            if pending is not None and "unit" in question.lower():
                self._answered.add(pending.label)
                self._pending = None
                return f"Millimetres — {_format(pending.value)} mm."
            labels = ", ".join(sorted({item.label for item in required_numbers(self.spec)}))
            return f"{CLARIFICATION_PREFIX} do you mean? I can tell you the {labels}."
        self.last_label = number.label
        if self.policy == "evasive" and not reask:
            self._pending = number.label
            return "Not sure, sorry — you know this stuff better than I do."
        if self.policy == "wrong_dimension" and not reask:
            self._pending = number.label
            return f"I think it's about {_format(number.value * 1.5)} mm."
        if self.policy == "vague_units" and not reask:
            self._pending = number.label
            return f"About {_format(round(number.value / _MM_PER_INCH, 2))}."
        self._answered.add(number.label)
        self._pending = None
        return f"It's {_format(number.value)} mm."

    def _pending_number(self) -> RequiredNumber | None:
        """The dimension the user last gestured at without answering, if any."""
        if self._pending is None:
            return None
        for number in required_numbers(self.spec):
            if number.label == self._pending:
                return number
        return None


def simulate_user(spec: Holder, policy: str, rng: random.Random) -> SimulatedUser:
    """Build the spec holder for one interview under one answering policy."""
    if policy not in POLICY_WEIGHTS:
        raise ValueError(f"unknown user policy: {policy!r}")
    return SimulatedUser(spec=spec, policy=policy, rng=rng)


def _mentions_from_answer(answer: str, label: str | None) -> tuple[NumberMention, ...]:
    """Record what the user said in canonical millimetres.

    An inch answer is converted rather than dropped, because "3/8 inch" and 9.525 mm are the same
    claim and the corpus needs one number. A number with no unit at all stays unitless: it cannot
    be counted as a stated dimension, since nobody knows which unit it was.
    """
    if answer.startswith(CLARIFICATION_PREFIX):
        return ()
    return tuple(
        NumberMention(
            value=round(measurement.value_mm, 4),
            unit="mm" if measurement.unit is not None else None,
            origin="user_typed",
            label=label,
        )
        for measurement in parse_measurements(answer)
    )


def _typed_values(transcript: Transcript) -> dict[str, float]:
    """The last value the user typed for each label, in millimetres."""
    values: dict[str, float] = {}
    for mention in transcript.numbers:
        if mention.origin == "user_typed" and mention.unit == "mm":
            values[mention.label] = mention.value
    return values


def values_agree(stated: float, stored: float) -> bool:
    """Whether a stated number is the stored one, allowing only for rounding."""
    return abs(stated - stored) <= _VALUE_TOLERANCE_MM


def required_field_recall(transcript: Transcript, spec: Holder) -> float:
    """Fraction of stored dimensions the user actually typed, correctly, with a unit.

    A number the model supplied, or one typed without a unit, does not count: the point of the
    gate is that the user, not the model, decided the geometry. A number that is the wrong value
    does not count either, or a user who misremembers the part passes the gate by stating a
    contradiction — which is the one thing this corpus exists to catch.
    """
    required = required_numbers(spec)
    if not required:
        return 1.0
    values = _typed_values(transcript)
    covered = sum(
        1
        for number in required
        if number.label in values and values_agree(values[number.label], number.value)
    )
    return covered / len(required)


def _unknown_labels(holder: Holder, numbers: list[NumberMention]) -> list[str]:
    """The dimensions the user has not yet stated with a unit, or stated wrongly."""
    stated = {mention.label: mention.value for mention in numbers if mention.unit == "mm"}
    return [
        number.label
        for number in required_numbers(holder)
        if number.label not in stated
        or not values_agree(stated[number.label], number.value)
    ]


def build_transcript(
    spec: Holder,
    policy: str,
    *,
    ask: Callable[[list[dict]], str],
    user: SimulatedUser | None = None,
    rng: random.Random | None = None,
    max_questions: int = 12,
) -> Transcript:
    """Run the interviewer against the simulated user until the questions run out.

    ``ask`` receives the conversation so far and returns the interviewer's next question, so the
    real teacher client and a scripted stub are interchangeable. The user is asked each dimension
    once, then re-asked once, which is exactly what the withholding policies need.
    """
    holder = user if user is not None else simulate_user(spec, policy, rng or random.Random(0))
    opening = spec.prompt if isinstance(spec, Brief) else spec.use_case
    turns: list[Turn] = [Turn("user", opening, loss=False)]
    numbers: list[NumberMention] = []
    messages: list[dict] = [{"role": "user", "content": opening}]
    asked_dimensions: set[str] = set()

    stalls = 0
    covered = 0

    done_refusals = 0

    for _ in range(max_questions):
        question = ask(messages).strip()
        if not question:
            break
        if question.upper().startswith("DONE"):
            recall = required_field_recall(
                Transcript(turns=tuple(turns), numbers=tuple(numbers), policy=policy), spec
            )
            if recall == 1.0 or done_refusals >= 2:
                break
            done_refusals += 1
            unknown = _unknown_labels(spec, numbers)
            messages.append(
                {
                    "role": "system",
                    "content": (
                        "You said DONE, but the user has not told you: "
                        + ", ".join(unknown)
                        + ". Ask about one of them, naming the dimension."
                    ),
                }
            )
            continue
        # Asking about a dimension again is what the withholding policies react to, so the
        # second question about "length" counts even when the interviewer rephrases it.
        wanted = _label_for_question(question)
        reask = wanted is not None and wanted in asked_dimensions
        if wanted is not None:
            asked_dimensions.add(wanted)
        turns.append(Turn("assistant", question, loss=True))
        messages.append({"role": "assistant", "content": question})
        answer = holder.answer(question, reask=reask)
        turns.append(Turn("user", answer, loss=False))
        messages.append({"role": "user", "content": answer})
        resolved = holder.last_label or wanted
        for mention in _mentions_from_answer(answer, resolved):
            if mention.label is None:
                numbers.append(mention)
                continue
            # The last thing the user said about a dimension is what they believe it is. Keeping
            # the first mention made a contradiction permanent and discarded the correction.
            for position, seen in enumerate(numbers):
                if seen.label == mention.label:
                    numbers[position] = mention
                    break
            else:
                numbers.append(mention)
        recall = required_field_recall(
            Transcript(turns=tuple(turns), numbers=tuple(numbers), policy=policy), spec
        )
        if recall == 1.0:
            break
        if len({mention.label for mention in numbers if mention.unit == "mm"}) > covered:
            covered = len({mention.label for mention in numbers if mention.unit == "mm"})
            stalls = 0
            continue
        stalls += 1
        if stalls >= 2:
            unknown = _unknown_labels(spec, numbers)
            messages.append(
                {
                    "role": "system",
                    "content": (
                        "Not yet confirmed: "
                        + ", ".join(unknown)
                        + ". Ask about one of them, naming the dimension, and confirm the "
                        "value the user gives."
                    ),
                }
            )
            stalls = 0
    return Transcript(turns=tuple(turns), numbers=tuple(numbers), policy=policy)


INTERVIEWER_SYSTEM = """You are interviewing a user so a part can be designed from what they say.

Rules, in order of importance:
1. Each question names exactly one dimension, using that word: length, width, thickness, height,
   the gap between the arms, the arm thickness, the arm height, or a hole diameter.
2. Never write "size", "big", "dimensions", "measurements" or "scale". They name nothing, and a
   user cannot answer them.
3. Never state a number, never suggest a default, never answer your own question.
4. Do not ask about a dimension that follows from others already given.
5. If the user answers without a unit, ask once which unit they mean.
6. When the conversation already contains every dimension you need, reply with the single word
   DONE and nothing else."""


def teacher_interviewer(complete: Callable[[str], str]) -> Callable[[list[dict]], str]:
    """Adapt a text-completion callable into the interviewer ``ask`` interface.

    ``complete`` is anything that takes a prompt and returns the model's reply, which keeps the
    transcript builder free of transport detail and lets a test pass a fixed list of questions.
    """
    import json as _json

    def ask(messages: list[dict]) -> str:
        conversation = _json.dumps(messages, indent=2)
        prompt = f"{INTERVIEWER_SYSTEM}\n\nConversation so far:\n{conversation}\n\nNext question:"
        return complete(prompt).strip()

    return ask


def choose_policy(rng: random.Random) -> str:
    """Draw a user policy from the corpus weights, deterministically for a given seed."""
    roll = rng.random()
    cumulative = 0.0
    for policy, weight in POLICY_WEIGHTS.items():
        cumulative += weight
        if roll < cumulative:
            return policy
    return "cooperative"
