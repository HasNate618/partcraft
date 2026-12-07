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
import re
from collections.abc import Iterable
from dataclasses import dataclass, field, fields

from partcraft.archetypes import classify_object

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
    # Fittings and fasteners. These are the shapes a real request mostly contains and the ones a
    # model gets right least often, because a bracket can be any shape and a bushing cannot.
    "mount": ("holds", "locates"),
    "foot": ("spaces", "locates"),
    "stopper": ("seals", "retains"),
    "ferrule": ("aligns", "joins"),
    "bushing": ("aligns", "guides"),
    "collar": ("retains", "aligns"),
    "shim": ("spaces", "aligns"),
    "fixture": ("locates", "holds"),
    "sled": ("holds", "guides"),
    "roller": ("guides", "spaces"),
    "pulley": ("guides", "retains"),
    "coupler": ("joins", "aligns"),
    "nozzle": ("guides",),
    "grille": ("covers", "divides"),
    "caddy": ("holds", "divides"),
    "shelf": ("holds", "divides"),
    "grommet": ("seals", "retains"),
    "gland": ("seals", "aligns"),
    "wedge": ("spaces", "retains"),
    "key": ("aligns", "retains"),
    "ring": ("spaces", "retains"),
    # Everyday objects. The corpus is for beginners at a kitchen table, and until now it could not
    # ask for a bottle while the fixtures folder held one.
    "bottle": ("holds", "seals"),
    "cup": ("holds",),
    "funnel": ("guides",),
    "planter": ("holds",),
    "organizer": ("divides", "holds"),
    "enclosure": ("covers", "holds"),
    "case": ("covers", "holds"),
    "handle": ("holds",),
    "dock": ("holds",),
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
    # What a container holds. A bottle is not a clamp: without this group the only targets a vessel
    # could act on were pipes and screws.
    "contents": (
        "a 500 ml drink",
        "a 250 g spool of filament",
        "a 180 mm stack of pens",
        "six AA batteries",
        "a 60 mm plant pot",
        "a 120 mm drill bit set",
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
    "bottle": ("contents",),
    "cup": ("contents",),
    "planter": ("contents",),
    "organizer": ("container", "held"),
    "enclosure": ("container",),
    "case": ("container",),
    "handle": ("held",),
    "dock": ("held",),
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
    # A living hinge is one continuous piece by definition, so "must come apart again" is not a
    # hard hinge, it is a different part. A teacher asked for both and declined, correctly.
    "living hinge": ("countersunk screws", "nut traps", "must come apart again"),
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
BED_LIMIT_MM = 250

# Furniture stops at the bed: a part that cannot be printed in one piece is a different request,
# and saying so is the job of the deliberately impossible ones, not of every large bracket.
SIZE_CLASSES: dict[str, tuple[int, int]] = {
    "pocket": (20, 80),
    "handheld": (85, 170),
    "furniture": (175, BED_LIMIT_MM),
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
# A part that has to contain its target needs room for it: two walls and a clearance either side.
FIT_CLEARANCE_MM = 2
# Archetypes whose whole job is to hold something, so both cross-section dimensions must clear the
# target. A bracket that locates a pipe can be a V; a housing cannot.
CONTAINING_ARCHETYPES = frozenset({"vessel_open", "vessel_closed"})
# A round target has to clear in every direction; a flat one only across its width. A housing for a
# 30 mm pipe needs a 34 mm bore, a housing over a 272 mm drawer front needs 272 mm once.
_FLAT_TARGET = re.compile(
    r"\b(board|front|panel|plate|sheet|door|drawer|shelf|phone|tablet|book|window|rail|gap|slot)\b"
    r"|\d+\s*x\s*\d+",
    re.IGNORECASE,
)


def target_is_flat(phrase: str) -> bool:
    """Whether the thing being fit is a plate rather than a rod."""
    return bool(_FLAT_TARGET.search(phrase))
SPANNING_UNDERSIZE = 1.0
ANCHOR_OVERSIZE = 1.15
SIZE_CLASS_WEIGHTS = {"pocket": 0.35, "handheld": 0.45, "furniture": 0.20}

# How a part's other two dimensions follow from its longest one. Buckets of 5 mm made every part
# a round number and every bracket the same bracket; proportions make a bottle tall and a panel
# flat, which is what the geometry judge measures against the archetype.
ARCHETYPE_PROPORTIONS: dict[str, tuple[tuple[float, float], tuple[float, float]]] = {
    # (middle / longest, shortest / middle)
    "panel": ((0.45, 0.95), (0.04, 0.20)),
    "solid": ((0.50, 1.00), (0.30, 0.95)),
    "vessel_open": ((0.55, 1.00), (0.25, 0.80)),
    "vessel_closed": ((0.35, 0.85), (1.00, 2.60)),
}

# A request that cannot be satisfied is part of the corpus. Without negatives, a model learns to
# attempt anything, which is the failure mode least wanted in a design assistant.
IMPOSSIBLE_SHARE = 0.05
IMPOSSIBLE_KIND_WEIGHTS = {"contradictory": 0.60, "exceeds_bed": 0.40}
# Nothing thinner than this is asked for: below 1.2 mm a wall will not print, and a request that
# cannot be printed teaches the model a shape that cannot be made.
PRINT_FLOOR_MM = 2
# A request has to be satisfiable by the shape it names. A 27 x 22 x 2 mm cap with a 3 mm minimum
# wall and a snap arm is not a hard request, it is a contradictory one: the model that builds 22 mm
# instead of 2 mm is right and the sampler is wrong. So the floor rises with what was asked for.
WALL_CONSTRAINT = "3 mm minimum wall"
WALL_FLOOR_MM = 3
MECHANISM_FLOOR_MM = 4
# A request that asks for one part and for something that comes apart is unsatisfiable, and it is
# unsatisfiable for a reason a reader can point at. The pair is fixed rather than drawn, so the
# corpus knows exactly which invariant each impossible request breaks.
CONTRADICTORY_CONSTRAINTS: tuple[str, str] = ("one part only", "must come apart again")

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
    "mount": ("handheld", "furniture"),
    "foot": ("pocket", "handheld"),
    "stopper": ("pocket",),
    "ferrule": ("pocket",),
    "bushing": ("pocket",),
    "collar": ("pocket",),
    "shim": ("pocket",),
    "fixture": ("handheld", "furniture"),
    "sled": ("handheld",),
    "roller": ("pocket",),
    "pulley": ("pocket", "handheld"),
    "coupler": ("pocket", "handheld"),
    "nozzle": ("pocket",),
    "grille": ("handheld", "furniture"),
    "caddy": ("handheld", "furniture"),
    "shelf": ("furniture",),
    "grommet": ("pocket",),
    "gland": ("pocket",),
    "wedge": ("pocket",),
    "key": ("pocket",),
    "ring": ("pocket",),
    "bottle": ("pocket", "handheld"),
    "cup": ("pocket",),
    "funnel": ("pocket",),
    "planter": ("handheld",),
    "organizer": ("handheld", "furniture"),
    "enclosure": ("handheld", "furniture"),
    "case": ("pocket", "handheld"),
    "handle": ("handheld",),
    "dock": ("pocket", "handheld"),
}

ASSEMBLY_WEIGHTS = {"single": 0.70, "mated_pair": 0.20, "lid_and_body": 0.10}
LID_AND_BODY_OBJECTS = ("tray", "housing", "rack")

MATERIAL_WEIGHTS = {"PLA": 0.60, "PETG": 0.30, "TPU": 0.10}

REVISION_SHARE = 0.15

# A revision asks for a delta on the part just built. Each entry names an axis so the harness knows
# what the answer should measure without having to read the model's mind: the first component is the
# longest dimension, the third is the height.
REVISION_CHANGES = {
    "shorter": 2,
    "taller": 2,
    "longer": 0,
    "narrower": 1,
    "wider": 1,
}
REVISION_DELTA_MM = (5, 30)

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
    # What the follow-up turn asks for. Without this a revision was a flag with no words behind it,
    # so 161 of 1,000 requests could not be rendered at all.
    change: str | None = field(default=None)
    change_mm: int | None = field(default=None)
    feasible: bool = field(default=True)
    impossible_kind: str | None = field(default=None)

    @classmethod
    def from_dict(cls, data: dict) -> RequestSpec:
        """Rebuild one specification from its JSON form.

        Written out explicitly rather than splatted, so a field added later with a default
        still loads an older file instead of raising on the key it never had.
        """
        sequence_fields = {"constraints", "dimensions"}
        values = {}
        for item in fields(cls):
            if item.name not in data:
                continue
            value = data[item.name]
            values[item.name] = tuple(value) if item.name in sequence_fields and value else value
        return cls(**values)

    @property
    def revised_dimensions(self) -> tuple[int, int, int] | None:
        """The overall size the follow-up turn asks for, or None when no triple was stated."""
        if self.dimensions is None or self.change is None or self.change_mm is None:
            return None
        axis = REVISION_CHANGES[self.change]
        values = list(self.dimensions)
        sign = -1 if self.change in ("shorter", "narrower") else 1
        values[axis] = max(4, values[axis] + sign * self.change_mm)
        return tuple(values)  # type: ignore[return-value]

    @property
    def revised_rough_size(self) -> int | None:
        """The rough size the follow-up turn asks for, when only a rough size was ever stated."""
        if self.rough_size is None or self.change is None or self.change_mm is None:
            return None
        sign = -1 if self.change in ("shorter", "narrower") else 1
        return max(20, self.rough_size + sign * self.change_mm)

    @property
    def expects_refusal(self) -> bool:
        """An impossible request is a request to say so, not to build something."""
        return not self.feasible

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


_TARGET_MM = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s*mm\b")

# One dimension inside a target phrase. A pair like "100 x 70 mm" is a real product size and is left
# alone: rescaling half of it would describe a phone that does not exist.
_TARGET_RESCALE = (0.6, 1.8)


def target_template(phrase: str) -> str:
    """The phrase with its millimetre value replaced, for comparing against the vocabulary."""
    return _TARGET_MM.sub("N", phrase)


def sample_target(rng: random.Random, action: str, obj: str | None = None) -> str:
    """A target phrase, with its one size varied.

    The vocabulary is 48 fixed strings, so 7,000 rows would repeat "a 30 mm copper pipe" a hundred
    times and the model would learn that pipe. Varying the number keeps the phrase and drops the
    memorisation.
    """
    phrase = rng.choice(targets_for(action, obj))
    matches = list(_TARGET_MM.finditer(phrase))
    if len(matches) != 1 or " x " in phrase:
        return phrase
    value = float(matches[0].group(1))
    if value < 5:
        return phrase
    scaled = max(4, int(round(value * rng.uniform(*_TARGET_RESCALE))))
    return f"{phrase[: matches[0].start()]}{scaled} mm{phrase[matches[0].end() :]}"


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


def dimension_floor_mm(*, mechanism: str, constraints: tuple[str, ...]) -> int:
    """The thinnest dimension this request can honestly ask for, given what it also asks for."""
    floor = PRINT_FLOOR_MM
    if WALL_CONSTRAINT in constraints:
        floor = max(floor, WALL_FLOOR_MM)
    if mechanism != "none":
        floor = max(floor, MECHANISM_FLOOR_MM)
    return floor


def sample_dimensions(
    rng: random.Random,
    *,
    anchor_mm: int | None,
    size_class: str,
    archetype: str = "solid",
    spanning: bool = False,
    floor_mm: int = PRINT_FLOOR_MM,
    target_text: str = "",
) -> tuple[int, int, int]:
    """Three decreasing dimensions in whole millimetres, shaped by the archetype.

    Anchored to the target where the part has to fit it. Continuous rather than stepped: a 137 mm
    tray is a different request from a 135 mm one, and a grid of 5 mm made the corpus repeat
    itself.
    """
    if anchor_mm is not None:
        anchor_mm = max(anchor_mm, ANCHOR_FLOOR_MM)
        undersize = SPANNING_UNDERSIZE if spanning else ANCHOR_UNDERSIZE
        low = anchor_mm * undersize
        high = max(low, anchor_mm * ANCHOR_OVERSIZE)
    else:
        low, high = SIZE_CLASSES[size_class]
    longest = int(round(rng.uniform(max(20.0, low), high)))
    middle_ratio, short_ratio = ARCHETYPE_PROPORTIONS.get(
        archetype, ARCHETYPE_PROPORTIONS["solid"]
    )
    middle = int(round(longest * rng.uniform(*middle_ratio)))
    shortest = int(round(middle * rng.uniform(*short_ratio)))
    # The floor wins over the proportions: a shelf may be 4% of its length thick, a cap with a snap
    # arm may not.
    middle = max(floor_mm, min(middle, longest))
    shortest = max(floor_mm, min(shortest, middle))
    if anchor_mm is not None and not target_is_flat(target_text) and (
        spanning or archetype in CONTAINING_ARCHETYPES
    ):
        # A housing that covers a 19 mm tube cannot be 12 mm across. Proportions do not know what a
        # part is for, so the fit sets the floor -- and the part grows in proportion rather than
        # becoming a square block, which is what clamping both dimensions produced.
        required = anchor_mm + 2 * FIT_CLEARANCE_MM
        longest = max(longest, required)
        middle = max(middle, min(required, longest))
    return (longest, middle, shortest)


def _impossible_kind(rng: random.Random) -> str:
    return _weighted_choice(rng, IMPOSSIBLE_KIND_WEIGHTS)


def _sampled_dimensions(
    rng: random.Random,
    *,
    anchor_mm: int | None,
    size_class: str,
    archetype: str,
    spanning: bool,
    impossible_kind: str | None,
    floor_mm: int = PRINT_FLOOR_MM,
    target_text: str = "",
) -> tuple[int, int, int]:
    if impossible_kind == "exceeds_bed":
        # Well past any single-piece print, so the defect is the size itself and not a judgement
        # call about splitting the part.
        longest = int(round(rng.uniform(BED_LIMIT_MM * 1.8, BED_LIMIT_MM * 3.0)))
        middle = int(round(longest * rng.uniform(0.4, 0.9)))
        shortest = int(round(middle * rng.uniform(0.05, 0.4)))
        return (longest, max(1, middle), max(1, min(middle, shortest)))
    return sample_dimensions(
        rng,
        anchor_mm=anchor_mm,
        size_class=size_class,
        archetype=archetype,
        spanning=spanning,
        floor_mm=floor_mm,
        target_text=target_text,
    )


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
    target = sample_target(rng, action, chosen_object)

    specificity = _weighted_choice(rng, SPECIFICITY_WEIGHTS)
    slot_kind = _weighted_choice(rng, SLOT_KIND_WEIGHTS)
    # A bare or partial request still carries one hard requirement, so there is always something
    # for the harness to be right or wrong about.
    allowed = allowed_constraints(chosen_object, chosen_mechanism or "none")
    constraint_count = min(2 if specificity == "full" else 1, len(allowed))
    constraints = tuple(rng.sample(list(allowed), constraint_count))
    impossible_kind = _impossible_kind(rng) if rng.random() < IMPOSSIBLE_SHARE else None
    if impossible_kind == "exceeds_bed" and specificity == "bare":
        # A bare request states no size, so a size defect has nothing to attach to.
        impossible_kind = "contradictory"
    if impossible_kind == "contradictory":
        banned = set(MECHANISM_EXCLUDED_CONSTRAINTS.get(chosen_mechanism or "none", ()))
        if banned & set(CONTRADICTORY_CONSTRAINTS):
            impossible_kind = None
        else:
            constraints = CONTRADICTORY_CONSTRAINTS
    anchor_mm = target_millimetres(target) if action in ANCHORED_ACTIONS else None
    allowed_classes = OBJECT_SIZE_CLASSES.get(chosen_object, tuple(SIZE_CLASSES))
    size_weights = {name.lower(): weight for name, weight in SIZE_CLASS_WEIGHTS.items()}
    size_class = _weighted_choice(
        rng, {name: size_weights[name] for name in allowed_classes}
    )
    archetype = classify_object(chosen_object)
    dimensions: tuple[int, int, int] | None = None
    rough_size: int | None = None
    if specificity == "full":
        dimensions = _sampled_dimensions(
            rng,
            anchor_mm=anchor_mm,
            size_class=size_class,
            archetype=archetype,
            spanning=action in SPANNING_ACTIONS,
            impossible_kind=impossible_kind,
            floor_mm=dimension_floor_mm(
                mechanism=chosen_mechanism or "none", constraints=constraints
            ),
            target_text=target,
        )
        size_class = size_class_of(dimensions[0])
    elif specificity == "partial":
        if impossible_kind == "exceeds_bed":
            rough_size = int(round(rng.uniform(BED_LIMIT_MM * 1.05, BED_LIMIT_MM * 1.6)))
        else:
            low, high = SIZE_CLASSES[size_class]
            if anchor_mm is not None:
                # A partial request states only a rough size, and this branch used to ignore
                # SPANNING_ACTIONS entirely: every "housing that covers a 193 mm pot" got a size
                # drawn from 0.85x the pot, which cannot enclose it. A part that must span its
                # target may not undershoot it, whichever way the size was drawn.
                undersize = (
                    SPANNING_UNDERSIZE if action in SPANNING_ACTIONS else ANCHOR_UNDERSIZE
                )
                low = int(max(anchor_mm, ANCHOR_FLOOR_MM) * undersize)
                high = int(max(anchor_mm, ANCHOR_FLOOR_MM) * ANCHOR_OVERSIZE)
            rough_size = int(round(rng.uniform(max(20.0, low), high)))
    # A bare request states no size, so there is nothing for a follow-up to change: "make it
    # taller" needs a height to be taller than.
    revision = rng.random() < REVISION_SHARE and specificity != "bare"
    change = change_mm = None
    if revision:
        change = rng.choice(sorted(REVISION_CHANGES))
        low, high = REVISION_DELTA_MM
        change_mm = int(round(rng.uniform(low, high)))
        if dimensions is not None and change in ("shorter", "narrower"):
            # A shrink that lands on the floor changes nothing, so the follow-up would ask for the
            # part it already has.
            component = dimensions[REVISION_CHANGES[change]]
            change_mm = min(change_mm, max(2, int(component * 0.4)))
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
        revision=revision,
        change=change,
        change_mm=change_mm,
        feasible=impossible_kind is None,
        impossible_kind=impossible_kind,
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
        "impossible": sum(1 for spec in specs if spec.expects_refusal),
        "impossible_kinds": {
            kind: sum(1 for spec in specs if spec.impossible_kind == kind)
            for kind in IMPOSSIBLE_KIND_WEIGHTS
        },
        "archetypes": {
            name: sum(1 for spec in specs if classify_object(spec.object) == name)
            for name in ARCHETYPE_PROPORTIONS
        },
        "distinct_longest_mm": len(
            {spec.dimensions[0] for spec in specs if spec.dimensions is not None}
        ),
    }
