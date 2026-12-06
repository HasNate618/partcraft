"""Image slots in a request, and the assets that eventually fill them.

A vision sample cannot be authored as a photograph before the part exists. Instead the request
carries a slot naming the picture it wants, and the slot is filled later by whatever produces
that picture -- a render, a composite, a sketch. Keeping the slot in the prompt means the text
and the image stay one sample: the transcript says what the picture shows, and the manifest says
which file shows it.

Nothing here generates an image. It defines the seam, so the text corpus can be authored now and
the pictures dropped in when the image pipeline exists, without rewriting the prompts.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

SLOT_PATTERN = re.compile(r"\{\{image:([a-z0-9][a-z0-9._-]*)\}\}")
# The marker that survives into a training transcript once the slot is filled. The training
# renderer attaches the asset here, so a sample without an asset can never look like a sample
# with one.
MARKER_TEMPLATE = "[image:{slot}]"

# What the picture is *for*, because that decides where it can come from. The first three are
# things the user brings to the request; the last is a picture of the answer.
# - problem: the situation the user wants solved -- the broken part, the gap, the space.
# - sketch: the user's own rough drawing of what they want.
# - existing_part: a part they already have and want matched or adapted.
# - finished_part: a photo-look render of the result; derived, so it can only exist after a build.
SLOT_KINDS = ("problem", "sketch", "existing_part", "finished_part")
DERIVED_KINDS = ("finished_part",)


@dataclass(frozen=True)
class ImageSlot:
    """A picture a request asks for, described well enough to produce later."""

    slot: str
    case_id: str
    kind: str
    description: str

    @property
    def role(self) -> str:
        """Whether the picture is part of the request or a picture of the answer."""
        return "derived" if self.kind in DERIVED_KINDS else "input"

    def __post_init__(self) -> None:
        if not SLOT_PATTERN.fullmatch("{{image:" + self.slot + "}}"):
            raise ValueError(f"invalid slot id: {self.slot!r}")
        if self.kind not in SLOT_KINDS:
            raise ValueError(f"unsupported slot kind: {self.kind!r}")
        if not self.description.strip():
            raise ValueError("slot description must say what the picture shows")


@dataclass(frozen=True)
class ImageAsset:
    """A produced picture, with the hash that proves it is the one the manifest names."""

    slot: str
    path: str
    sha256: str
    generator: str

    @classmethod
    def from_file(cls, slot: str, path: Path, generator: str) -> ImageAsset:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        return cls(slot=slot, path=str(path), sha256=digest, generator=generator)


def extract_slots(prompt: str) -> tuple[str, ...]:
    """Slot ids in the order they appear, each once."""
    seen: list[str] = []
    for match in SLOT_PATTERN.finditer(prompt):
        if match.group(1) not in seen:
            seen.append(match.group(1))
    return tuple(seen)


def fill_slots(prompt: str, assets: Mapping[str, ImageAsset]) -> tuple[str, tuple[str, ...]]:
    """Replace filled slots with their marker and report the ones still missing.

    A missing slot keeps its placeholder text. Dropping it would turn a vision sample into a text
    sample that still claims to have a picture.
    """
    missing: list[str] = []

    def replace(match: re.Match[str]) -> str:
        slot = match.group(1)
        if slot in assets:
            return MARKER_TEMPLATE.format(slot=slot)
        if slot not in missing:
            missing.append(slot)
        return match.group(0)

    return SLOT_PATTERN.sub(replace, prompt), tuple(missing)


def load_slots(path: Path) -> tuple[ImageSlot, ...]:
    slots = []
    for line in Path(path).read_text().splitlines():
        if not line.strip():
            continue
        data = json.loads(line)
        slots.append(
            ImageSlot(
                slot=data["slot"],
                case_id=data["case_id"],
                kind=data["kind"],
                description=data["description"],
            )
        )
    return tuple(slots)


def load_assets(path: Path) -> dict[str, ImageAsset]:
    if not Path(path).is_file():
        return {}
    assets = {}
    for line in Path(path).read_text().splitlines():
        if not line.strip():
            continue
        data = json.loads(line)
        assets[data["slot"]] = ImageAsset(
            slot=data["slot"],
            path=data["path"],
            sha256=data["sha256"],
            generator=data["generator"],
        )
    return assets


def verify_assets(assets: Mapping[str, ImageAsset]) -> tuple[str, ...]:
    """Slots whose file is missing or whose bytes no longer match the recorded hash."""
    broken = []
    for slot, asset in assets.items():
        path = Path(asset.path)
        if not path.is_file():
            broken.append(slot)
            continue
        if hashlib.sha256(path.read_bytes()).hexdigest() != asset.sha256:
            broken.append(slot)
    return tuple(broken)
