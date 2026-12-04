"""Tests for image slots: the seam between a written request and the picture it asks for."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from partcraft.images import (
    ImageAsset,
    ImageSlot,
    extract_slots,
    fill_slots,
    load_assets,
    load_slots,
    verify_assets,
)

PROMPT = (
    "Here is the broken part: {{image:cx-001-broken}}. Make a replacement bracket that fits it, "
    "and show me what it should look like from the front: {{image:cx-001-front}}."
)


def test_slots_are_found_in_the_order_they_appear():
    assert extract_slots(PROMPT) == ("cx-001-broken", "cx-001-front")


def test_a_prompt_without_slots_is_left_alone():
    text, missing = fill_slots("Make a 40 x 25 x 4 mm plate.", {})

    assert text == "Make a 40 x 25 x 4 mm plate."
    assert missing == ()


def test_a_filled_slot_becomes_a_marker_the_training_renderer_can_attach():
    assets = {"cx-001-broken": ImageAsset("cx-001-broken", "/tmp/a.png", "abc", "composite")}

    text, missing = fill_slots(PROMPT, assets)

    assert "[image:cx-001-broken]" in text
    assert missing == ("cx-001-front",)


def test_an_unfilled_slot_keeps_its_placeholder_instead_of_disappearing():
    """Dropping it would turn a vision sample into a text sample that claims to have a picture."""
    text, missing = fill_slots(PROMPT, {})

    assert "{{image:cx-001-broken}}" in text
    assert missing == ("cx-001-broken", "cx-001-front")


def test_slot_ids_are_checked_when_the_slot_is_authored():
    with pytest.raises(ValueError):
        ImageSlot(slot="Broken Part", case_id="cx-001", kind="photo", description="a photo")


def test_a_request_picture_is_an_input_and_a_picture_of_the_answer_is_derived():
    """The role decides ordering: an input must exist before the build, a derived one after."""
    problem = ImageSlot("vs-001-problem", "vs-001", "problem", "the broken bracket")
    sketch = ImageSlot("vs-004-sketch", "vs-004", "sketch", "a pencil sketch of the stand")
    finished = ImageSlot("cx-001-done", "cx-001", "finished_part", "the printed enclosure")

    assert (problem.role, sketch.role, finished.role) == ("input", "input", "derived")


def test_slot_kind_must_be_one_the_pipeline_can_produce():
    with pytest.raises(ValueError):
        ImageSlot(slot="cx-001-front", case_id="cx-001", kind="hologram", description="a photo")


def test_a_slot_must_describe_what_the_picture_shows():
    with pytest.raises(ValueError):
        ImageSlot(slot="cx-001-front", case_id="cx-001", kind="photo", description="   ")


def test_assets_are_verified_against_their_recorded_hash(tmp_path: Path):
    good = tmp_path / "good.png"
    good.write_bytes(b"rendered bytes")
    stale = tmp_path / "stale.png"
    stale.write_bytes(b"different bytes")
    digest = hashlib.sha256(b"rendered bytes").hexdigest()
    manifest = tmp_path / "assets.jsonl"
    rows = [
        {"slot": "a", "path": str(good), "sha256": digest, "generator": "composite"},
        {"slot": "b", "path": str(stale), "sha256": digest, "generator": "composite"},
        {
            "slot": "c",
            "path": str(tmp_path / "absent.png"),
            "sha256": digest,
            "generator": "composite",
        },
    ]
    manifest.write_text("".join(json.dumps(row) + "\n" for row in rows))

    assets = load_assets(manifest)

    assert verify_assets(assets) == ("b", "c")


def test_every_slot_a_case_asks_for_is_described_in_the_manifest():
    """An orphan placeholder is a request for a picture nobody has said how to make."""
    root = Path(__file__).resolve().parents[1]
    described = {
        slot.slot
        for manifest in (root / "data/manifests").glob("*image-slots*.jsonl")
        for slot in load_slots(manifest)
    }
    asked: set[str] = set()
    for case_file in (root / "data/cases").glob("*.jsonl"):
        for line in case_file.read_text().splitlines():
            if line.strip():
                asked.update(extract_slots(json.loads(line)["prompt"]))

    assert asked <= described, f"undescribed slots: {sorted(asked - described)}"


def test_slots_load_from_a_manifest(tmp_path: Path):
    manifest = tmp_path / "slots.jsonl"
    manifest.write_text(
        '{"slot": "cx-001-front", "case_id": "cx-001", "kind": "finished_part", '
        '"description": "a 3D print of the enclosure on a desk"}\n'
    )

    slots = load_slots(manifest)

    assert slots[0].description.startswith("a 3D print")
    assert slots[0].kind == "finished_part"
