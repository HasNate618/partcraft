"""Sample open-ended requests from the axes in docs/request-taxonomy.md.

The sampler produces the *specification* of a request — what to build, what it must fit, how
much geometry is stated — and leaves the wording to the teacher. Sampling rather than asking for
"varied prompts" is what makes coverage countable: object x action x interface x mechanism is a
table, and a hole in it is a corpus gap rather than an accident of the teacher's mood.

The axes are not independent. Drawing them independently produced "a hook that joins a 27 inch
monitor", so each object declares the actions it can perform, each action declares the kinds of
target it acts on, and each mechanism declares the objects it belongs to. Coherence is a
constraint on the sample, not a check applied afterwards.
"""

from __future__ import annotations

import random
from collections.abc import Iterable
from dataclasses import dataclass, field

# Objects and the actions they can plausibly perform.
OBJECT_ACTIONS: dict[str, tuple[str, ...]] = {
    "bracket": ("holds", "joins", "locates"),
    "clamp": ("clamps", "holds", "retains"),
    "tray": ("holds", "divides"),
    "rack": ("holds", "divides"),
    "stand": ("holds", "locates"),
    "cradle": ("holds", "retains"),
    "sleeve": ("locates", "guides", "aligns"),
    "adaptor": ("joins", "aligns"),
    "cap": ("covers", "seals"),
    "cover": ("covers",),
    "knob": ("locates", "retains"),
    "dial": ("locates", "retains"),
    "hook": ("holds",),
    "clip": ("retains", "holds", "clamps"),
    "divider": ("divides", "spaces"),
    "spacer": ("spaces", "aligns"),
    "guide": ("guides", "aligns"),
    "chute": ("guides",),
    "hinge": ("hinges",),
    "latch": ("latches", "retains"),
    "spool": ("holds", "retains"),
    "spindle": ("locates", "holds"),
    "jig": ("locates", "aligns"),
    "housing": ("covers", "holds"),
}

ACTIONS = tuple(sorted({action for actions in OBJECT_ACTIONS.values() for action in actions}))

# Targets, grouped by the way an action relates to them. A target in `held` is something you
# grip or carry; `opening` is something you cover or latch; `container` is something you divide.
TARGETS: dict[str, tuple[str, ...]] = {
    "held": (
        "a 30 mm copper pipe",
        "a 25 mm square rail",
        "a 12 mm cable",
        "a 32 mm handlebar",
        "a 20 mm light bar",
        "a 55 mm bottle",
        "a 22 mm glass vial",
        "a 240 mm spanner",
        "a 100 x 70 mm phone",
        "a 10 mm tablet",
        "a 3 mm pin",
        "an M5 bolt",
    ),
    "moving": (
        "a 12 mm cable",
        "a 1.75 mm filament strand",
        "a 3 mm wire",
    ),
    "opening": (
        "a 70 mm jar",
        "a 110 mm pot",
        "a drawer front 400 mm wide",
        "an 8 mm vent slot",
        "a 25 mm tube end",
        "a light switch plate",
    ),
    "container": (
        "a 300 mm drawer",
        "a 90 x 60 mm board",
        "a 180 mm toolbox",
        "a 210 mm shelf",
        "a 120 mm parts bin",
    ),
    "shaft": (
        "a 6 mm shaft",
        "a 1/4 inch shaft",
        "a 5 mm potentiometer shaft",
        "a 10 mm axle",
        "a 3 mm rod",
    ),
    "lid": (
        "a 120 mm hinged lid",
        "a 200 mm cabinet door",
        "a 110 mm pot lid",
        "a 180 mm toolbox lid",
        "a 90 x 60 mm enclosure lid",
    ),
    "mating": (
        "an M4 screw",
        "an M5 bolt",
        "a 15 mm aluminium extrusion",
        "a 25 mm square rail",
        "a 45 mm fence gap",
        "a 90 x 60 mm board",
    ),
}

# Some objects are narrower than their action: a hinge hinges a lid, not a parts bin.
OBJECT_TARGET_GROUPS: dict[str, tuple[str, ...]] = {
    "hinge": ("lid",),
    "latch": ("lid", "opening"),
    "cap": ("opening",),
    "cover": ("opening", "container"),
    "knob": ("shaft",),
    "dial": ("shaft",),
    "spool": ("shaft", "held"),
    "spindle": ("shaft",),
    "rack": ("container", "held"),
    "divider": ("container",),
    "spacer": ("container", "mating"),
}

# Which target groups each action can act on.
ACTION_TARGET_GROUPS: dict[str, tuple[str, ...]] = {
    "holds": ("held", "container"),
    "clamps": ("held", "mating"),
    "locates": ("held", "mating", "shaft"),
    "guides": ("moving", "held"),
    "joins": ("mating",),
    "covers": ("opening",),
    "seals": ("opening",),
    "spaces": ("container", "opening"),
    "divides": ("container",),
    "hinges": ("opening", "container"),
    "latches": ("opening",),
    "retains": ("held", "moving", "shaft"),
    "aligns": ("held", "mating", "moving"),
}

# Mechanisms belong to particular objects. A living hinge on a bracket is not a real request.
MECHANISM_OBJECTS: dict[str, tuple[str, ...]] = {
    "snap fit": ("clip", "cover", "cap", "latch", "housing", "adaptor"),
    "press fit": ("sleeve", "spindle", "knob", "adaptor", "cap"),
    "sliding rail": ("bracket", "clip", "guide", "cradle", "latch"),
    "living hinge": ("cover", "latch", "housing", "tray"),
    "pin hinge": ("hinge", "latch", "bracket", "housing"),
    "captive pin": ("hinge", "latch"),
    "screw thread": ("cap", "knob", "housing", "adaptor", "spindle"),
    "compliant clip": ("clip", "latch", "hook", "cradle"),
    "ratchet": ("knob", "dial", "latch", "spindle"),
}

CONSTRAINTS = (
    "one part only",
    "prints in place",
    "no supports",
    "fits 250 x 210 x 210 mm",
    "3 mm minimum wall",
    "strength in one axis",
    "must survive repeated use",
    "countersunk screws",
    "nut traps",
    "zip-tied on",
    "adhesive mounted",
    "0.3 mm sliding clearance",
    "0.4 mm snap clearance",
    "must come apart again",
    "must hold 5 kg",
    "outdoors, UV exposure",
    "regularly wet",
    "food contact",
    "high vibration",
)

# Clearances and fastenings that contradict a mechanism. A screw-threaded cap does not have a
# snap clearance, and a press fit does not slide.
MECHANISM_EXCLUDED_CONSTRAINTS: dict[str, tuple[str, ...]] = {
    "screw thread": ("0.4 mm snap clearance", "0.3 mm sliding clearance", "press fit"),
    "press fit": ("0.4 mm snap clearance", "0.3 mm sliding clearance"),
    "living hinge": ("countersunk screws", "nut traps"),
    "snap fit": ("0.3 mm sliding clearance",),
    "captive pin": ("adhesive mounted",),
    "ratchet": ("adhesive mounted",),
}

SPECIFICITY = ("full", "partial", "bare")
SPECIFICITY_WEIGHTS = {"full": 0.40, "partial": 0.40, "bare": 0.20}

# Over-represented against real requests (~10%) because mechanisms are the class the model
# cannot currently build: hinge and chain-link prompts are the ones that burn the whole budget.
MECHANISM_SHARE = 0.35

FLAVOUR_SHARE = 0.25

SLOT_KIND_WEIGHTS = {
    "none": 0.62,
    "problem": 0.12,
    "existing_part": 0.14,
    "sketch": 0.12,
}


@dataclass(frozen=True)
class RequestSpec:
    """One sampled request, before any words are put on it."""

    object: str
    action: str
    target: str
    specificity: str
    mechanism: str
    constraints: tuple[str, ...]
    flavour: bool
    slot_kind: str | None = field(default="none")

    @property
    def key(self) -> tuple[str, str, str, str]:
        """Identity for de-duplication: two requests that differ only in wording are one cell."""
        return (self.object, self.action, self.target, self.mechanism)


def _weighted_choice(rng: random.Random, options: dict[str, float]) -> str:
    roll = rng.random()
    cumulative = 0.0
    for name, weight in options.items():
        cumulative += weight
        if roll < cumulative:
            return name
    return next(iter(options))


def targets_for(action: str, obj: str | None = None) -> tuple[str, ...]:
    """Every target this action — and this object, when given — can act on."""
    groups = ACTION_TARGET_GROUPS[action]
    if obj is not None and obj in OBJECT_TARGET_GROUPS:
        narrowed = tuple(group for group in groups if group in OBJECT_TARGET_GROUPS[obj])
        if narrowed:
            groups = narrowed
        else:
            groups = OBJECT_TARGET_GROUPS[obj]
    phrases: list[str] = []
    for group in groups:
        phrases.extend(TARGETS[group])
    return tuple(dict.fromkeys(phrases))


def _sample_one(rng: random.Random, *, mechanism: str | None) -> RequestSpec:
    if mechanism is None:
        chosen_object = rng.choice(tuple(OBJECT_ACTIONS))
    else:
        chosen_object = rng.choice(MECHANISM_OBJECTS[mechanism])
    action = rng.choice(OBJECT_ACTIONS[chosen_object])
    target = rng.choice(targets_for(action, chosen_object))

    specificity = _weighted_choice(rng, SPECIFICITY_WEIGHTS)
    slot_kind = _weighted_choice(rng, SLOT_KIND_WEIGHTS)
    # A bare or partial request still carries one hard requirement, so there is always something
    # for the harness to be right or wrong about.
    banned = MECHANISM_EXCLUDED_CONSTRAINTS.get(mechanism or "", ())
    allowed = tuple(item for item in CONSTRAINTS if item not in banned)
    constraint_count = 2 if specificity == "full" else 1
    constraints = tuple(dict.fromkeys(rng.choice(allowed) for _ in range(constraint_count)))
    return RequestSpec(
        object=chosen_object,
        action=action,
        target=target,
        specificity=specificity,
        mechanism=mechanism or "none",
        constraints=constraints,
        flavour=rng.random() < FLAVOUR_SHARE,
        slot_kind=None if slot_kind == "none" else slot_kind,
    )


def sample_requests(count: int, seed: int) -> tuple[RequestSpec, ...]:
    """Return ``count`` distinct request specifications, deterministic for a seed."""
    if count < 1:
        raise ValueError("count must be at least 1")
    rng = random.Random(seed)
    mechanisms: list[str] = sorted(MECHANISM_OBJECTS)
    mechanism_slots = round(count * MECHANISM_SHARE)
    result: list[RequestSpec] = []
    seen: set[tuple[str, str, str, str]] = set()
    attempts = 0
    while len(result) < count and attempts < count * 500:
        attempts += 1
        if len(result) < mechanism_slots:
            spec = _sample_one(rng, mechanism=mechanisms[len(result) % len(mechanisms)])
        else:
            spec = _sample_one(rng, mechanism=None)
        if spec.key in seen:
            continue
        seen.add(spec.key)
        result.append(spec)
    if len(result) < count:
        raise ValueError(f"could not sample {count} distinct requests ({len(result)} found)")
    return tuple(result)


def coverage(specs: Iterable[RequestSpec]) -> dict[str, int]:
    """Counts that make a corpus gap visible instead of invisible."""
    specs = tuple(specs)
    return {
        "total": len(specs),
        "mechanism": sum(1 for spec in specs if spec.mechanism != "none"),
        "with_image": sum(1 for spec in specs if spec.slot_kind is not None),
        "flavour": sum(1 for spec in specs if spec.flavour),
        "full": sum(1 for spec in specs if spec.specificity == "full"),
        "partial": sum(1 for spec in specs if spec.specificity == "partial"),
        "bare": sum(1 for spec in specs if spec.specificity == "bare"),
        "objects": len({spec.object for spec in specs}),
        "targets": len({spec.target for spec in specs}),
        "mechanisms": len({spec.mechanism for spec in specs} - {"none"}),
    }
