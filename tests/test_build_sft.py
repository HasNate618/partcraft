"""End-to-end tests for the corpus writer: curated runs -> manifest -> SFT rows."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import scripts.build_sft as build_sft

PROMPT = "I need a tray that holds a 30 mm copper pipe, about 120 x 80 x 40 mm."
PROGRAM = "import cadquery as cq\nresult = cq.Workplane('XY').box(120, 80, 40)\n"
MEASUREMENT = {
    "units": "mm",
    "solid_count": 1,
    "valid": True,
    "watertight": True,
    "bbox_mm": {"x": 120.0, "y": 80.0, "z": 40.0},
}


def attempt(number: int, *, program=PROGRAM, ok=True, prompt=PROMPT, turn=1, refusal=None):
    return {
        "attempt": number,
        "turn": turn,
        "run_id": f"harness-attempt-{number}",
        "prompt": prompt,
        "feedback": None,
        "response": f"```python\n{program}\n```",
        "program": program,
        "execution": {"ok": ok, "measurement": MEASUREMENT if ok else None},
        "spec_check": None,
        "refusal": refusal,
        "archetype_checks": [],
        "prompt_checks": [
            {
                "kind": "bbox_triple",
                "values_mm": [120.0, 80.0, 40.0],
                "source": "120 x 80 x 40 mm",
                "status": "pass",
                "detail": "120.0 mm against 120.0 mm (+0.0%)",
            }
        ],
        "print_verdict": {"print_ready": True},
        "usage": {"prompt_tokens": 10, "completion_tokens": 20},
        "latency_s": 0.5,
        "finish_reason": "stop",
        "error": None,
        "created_at": "2026-01-01T00:00:00+00:00",
        "metadata": {
            "prompt_hash": hashlib.sha256(prompt.encode()).hexdigest(),
            "spec_hash": None,
            "model": "test-model",
            "endpoint": "http://test.invalid/v1",
        },
    }


def write_case(runs: Path, case_id: str, attempts: list[dict], *, complete=True) -> None:
    case_dir = runs / case_id
    case_dir.mkdir(parents=True, exist_ok=True)
    (case_dir / "attempts.jsonl").write_text(
        "".join(json.dumps(item, sort_keys=True) + "\n" for item in attempts), encoding="utf-8"
    )
    (case_dir / "curation.json").write_text(
        json.dumps(
            {
                "status": "success" if complete else "failed",
                "complete": complete,
                "stop_reason": "success" if complete else "attempts_exhausted",
                "provenance": {"case_id": case_id, "split": "train", "tier": 2},
            }
        ),
        encoding="utf-8",
    )


def test_a_curated_run_becomes_a_manifest_and_a_training_file(tmp_path):
    runs = tmp_path / "runs"
    write_case(runs, "req-000000000001", [attempt(1)])
    write_case(
        runs,
        "req-000000000002",
        [
            attempt(
                1,
                program=None,
                ok=False,
                refusal={"expected": True, "observed": True, "kind": "contradictory"},
            )
        ],
    )
    write_case(runs, "req-000000000003", [attempt(1)], complete=False)

    assert (
        build_sft.main(
            [
                "--runs",
                str(runs),
                "--manifest",
                str(tmp_path / "corpus.jsonl"),
                "--out",
                str(tmp_path / "train.jsonl"),
            ]
        )
        == 0
    )

    manifest = [
        json.loads(line)
        for line in (tmp_path / "corpus.jsonl").read_text().splitlines()
        if line.strip()
    ]
    rows = [
        json.loads(line)
        for line in (tmp_path / "train.jsonl").read_text().splitlines()
        if line.strip()
    ]

    assert len(manifest) == 2, "the incomplete case must not reach the manifest"
    assert {record["bucket"] for record in manifest} == {"prompt_verified", "refused_correctly"}
    assert len(rows) == 2
    trainable = {row["bucket"] for row in rows}
    assert trainable == {"prompt_verified", "refused_correctly"}
    assert all(row["train_on"] for row in rows)


def test_the_training_file_can_be_rebuilt_from_the_manifest_alone(tmp_path):
    runs = tmp_path / "runs"
    write_case(runs, "req-000000000010", [attempt(1)])
    manifest_path = tmp_path / "corpus.jsonl"
    first = tmp_path / "first.jsonl"
    second = tmp_path / "second.jsonl"

    build_sft.main(
        ["--runs", str(runs), "--manifest", str(manifest_path), "--out", str(first)]
    )
    build_sft.main(
        [
            "--from-manifest",
            "--manifest",
            str(manifest_path),
            "--out",
            str(second),
        ]
    )

    assert first.read_text() == second.read_text()


def test_a_two_turn_case_reaches_the_training_file_as_one_conversation(tmp_path):
    runs = tmp_path / "runs"
    write_case(
        runs,
        "req-000000000020",
        [attempt(1), attempt(2, prompt="Same as before, but 20 mm taller.", turn=2)],
    )

    build_sft.main(
        [
            "--runs",
            str(runs),
            "--manifest",
            str(tmp_path / "corpus.jsonl"),
            "--out",
            str(tmp_path / "train.jsonl"),
        ]
    )

    row = json.loads((tmp_path / "train.jsonl").read_text().splitlines()[0])
    roles = [message["role"] for message in row["messages"]]

    assert roles == ["system", "user", "assistant", "user", "assistant"]
    assert row["messages"][3]["content"] == "Same as before, but 20 mm taller."
    assert row["turn"] == 2
