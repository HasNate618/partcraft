"""Turning a repair into a preference pair: the answer that failed, and the answer that passed.

A repair is a case where the harness named a defect and the teacher's next attempt fixed it. That is
two programs and the complaint that separates them, judged by a deterministic kernel or slicer
rather than by a person or another model. That is exactly what a preference pair needs, and it is
already a by-product of curation.

Kept separate from `sft.py` on purpose. SFT teaches the printable answer; a pair teaches the
*difference*, and the rejected half is a program we would never train on directly. An unprintable
answer that was also geometrically correct is still useful here, because the pair is about which of
two programs the harness preferred, not about whether either may be imitated.

Every pair carries the reason it exists: the check that failed, so a reader can rank pairs by how
mechanical the judgement was. A slicer's verdict is a fact about the parts; a dimension mismatch is
a fact about the request. Both are evidence, and neither is an opinion.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from partcraft.request_report import ATTEMPTS_FILE, INDEX_FILE

# Verdict kinds, in the order a reader should trust them. The kernel and the slicer measure the
# artefact; a dimension check measures it against the request; a shape check measures it against
# what the object is supposed to be.
JUDGEMENT_KINDS = ("execution", "print", "dimension", "archetype")


@dataclass(frozen=True)
class Pair:
    """One rejected program, the complaint about it, and the program that survived."""

    case_id: str
    turn: int
    rejected: str
    feedback: dict
    chosen: str
    kinds: tuple[str, ...] = ()
    tier: int | None = None

    def to_dict(self) -> dict:
        return {
            "case_id": self.case_id,
            "turn": self.turn,
            "rejected": self.rejected,
            "feedback": self.feedback,
            "chosen": self.chosen,
            "kinds": list(self.kinds),
            "tier": self.tier,
        }


def _load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    records = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return records


def _passed(record: dict) -> bool:
    """Whether this attempt is an answer the harness accepted."""
    if record.get("error") is not None:
        return False
    execution = record.get("execution") or {}
    if not execution.get("ok"):
        return False
    if (record.get("spec_check") or {}).get("status") == "fail":
        return False
    if any(check.get("status") == "fail" for check in (record.get("prompt_checks") or ())):
        return False
    if any(check.get("status") == "fail" for check in (record.get("archetype_checks") or ())):
        return False
    return True


def kinds_for(feedback: dict | None, rejected: dict) -> tuple[str, ...]:
    """What judged the rejected program, most mechanical first."""
    kinds: list[str] = []
    if rejected.get("error") is not None or not (rejected.get("execution") or {}).get("ok"):
        kinds.append("execution")
    if (rejected.get("print_verdict") or {}).get("print_ready") is False:
        kinds.append("print")
    if (rejected.get("spec_check") or {}).get("status") == "fail" or any(
        check.get("status") == "fail" for check in (rejected.get("prompt_checks") or ())
    ):
        kinds.append("dimension")
    if any(check.get("status") == "fail" for check in (rejected.get("archetype_checks") or ())):
        kinds.append("archetype")
    kind = (feedback or {}).get("kind")
    if kind and kind not in kinds:
        kinds.append(str(kind))
    return tuple(kinds)


def pairs_for(case_id: str, attempts: list[dict], *, tier: int | None = None) -> list[Pair]:
    """Every adjacent (failed, then passed) attempt in one case's transcript.

    Adjacent rather than exhaustive: attempt N answered the complaint about attempt N-1, so pairing
    across a longer gap would claim a causality the transcript does not show.
    """
    found: list[Pair] = []
    for position in range(1, len(attempts)):
        previous, current = attempts[position - 1], attempts[position]
        if previous.get("turn") != current.get("turn"):
            continue
        rejected = previous.get("program")
        chosen = current.get("program")
        if not rejected or not chosen:
            continue
        feedback = current.get("feedback")
        # The presence of a complaint is the evidence that the previous answer was rejected, and it
        # is the only evidence that covers every reason: a print failure passes every other check.
        # A truncation retry is excluded because the cut-off attempt says nothing about the answer.
        if not isinstance(feedback, dict) or feedback.get("kind") == "truncated":
            continue
        if not _passed(current):
            continue
        found.append(
            Pair(
                case_id=case_id,
                turn=int(current.get("turn") or 1),
                rejected=rejected,
                feedback=current.get("feedback") or {},
                chosen=chosen,
                kinds=kinds_for(current.get("feedback"), previous),
                tier=tier,
            )
        )
    return found


def collect(results_dir: Path, *, tiers: dict[str, int] | None = None) -> list[Pair]:
    """Walk a curation root and return every pair it contains."""
    tiers = tiers or {}
    pairs: list[Pair] = []
    runs = Path(results_dir) / "runs"
    if not runs.is_dir():
        return pairs
    for case_dir in sorted(runs.iterdir()):
        attempts = _load(case_dir / ATTEMPTS_FILE)
        if attempts:
            pairs.extend(
                pairs_for(case_dir.name, attempts, tier=tiers.get(case_dir.name))
            )
    return pairs


def write_pairs(path: Path, pairs: list[Pair]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(pair.to_dict(), sort_keys=True) + "\n" for pair in pairs),
        encoding="utf-8",
    )


def tally(pairs: list[Pair]) -> dict[str, int]:
    """How many pairs each kind of judgement produced, so the mix is visible."""
    counts: dict[str, int] = {}
    for pair in pairs:
        for kind in pair.kinds:
            counts[kind] = counts.get(kind, 0) + 1
    return dict(sorted(counts.items()))


def harness_verdict(path: Path) -> dict | None:
    """The case index, for callers that want the case-level verdict beside the pairs."""
    index = Path(path) / INDEX_FILE
    if not index.exists():
        return None
    try:
        return json.loads(index.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


__all__ = [
    "JUDGEMENT_KINDS",
    "Pair",
    "collect",
    "harness_verdict",
    "kinds_for",
    "pairs_for",
    "tally",
    "write_pairs",
]
