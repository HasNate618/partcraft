"""Build runnable cases from sampled request specifications.

A specification is a reviewable description of what to ask for; a case is that plus the words and
the bookkeeping the curation loop needs. Keeping the two apart means the sampler can be inspected
and re-weighted without touching a prompt, and a prompt can be re-worded without re-sampling.

The identifiers are content-addressed. A case id derived from the prompt means re-running the
builder on the same specification produces the same id, so a resumed run finds its own checkpoints
instead of paying for the same case twice.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from partcraft.archetypes import classify_object
from partcraft.evaluation import Case
from partcraft.images import ImageSlot
from partcraft.prompting import render_request, render_turns, slot_id_for
from partcraft.requests import RequestSpec

# Tier says how much of the work is geometry rather than bookkeeping. A bracket is a prism with a
# hole; a living hinge is a compliant mechanism whose thickness is the whole design.
_TIER_BY_MECHANISM = 3
_TIER_BY_ARCHETYPE = {"panel": 1, "solid": 1, "vessel_open": 2, "vessel_closed": 2}


def tier_for(spec: RequestSpec) -> int:
    if spec.mechanism != "none":
        return _TIER_BY_MECHANISM
    if spec.assembly != "single":
        return 2
    return _TIER_BY_ARCHETYPE.get(classify_object(spec.object), 2)


def case_id_for(spec: RequestSpec, prompt: str, followup: str | None = None) -> str:
    """Content-addressed so a resumed run lands on the case it already has."""
    body = f"{spec.key}|{prompt}|{followup or ''}"
    digest = hashlib.sha256(body.encode()).hexdigest()[:12]
    return f"req-{digest}"


def wants_print_feedback(spec: RequestSpec) -> bool:
    """Mechanisms are where printing is the hard part, so they get the repair by default.

    A bracket that comes back with a 3 mm wall needs no feedback about walls. A thread, a snap lip
    and a hinge web are the three features the pilot found at 0.04-0.8 mm, and the teacher was never
    told. Asking it to fix them is also how the corpus gets the transcripts that teach a student.
    """
    return spec.mechanism != "none"


def build_case(
    spec: RequestSpec,
    *,
    split: str = "train",
    print_intent: bool = False,
    print_feedback: bool | None = None,
    images: bool = False,
) -> Case:
    """One case: the rendered request, its provenance, and the tier it belongs to.

    Printability is recorded on every attempt either way, so it is a metric here rather than a
    gate: a part that is right and does not print is evidence about the printer, not about the
    model, and failing the case for it would hide the geometry that was correct.
    """
    prompt, followup = _turns(spec, images=images)
    return Case(
        case_id=case_id_for(spec, prompt, followup),
        split=split,
        tier=tier_for(spec),
        family="open_ended",
        assertable=False,
        spec=None,
        prompt=prompt,
        print_intent=print_intent,
        print_feedback=(
            wants_print_feedback(spec) if print_feedback is None else print_feedback
        ),
        request=spec,
        followup=followup,
    )


def _turns(spec: RequestSpec, *, images: bool = False) -> tuple[str, str | None]:
    """The turns the teacher reads: one prompt, or a request and what to change about the answer."""
    if not spec.revision:
        return render_request(spec, images=images), None
    return render_turns(spec, images=images)


def build_cases(
    specs: list[RequestSpec],
    *,
    split: str = "train",
    print_intent: bool = False,
    print_feedback: bool | None = None,
    images: bool = False,
) -> tuple[Case, ...]:
    """Build the cases these specifications describe.

    A revision becomes a two-turn case: the request, then what to change about the answer. It is
    not a prompt of its own, which is why it cannot be rendered as one.
    """
    return tuple(
        build_case(
            spec,
            split=split,
            print_intent=print_intent,
            print_feedback=print_feedback,
            images=images,
        )
        for spec in specs
    )


_SLOT_DESCRIPTIONS = {
    "problem": "the space the part has to fit, photographed where it sits",
    "sketch": "the user's rough drawing of the part they want",
    "existing_part": "the part being matched, photographed on its own",
    "finished_part": "the finished part, rendered from the built model",
}


def slots_for(cases: tuple[Case, ...]) -> tuple[ImageSlot, ...]:
    """Every picture these cases ask for, described well enough to produce later.

    An orphan placeholder is a request for a picture nobody has said how to make, so a case that
    asks for one must arrive with its description attached.
    """
    slots = []
    for case in cases:
        request = case.request
        if request is None or not request.slot_kind or request.slot_kind == "none":
            continue
        # A case built for a text-only teacher carries no placeholder, so it asks for no picture.
        if f"{{{{image:{slot_id_for(request)}}}}}" not in case.prompt:
            continue
        base = _SLOT_DESCRIPTIONS.get(request.slot_kind, request.slot_kind)
        slots.append(
            ImageSlot(
                slot=slot_id_for(request),
                case_id=case.case_id,
                kind=request.slot_kind,
                description=f"{base}: a {request.object} that {request.action} {request.target}",
            )
        )
    return tuple(slots)


def write_slots(path: Path, slots: tuple[ImageSlot, ...]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(asdict(slot), sort_keys=True) + "\n" for slot in slots))


def case_to_dict(case: Case) -> dict:
    data = asdict(case)
    data["spec"] = None if case.spec is None else case.spec.to_dict()
    data["request"] = None if case.request is None else asdict(case.request)
    return data


def write_cases(path: Path, cases: tuple[Case, ...]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(case_to_dict(case), sort_keys=True) + "\n" for case in cases]
    path.write_text("".join(lines))
