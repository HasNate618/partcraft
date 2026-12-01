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


def required_numbers(spec: PartSpec) -> tuple[RequiredNumber, ...]:
    """Every dimension the user must state, in the order an interview would ask for them.

    Only stored dimensions appear. A U-bracket's overall width is derived from its gap and arm
    thickness, so asking the user for it would invent a fourth number that contradicts the
    three they gave.
    """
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

    spec: PartSpec
    policy: str
    rng: random.Random
    _answered: set[str] = field(default_factory=set)

    def _lookup(self, question: str) -> RequiredNumber | None:
        wanted = _label_for_question(question)
        numbers = required_numbers(self.spec)
        if wanted is not None:
            for number in numbers:
                if number.label == wanted:
                    return number
        for number in numbers:
            if number.label not in self._answered:
                return number
        return None

    def answer(self, question: str, *, reask: bool = False) -> str:
        number = self._lookup(question)
        if number is None:
            return "That's all I know."
        if self.policy == "evasive" and not reask:
            return "Not sure, sorry — you know this stuff better than I do."
        if self.policy == "wrong_dimension" and not reask:
            wrong = number.value * 1.5
            return f"I think it's about {_format(wrong)} mm."
        if self.policy == "vague_units" and not reask:
            return f"About {_format(round(number.value / _MM_PER_INCH, 2))}."
        self._answered.add(number.label)
        return f"It's {_format(number.value)} mm."


def simulate_user(spec: PartSpec, policy: str, rng: random.Random) -> SimulatedUser:
    """Build the spec holder for one interview under one answering policy."""
    if policy not in POLICY_WEIGHTS:
        raise ValueError(f"unknown user policy: {policy!r}")
    return SimulatedUser(spec=spec, policy=policy, rng=rng)


def _mentions_from_answer(answer: str, label: str | None) -> tuple[NumberMention, ...]:
    mentions = []
    for token in answer.replace(",", " ").split():
        try:
            value = float(token)
        except ValueError:
            continue
        unit = "mm" if "mm" in answer.lower() else None
        mentions.append(NumberMention(value=value, unit=unit, origin="user_typed", label=label))
    return tuple(mentions)


def required_field_recall(transcript: Transcript, spec: PartSpec) -> float:
    """Fraction of stored dimensions the user actually typed, with a unit.

    A number the model supplied, or one typed without a unit, does not count: the point of the
    gate is that the user, not the model, decided the geometry.
    """
    required = required_numbers(spec)
    if not required:
        return 1.0
    typed = {
        mention.label
        for mention in transcript.numbers
        if mention.origin == "user_typed" and mention.unit == "mm"
    }
    covered = sum(1 for number in required if number.label in typed)
    return covered / len(required)


def build_transcript(
    spec: PartSpec,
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
    turns: list[Turn] = [Turn("user", spec.use_case, loss=False)]
    numbers: list[NumberMention] = []
    messages: list[dict] = [{"role": "user", "content": spec.use_case}]
    asked: list[str] = []

    for _ in range(max_questions):
        question = ask(messages).strip()
        if not question:
            break
        reask = question in asked
        asked.append(question)
        turns.append(Turn("assistant", question, loss=True))
        messages.append({"role": "assistant", "content": question})
        answer = holder.answer(question, reask=reask)
        turns.append(Turn("user", answer, loss=False))
        messages.append({"role": "user", "content": answer})
        numbers.extend(_mentions_from_answer(answer, _label_for_question(question)))
        if required_field_recall(
            Transcript(turns=tuple(turns), numbers=tuple(numbers), policy=policy), spec
        ) == 1.0:
            break
    return Transcript(turns=tuple(turns), numbers=tuple(numbers), policy=policy)


INTERVIEWER_SYSTEM = """You are interviewing a user so a part can be designed from what they say.

Ask exactly one short question per turn, about one dimension only: length, width, thickness,
height, the gap between arms, the arm thickness, the arm height, or a hole diameter. Never
state a number yourself and never suggest a default. Never ask about a dimension that is
derived from others already given. When every dimension the user has mentioned is accounted
for, reply with the single word DONE and nothing else."""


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
