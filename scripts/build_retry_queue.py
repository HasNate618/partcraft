"""Build the next queue from what is already on disk.

A case is only done when an attempt passed the gate, so failures and cases that produced no
transcript at all stay in the queue. Counting a `conversation.json` as done is what let a paused
endpoint mark three hundred cases finished in an hour.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

BANK = Path("data/cases/v2_bank_ds.jsonl")
RUNS = Path("results/runs")


def passed_case_ids() -> set[str]:
    passed: set[str] = set()
    for path in RUNS.glob("*/v2-*/conversation.json"):
        try:
            record = json.loads(path.read_text())
        except (OSError, ValueError):
            # A reboot mid-write leaves a truncated transcript. It is not evidence of a passing row,
            # so the case simply stays in the queue instead of taking the whole rebuild down.
            continue
        attempts = record.get("gate_summary") or []
        if any(a.get("passes") for a in attempts if isinstance(a, dict)):
            passed.add(record["case_id"])
    return passed


def main() -> int:
    rows = [json.loads(line) for line in BANK.read_text().splitlines() if line.strip()]
    passed = passed_case_ids()
    queue = [r for r in rows if r["case_id"] not in passed]

    out = Path("data/cases")
    (out / "v2_retry.jsonl").write_text(
        "".join(json.dumps({"case_id": r["case_id"], "prompt": r["prompt"]}) + "\n" for r in queue)
    )
    # The vault is fast and the free tier is slow, so the quick teacher takes four fifths. The
    # slices are disjoint, which keeps two runs from paying for the same prompt.
    slices = {
        "v2_retry_free.jsonl": [r for i, r in enumerate(queue) if i % 5 == 4],
        "v2_retry_vault.jsonl": [r for i, r in enumerate(queue) if i % 5 != 4],
    }
    for name, sel in slices.items():
        body = "".join(
            json.dumps({"case_id": r["case_id"], "prompt": r["prompt"]}) + "\n" for r in sel
        )
        (out / name).write_text(body)

    print(f"bank={len(rows)} passed={len(passed)} queue={len(queue)}")
    print(dict(Counter({name: len(sel) for name, sel in slices.items()})))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
