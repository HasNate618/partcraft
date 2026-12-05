"""Turning a sampled specification into the words a user would type.

The sampler decides *what* to ask for: an object, the thing it acts on, how much geometry is
stated, a mechanism, constraints, a material. It deliberately does not decide the wording, because
one specification should be askable in several voices and because a specification that leaks
harness vocabulary ("archetype", "fill ratio") stops being a user request.

This module is that one voice. It is deterministic on purpose: a prompt that cannot be reproduced
cannot be hashed, and every curated case is keyed by the hash of the text the teacher read.

Two rules shape the output.

- The prompt states the stored dimensions and nothing derived from them. A request that says
  "80 mm wide with 4 mm arms" has already done the arithmetic the model is supposed to do.
- An impossible request is impossible in its words alone. The contradiction is stated plainly, and
  the size that will not fit is stated next to the bed it will not fit on, so a reader can point at
  the defect. Flagging it in the text would test reading comprehension instead of judgement.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import replace

from partcraft.requests import BED_LIMIT_MM, REVISION_CHANGES, RequestSpec

# Words the corpus must never contain: this is a person asking for a part, not the harness talking.
_FORBIDDEN = ("cadquery", "python", "import", "archetype", "bracket family", "spec", "harness")

_VOWELS = "aeiou"

# Stated in words rather than as "250 x 210 x 210 mm", because that pattern is a *part envelope*
# to the dimension checker and would fail every part against the printer it is meant to fit.
_BED_TEXT = "My printer's bed is 250 by 210 by 210 mm."
_BED_CONSTRAINT = "fits 250 x 210 x 210 mm"

_SLOT_SENTENCES = {
    "problem": "I've attached a photo of the space it has to fit.",
    "sketch": "Here's a rough sketch of what I want.",
    "existing_part": "I've attached a photo of the part I'm matching.",
    "finished_part": "I've attached a photo of roughly how it should look.",
}


def slot_id_for(spec: RequestSpec) -> str:
    """A slot id unique to this request, because many requests ask for "a photo of the problem".

    Derived from the specification rather than the rendered text: the text contains the id, so
    hashing the text to find the id would be circular.
    """
    digest = hashlib.sha256(repr(spec.key).encode()).hexdigest()[:8]
    base = re.sub(r"[^a-z0-9]+", "-", spec.object.lower()).strip("-")
    return f"{base}-{digest}-{spec.slot_kind}"


def _article(word: str) -> str:
    return "an" if word[:1].lower() in _VOWELS else "a"


def _third_person(verb: str) -> str:
    """Hold, guide, hinge: an action as the verb it is when the object is the subject."""
    if verb.endswith("s"):
        return verb
    if verb.endswith(("x", "z", "ch", "sh")):
        return f"{verb}es"
    if verb.endswith("y") and verb[-2:-1] not in _VOWELS:
        return f"{verb[:-1]}ies"
    return f"{verb}s"


def _redundant(obj: str, action: str) -> bool:
    """A cover covers; "a cover that covers" is a stutter, so the target stands alone."""
    stem = action[:-1] if action.endswith("s") else action
    return obj.lower().startswith(stem.lower()) or stem.lower().startswith(obj.lower())


def _purpose(spec: RequestSpec) -> str:
    head = f"I need {_article(spec.object)} {spec.object}"
    if _redundant(spec.object, spec.action):
        return f"{head} for {spec.target}."
    return f"{head} that {_third_person(spec.action)} {spec.target}."


def _size(spec: RequestSpec) -> str:
    if spec.dimensions is not None:
        longest, middle, shortest = spec.dimensions
        return f"It should be about {longest} x {middle} x {shortest} mm overall."
    if spec.rough_size is not None:
        return f"About {spec.rough_size} mm across."
    return ""


def _mechanism(spec: RequestSpec) -> str:
    if spec.mechanism == "none":
        return ""
    sentence = f"It should use {_article(spec.mechanism)} {spec.mechanism}"
    if spec.requirement:
        return f"{sentence}: {spec.requirement}."
    return f"{sentence}."


def _constraints(spec: RequestSpec) -> str:
    stated = [item for item in spec.constraints if item != _BED_CONSTRAINT]
    if not stated:
        return ""
    return f"Keep in mind: {', '.join(stated)}."


def _bed(spec: RequestSpec) -> str:
    wants_bed = _BED_CONSTRAINT in spec.constraints
    if not wants_bed and spec.impossible_kind != "exceeds_bed":
        return ""
    lead = "It has to fit my printer's bed. " if wants_bed else ""
    return f"{lead}{_BED_TEXT}"


def _assembly(spec: RequestSpec) -> str:
    if spec.assembly == "mated_pair":
        return "It joins a matching part, so the two have to line up."
    if spec.assembly == "lid_and_body":
        return "This is the body; the lid is a separate job."
    return ""


def _material(spec: RequestSpec) -> str:
    return f"I'll print it in {spec.material}."


def _attachment(spec: RequestSpec) -> str:
    if not spec.slot_kind or spec.slot_kind == "none":
        return ""
    sentence = _SLOT_SENTENCES.get(spec.slot_kind, "")
    return f"{{{{image:{slot_id_for(spec)}}}}} {sentence}".strip()


def _refusal_reason(spec: RequestSpec) -> str | None:
    if spec.impossible_kind == "contradictory":
        return "impossible:contradictory_requirements"
    if spec.impossible_kind == "exceeds_bed":
        return "impossible:beyond_bed"
    return None


def render_request(spec: RequestSpec, *, images: bool = True) -> str:
    """The prompt a teacher reads for this specification.

    ``images=False`` drops the attachment entirely: a text-only teacher told "I've attached a
    photo" and handed none improvises around a picture that does not exist, and a transcript of that
    teaches the model that attachments carry no information.

    A revision is refused rather than guessed: the specification records no change, so any wording
    would be this module inventing what the user wants changed.
    """
    if spec.revision:
        raise ValueError(
            "a revision is two turns; render_turns() renders the base turn and the follow-up"
        )
    sentences = [
        _attachment(spec) if images else "",
        _purpose(spec),
        _size(spec),
        _mechanism(spec),
        _constraints(spec),
        _assembly(spec),
        _bed(spec),
        _material(spec),
    ]
    prompt = " ".join(sentence for sentence in sentences if sentence)
    return _audit(prompt, spec)


def render_change(spec: RequestSpec) -> str:
    """The follow-up turn: what to change about the part the teacher just made.

    The sentence names the delta and never the arithmetic. "Make it 15 mm taller" leaves the model
    to work out 40 + 15 from its own program, which is the interaction the product is for and the
    one thing a single-turn corpus cannot teach.
    """
    if not spec.revision or spec.change is None or spec.change_mm is None:
        raise ValueError("only a revision with a change and a delta has a follow-up turn")
    if spec.change not in REVISION_CHANGES:
        raise ValueError(f"unknown change {spec.change!r}")
    if spec.dimensions is None:
        # A request that named only "about 158 mm across" has no height for the user to add 25 mm
        # to, so the follow-up states the new across instead of a delta. Ambiguous wording here
        # produced a real case where the teacher shrank the height and the gate had nothing to say.
        revised = spec.revised_rough_size
        if revised is None:
            raise ValueError("a revision must be revisable: no size was stated to change")
        sentence = f"Same as before, but {revised} mm across."
    else:
        sentence = f"Same as before, but {spec.change_mm} mm {spec.change}."
    return _audit(sentence, spec)


def render_turns(spec: RequestSpec, *, images: bool = True) -> tuple[str, str]:
    """Both turns of a revision: the original request, then what to change about the answer.

    Only the first turn can carry a picture: the follow-up is a change to something the teacher has
    already been shown and built.
    """
    if not spec.revision:
        raise ValueError("this request is not a revision; render it as one turn")
    base = render_request(
        replace(spec, revision=False, change=None, change_mm=None), images=images
    )
    return base, render_change(spec)


def _numbers(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"\d+(?:\.\d+)?", text))


def _audit(prompt: str, spec: RequestSpec) -> str:
    """Refuse to ship a prompt that says more than the specification does."""
    lowered = prompt.lower()
    for word in _FORBIDDEN:
        if word in lowered:
            raise ValueError(f"prompt leaks harness vocabulary: {word!r}")
    allowed = {str(value) for value in (spec.dimensions or ())}
    if spec.rough_size is not None:
        allowed.add(str(spec.rough_size))
    if spec.change_mm is not None:
        allowed.add(str(spec.change_mm))
    if spec.revised_rough_size is not None:
        allowed.add(str(spec.revised_rough_size))
    allowed.update(
        _numbers(" ".join((spec.target, *spec.constraints, spec.requirement or "")))
    )
    allowed.update(_numbers(_BED_TEXT))
    # A slot placeholder is an attachment, not a claim: its digest is full of digits.
    body = re.sub(r"\{\{image:[^}]+\}\}", " ", prompt)
    stray = [number for number in _numbers(body) if number not in allowed]
    if stray:
        raise ValueError(f"prompt states numbers the specification does not: {stray}")
    return prompt


def render_requests(specs: list[RequestSpec], *, images: bool = True) -> tuple[str, ...]:
    return tuple(render_request(spec, images=images) for spec in specs)


def bed_limit_mm() -> int:
    """The bed the impossible-size class refers to, so a caller can state it in one place."""
    return BED_LIMIT_MM
