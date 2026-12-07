"""Extract the prompts the preference pairs answer, so DPO needs nothing else.

The preference file names case ids; the requests themselves live in the corpus manifest, which is
7.6 MB of transcripts, attempts and measurements. DPO needs four fields from 165 of those records.
Shipping the manifest to a rented box to read four fields is 7.6 MB of transfer for 100 kB of
content, so this writes exactly the rows the trainer reads.

The output keeps the manifest's key names (`prompt`, `followup`, `history_program`) so the builder
needs one code path rather than two.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

FIELDS = ("case_id", "prompt", "followup", "history_program")


def extract(pairs_path: Path, manifests_path: Path, out_path: Path) -> dict[str, int]:
    wanted = {
        json.loads(line)["case_id"]
        for line in Path(pairs_path).read_text().splitlines()
        if line.strip()
    }
    kept: dict[str, dict] = {}
    for line in Path(manifests_path).read_text().splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        case_id = record.get("case_id")
        if case_id in wanted and case_id not in kept:
            kept[case_id] = {field: record.get(field) for field in FIELDS}
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w") as sink:
        for case_id in sorted(kept):
            sink.write(json.dumps(kept[case_id]) + "\n")
    return {"pairs": len(wanted), "prompts": len(kept), "missing": len(wanted - set(kept))}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs", type=Path, default=Path("data/sft/corpus-pairs-rejudged.jsonl"))
    parser.add_argument(
        "--manifests", type=Path, default=Path("data/manifests/corpus-vault.jsonl")
    )
    parser.add_argument("--out", type=Path, default=Path("data/sft/pair-prompts.jsonl"))
    arguments = parser.parse_args(argv)
    print(extract(arguments.pairs, arguments.manifests, arguments.out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
