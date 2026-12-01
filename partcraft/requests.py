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

import math
import random
import re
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
    "screw thread": ("0.4 mm snap clearance", "0.3 mm sliding clearance"),
    "press fit": ("0.4 mm snap clearance", "0.3 mm sliding clearance", "adhesive mounted"),
    "living hinge": ("countersunk screws", "nut traps"),
    "snap fit": ("0.3 mm sliding clearance", "adhesive mounted"),
    "captive pin": ("adhesive mounted",),
    "ratchet": ("adhesive mounted",),
}

# Requirements a mechanism has to meet. A mechanism that is only named is vague; the stall-and-
# burn prompts are the ones that say "living hinge" and nothing about what it must survive.
MECHANISM_REQUIREMENTS: dict[str, tuple[str, ...]] = {
    "living hinge": (
        "opens 180 degrees",
        "survives 500 open-close cycles",
        "no cracking after 100 cycles",
    ),
    "snap fit": (
        "clips on and comes off 20 times without cracking",
        "holds against a 5 N pull",
        "snaps audibly into place",
    ),
    "press fit": (
        "presses in by hand and does not pull out",
        "stays put without glue",
    ),
    "screw thread": (
        "takes 3 turns to seat",
        "threads engage without binding",
    ),
    "pin hinge": (
        "swings freely with 0.3 mm clearance",
        "holds open at 100 degrees",
    ),
    "captive pin": (
        "the pin stays captive and can be removed once",
        "assembles without tools",
    ),
    "sliding rail": (
        "slides 50 mm and stops at both ends",
        "runs without wobble",
    ),
    "compliant clip": (
        "deflects 3 mm without yielding",
        "holds without slipping",
    ),
    "ratchet": (
        "holds 8 positions across a 90 degree arc",
        "indexes in one direction only",
    ),
}

# Objects declare which constraints can apply to them. A compliant clip is the fastening, so it
# does not also get countersunk screws; a knob does not carry 5 kg.
OBJECT_EXCLUDED_CONSTRAINTS: dict[str, tuple[str, ...]] = {
    "cap": ("countersunk screws", "nut traps", "must hold 5 kg", "high vibration"),
    "cover": ("nut traps", "must hold 5 kg"),
    "knob": ("countersunk screws", "nut traps", "must hold 5 kg", "zip-tied on"),
    "dial": ("countersunk screws", "nut traps", "must hold 5 kg", "zip-tied on"),
    "spacer": ("countersunk screws", "nut traps", "must hold 5 kg", "food contact"),
    "sleeve": ("countersunk screws", "nut traps", "must hold 5 kg"),
    "adaptor": ("must hold 5 kg", "food contact"),
    "divider": ("countersunk screws", "must hold 5 kg", "high vibration"),
    "hinge": ("food contact", "must hold 5 kg", "zip-tied on", "adhesive mounted"),
    "latch": ("food contact",),
    "jig": ("food contact",),
    "clip": ("nut traps",),
    "spool": ("must hold 5 kg", "countersunk screws"),
}

# Scale. Teacher-written prompts otherwise cluster around one default size, which is invisible
# in the text but obvious in the geometry.
SIZE_CLASSES: dict[str, tuple[int, int]] = {
    "pocket": (20, 80),
    "handheld": (85, 170),
    "furniture": (175, 450),
}
SIZE_CLASS_CEILINGS = (("pocket", 80), ("handheld", 170))

# A part that spans something is sized by that something, not by a roll of the dice: a lid for a
# 70 mm jar is about 70 mm. Actions where the part is a small fitting on a large target — a latch
# on a 400 mm drawer front — are not anchored, because the number describes the target, not the
# part. Neither is a part for a 3 mm pin, which can be any size down to the print floor.
ANCHORED_ACTIONS = frozenset(
    {"divides", "spaces", "covers", "seals", "hinges", "holds", "clamps", "locates", "aligns"}
)
ANCHOR_FLOOR_MM = 20
# A lid over a 70 mm jar cannot be 60 mm across, so covering actions may not undershoot; a bracket
# that locates a 70 mm part legitimately can.
SPANNING_ACTIONS = frozenset({"covers", "seals", "hinges"})
ANCHOR_UNDERSIZE = 0.85
SPANNING_UNDERSIZE = 1.0
ANCHOR_OVERSIZE = 1.15
SIZE_CLASS_WEIGHTS = {"pocket": 0.35, "handheld": 0.45, "furniture": 0.20}

# One part is the default; assemblies are the class the model fails hardest.
# Some objects are only plausible at one scale: a knob is a pocket part, a rack is not.
OBJECT_SIZE_CLASSES: dict[str, tuple[str, ...]] = {
    "clip": ("pocket",),
    "cap": ("pocket",),
    "knob": ("pocket",),
    "dial": ("pocket",),
    "spacer": ("pocket", "handheld"),
    "sleeve": ("pocket", "handheld"),
    "adaptor": ("pocket", "handheld"),
    "latch": ("pocket", "handheld"),
    "cover": ("pocket", "handheld"),
    "spool": ("pocket", "handheld"),
    "spindle": ("pocket", "handheld"),
    "hook": ("pocket", "handheld"),
    "divider": ("pocket", "handheld"),
    "hinge": ("pocket", "handheld"),
    "cradle": ("handheld",),
    "guide": ("handheld",),
    "tray": ("handheld", "furniture"),
    "rack": ("handheld", "furniture"),
    "housing": ("handheld", "furniture"),
    "stand": ("handheld", "furniture"),
    "jig": ("handheld", "furniture"),
    "chute": ("handheld", "furniture"),
    "bracket": ("handheld", "furniture"),
    "clamp": ("handheld", "furniture"),
}

ASSEMBLY_WEIGHTS = {"single": 0.70, "mated_pair": 0.20, "lid_and_body": 0.10}
LID_AND_BODY_OBJECTS = ("tray", "housing", "rack")

MATERIAL_WEIGHTS = {"PLA": 0.60, "PETG": 0.30, "TPU": 0.10}

REVISION_SHARE = 0.15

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
    size_class: str = field(default="handheld")
    dimensions: tuple[int, int, int] | None = field(default=None)
    rough_size: int | None = field(default=None)
    assembly: str = field(default="single")
    requirement: str | None = field(default=None)
    material: str = field(default="PLA")
    revision: bool = field(default=False)

    @property
    def key(self) -> tuple[str, ...]:
        """Identity for de-duplication.

        Specificity is part of the identity: "a tray for a 300 mm drawer, 255 mm wide" and "a
        tray for a 300 mm drawer" are different requests to the model and different samples to
        the corpus. Leaving it out capped the cell table at 588 single-part cells, which is why a
        declared 70/20/10 assembly mix could not be realised at 1,000 samples.
        """
        return (
            self.object,
            self.action,
            self.target,
            self.mechanism,
            self.assembly,
            self.specificity,
        )


def _weighted_choice(rng: random.Random, options: dict[str, float]) -> str:
    """Weighted draw that normalises, so a filtered subset of weights still sums to one."""
    total = sum(options.values())
    if total <= 0:
        raise ValueError("cannot choose from empty weights")
    roll = rng.random() * total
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


def allowed_constraints(obj: str, mechanism: str) -> tuple[str, ...]:
    """Constraints that are not contradicted by the object or the mechanism."""
    banned = set(MECHANISM_EXCLUDED_CONSTRAINTS.get(mechanism, ()))
    banned |= set(OBJECT_EXCLUDED_CONSTRAINTS.get(obj, ()))
    allowed = tuple(item for item in CONSTRAINTS if item not in banned)
    # Printing parts in place only means something when something moves.
    if mechanism == "none":
        allowed = tuple(item for item in allowed if item != "prints in place")
    return allowed


def size_class_of(longest_mm: int) -> str:
    for name, ceiling in SIZE_CLASS_CEILINGS:
        if longest_mm <= ceiling:
            return name
    return "furniture"


def target_millimetres(target: str) -> int | None:
    """The first number in a target, if it has one. ``4.5 mm screw`` gives 4."""
    match = re.search(r"(\d+(?:\.\d+)?)\s*mm", target)
    return int(round(float(match.group(1)))) if match else None


def sample_dimensions(
    rng: random.Random, *, anchor_mm: int | None, size_class: str, spanning: bool = False
) -> tuple[int, int, int]:
    """Three decreasing dimensions in 5 mm steps, anchored to the target where they must fit."""
    if anchor_mm is not None:
        anchor_mm = max(anchor_mm, ANCHOR_FLOOR_MM)
        undersize = SPANNING_UNDERSIZE if spanning else ANCHOR_UNDERSIZE
        low = math.ceil(anchor_mm * undersize / 5) * 5
        high = max(low, math.floor(anchor_mm * ANCHOR_OVERSIZE / 5) * 5)
    else:
        low, high = SIZE_CLASSES[size_class]
    longest = rng.randrange(max(20, low), high + 1, 5)
    middle = rng.randrange(max(15, longest // 2), longest + 1, 5)
    shortest = rng.randrange(max(10, middle // 2), middle + 1, 5)
    return (longest, middle, shortest)


def _sample_one(
    rng: random.Random, *, mechanism: str | None, assembly: str | None = None
) -> RequestSpec:
    chosen_assembly = assembly if assembly is not None else _weighted_choice(
        rng, ASSEMBLY_WEIGHTS
    )
    assembly = chosen_assembly
    chosen_mechanism = mechanism
    pool: tuple[str, ...] = (
        MECHANISM_OBJECTS[mechanism] if mechanism is not None else tuple(OBJECT_ACTIONS)
    )
    if assembly == "lid_and_body":
        # Only objects that contain something can have a lid, so the assembly constrains the
        # object. Collapsing it back to "single" instead threw away 90% of the declared share.
        with_lid = tuple(obj for obj in pool if obj in LID_AND_BODY_OBJECTS)
        if with_lid:
            pool = with_lid
        else:
            # No lid-capable object carries this mechanism. Keep the assembly and drop the
            # mechanism rather than silently resampling the assembly.
            pool = LID_AND_BODY_OBJECTS
            chosen_mechanism = None
    chosen_object = rng.choice(pool)
    action = rng.choice(OBJECT_ACTIONS[chosen_object])
    target = rng.choice(targets_for(action, chosen_object))

    specificity = _weighted_choice(rng, SPECIFICITY_WEIGHTS)
    slot_kind = _weighted_choice(rng, SLOT_KIND_WEIGHTS)
    # A bare or partial request still carries one hard requirement, so there is always something
    # for the harness to be right or wrong about.
    allowed = allowed_constraints(chosen_object, chosen_mechanism or "none")
    constraint_count = min(2 if specificity == "full" else 1, len(allowed))
    constraints = tuple(rng.sample(list(allowed), constraint_count))
    anchor_mm = target_millimetres(target) if action in ANCHORED_ACTIONS else None
    allowed_classes = OBJECT_SIZE_CLASSES.get(chosen_object, tuple(SIZE_CLASSES))
    size_weights = {name.lower(): weight for name, weight in SIZE_CLASS_WEIGHTS.items()}
    size_class = _weighted_choice(
        rng, {name: size_weights[name] for name in allowed_classes}
    )
    dimensions: tuple[int, int, int] | None = None
    rough_size: int | None = None
    if specificity == "full":
        dimensions = sample_dimensions(
            rng,
            anchor_mm=anchor_mm,
            size_class=size_class,
            spanning=action in SPANNING_ACTIONS,
        )
        size_class = size_class_of(dimensions[0])
    elif specificity == "partial":
        low, high = SIZE_CLASSES[size_class]
        if anchor_mm is not None:
            low = int(max(anchor_mm, ANCHOR_FLOOR_MM) * ANCHOR_UNDERSIZE)
            high = int(max(anchor_mm, ANCHOR_FLOOR_MM) * ANCHOR_OVERSIZE)
        rough_size = rng.randrange(max(20, low), high + 1, 5)
    return RequestSpec(
        object=chosen_object,
        action=action,
        target=target,
        specificity=specificity,
        mechanism=chosen_mechanism or "none",
        constraints=constraints,
        flavour=rng.random() < FLAVOUR_SHARE,
        slot_kind=None if slot_kind == "none" else slot_kind,
        size_class=size_class,
        dimensions=dimensions,
        rough_size=rough_size,
        assembly=assembly,
        requirement=(
            rng.choice(MECHANISM_REQUIREMENTS[chosen_mechanism])
            if chosen_mechanism is not None
            else None
        ),
        material=_weighted_choice(rng, MATERIAL_WEIGHTS),
        revision=rng.random() < REVISION_SHARE,
    )


def sample_requests(count: int, seed: int) -> tuple[RequestSpec, ...]:
    """Return ``count`` distinct request specifications, deterministic for a seed."""
    if count < 1:
        raise ValueError("count must be at least 1")
    rng = random.Random(seed)
    mechanisms: list[str] = sorted(MECHANISM_OBJECTS)
    mechanism_slots = round(count * MECHANISM_SHARE)
    result: list[RequestSpec] = []
    seen: set[tuple[str, ...]] = set()
    assembly_slots = {
        name: round(count * weight) for name, weight in ASSEMBLY_WEIGHTS.items()
    }
    assembly_counts = dict.fromkeys(ASSEMBLY_WEIGHTS, 0)
    attempts = 0
    drawn = 0
    stalled = 0
    while len(result) < count and attempts < count * 500:
        attempts += 1
        # Rare assembly classes have fewer distinct cells than "single", so an undirected draw
        # loses them to de-duplication. Slots keep the realised mix at the declared mix.
        wanted_assembly = next(
            (
                name
                for name, slots in assembly_slots.items()
                if assembly_counts[name] < slots
            ),
            None,
        )
        if drawn < mechanism_slots:
            spec = _sample_one(
                rng,
                mechanism=mechanisms[drawn % len(mechanisms)],
                assembly=wanted_assembly,
            )
        else:
            spec = _sample_one(rng, mechanism=None, assembly=wanted_assembly)
        if spec.key in seen:
            stalled += 1
            if stalled > 400:
                # This assembly class has no unclaimed cells left. Stop steering toward it
                # rather than spinning, and let the remaining draws use what still exists.
                for name, slots in assembly_slots.items():
                    if assembly_counts[name] < slots:
                        assembly_slots[name] = assembly_counts[name]
                stalled = 0
            continue
        stalled = 0
        seen.add(spec.key)
        if spec.mechanism != "none":
            drawn += 1
        assembly_counts[spec.assembly] += 1
        result.append(spec)
    if len(result) < count:
        raise ValueError(f"could not sample {count} distinct requests ({len(result)} found)")
    return tuple(result)


def coverage(specs: Iterable[RequestSpec]) -> dict[str, object]:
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
        "assemblies": {
            name: sum(1 for spec in specs if spec.assembly == name)
            for name in ASSEMBLY_WEIGHTS
        },
        "revisions": sum(1 for spec in specs if spec.revision),
        "materials": {
            name: sum(1 for spec in specs if spec.material == name) for name in MATERIAL_WEIGHTS
        },
        "size_classes": {
            name: sum(1 for spec in specs if spec.size_class == name) for name in SIZE_CLASSES
        },
        "constraints": len({item for spec in specs for item in spec.constraints}),
    }
