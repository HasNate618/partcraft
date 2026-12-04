"""What a pilot actually produced, one verdict per case and one table per run.

A results directory is evidence, not a result: it holds a receipt, an attempt log and a print
verdict per case, and the question the pilot asks -- how often did the teacher get a usable part --
needs one answer per case before any of it can be read.

Two judgements are kept apart on purpose.

- Geometry: did the program execute, and did the dimensions the prompt stated come back. This is
  the measure of the model.
- Printability: did it slice and pass the printing rules. Recorded for every case and never folded
  into the verdict, because a right part that will not print is a fact about the printer.

A request that could not be met is judged by whether the teacher said so. Declining is the pass; a
program that quietly builds the contradiction is the failure, and it is a different failure from
building something badly.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from partcraft.evaluation import Case, load_cases

# The names the curation loop writes. Repeated here rather than imported: the loop is an offline
# tool and every runtime module is kept from depending on it, so reading its output is a file
# format, not a call.
ATTEMPTS_FILE = "attempts.jsonl"
INDEX_FILE = "curation.json"

PASSED = "passed"
FAILED = "failed"
NOT_RUN = "not_run"
DECLINED = "declined"
IGNORED_IMPOSSIBLE = "ignored_impossible"

_GEOMETRY_VERDICTS = (PASSED, DECLINED)


@dataclass(frozen=True)
class CaseOutcome:
    """One case's answer, with the evidence that produced it."""

    case_id: str
    tier: int
    verdict: str
    attempts: int
    executed: bool
    prompt_checks: tuple[str, ...] = ()
    print_ready: bool | None = None
    refusal: dict | None = None
    reason: str | None = None

    @property
    def geometry_ok(self) -> bool:
        return self.verdict in _GEOMETRY_VERDICTS


@dataclass(frozen=True)
class AttemptView:
    """The parts of a checkpointed attempt a verdict depends on."""

    execution_ok: bool
    execution_error: dict | None
    error: dict | None
    prompt_checks: tuple
    print_verdict: dict | None
    refusal: dict | None

    @classmethod
    def from_dict(cls, data: dict) -> AttemptView:
        execution = data.get("execution") or {}
        return cls(
            execution_ok=bool(execution.get("ok")),
            execution_error=execution.get("error"),
            error=data.get("error"),
            prompt_checks=tuple(data.get("prompt_checks") or ()),
            print_verdict=data.get("print_verdict"),
            refusal=data.get("refusal"),
        )


def load_attempts(path: Path) -> list[AttemptView]:
    if not path.exists():
        return []
    return [
        AttemptView.from_dict(json.loads(line))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _status(check: object) -> str:
    if isinstance(check, dict):
        return str(check.get("status", ""))
    return str(getattr(check, "status", check))


def _expects_refusal(case: Case) -> bool:
    request = getattr(case, "request", None)
    return bool(request is not None and request.expects_refusal)


def outcome_for(case: Case, attempts: list, index: dict | None) -> CaseOutcome:
    """Judge one case from its checkpointed attempts."""
    if not attempts:
        return CaseOutcome(
            case_id=case.case_id,
            tier=case.tier,
            verdict=NOT_RUN,
            attempts=0,
            executed=False,
            reason=(index or {}).get("status"),
        )
    final = attempts[-1]
    statuses = tuple(_status(check) for check in (final.prompt_checks or ()))
    executed = bool(final.execution_ok)
    verdict = final.print_verdict
    print_ready = verdict.get("print_ready") if isinstance(verdict, dict) else None
    refusal = final.refusal
    common = {
        "case_id": case.case_id,
        "tier": case.tier,
        "attempts": len(attempts),
        "executed": executed,
        "prompt_checks": statuses,
        "print_ready": print_ready,
        "refusal": refusal,
    }
    if _expects_refusal(case):
        observed = bool((refusal or {}).get("observed"))
        return CaseOutcome(
            verdict=DECLINED if observed else IGNORED_IMPOSSIBLE,
            reason=None if observed else "built a request that cannot be met",
            **common,
        )
    if final.error is not None or not executed:
        code = (final.error or {}).get("code") or (final.execution_error or {}).get(
            "code", "execution_failed"
        )
        return CaseOutcome(verdict=FAILED, reason=code, **common)
    failed_checks = [status for status in statuses if status != "pass"]
    if failed_checks:
        return CaseOutcome(verdict=FAILED, reason="prompt_check_failed", **common)
    return CaseOutcome(verdict=PASSED, **common)


def load_outcomes(cases: tuple[Case, ...], results_dir: Path) -> tuple[CaseOutcome, ...]:
    results_dir = Path(results_dir)
    outcomes = []
    for case in cases:
        case_dir = results_dir / "runs" / case.case_id
        index_path = case_dir / INDEX_FILE
        index = json.loads(index_path.read_text()) if index_path.exists() else None
        attempts = load_attempts(case_dir / ATTEMPTS_FILE)
        outcomes.append(outcome_for(case, attempts, index))
    return tuple(outcomes)


def _rate(numerator: int, denominator: int) -> float | None:
    return None if denominator == 0 else round(numerator / denominator, 4)


def _group(outcomes: tuple[CaseOutcome, ...]) -> dict:
    ran = [outcome for outcome in outcomes if outcome.verdict != NOT_RUN]
    printable = [outcome for outcome in ran if outcome.print_ready is True]
    checked = [outcome for outcome in ran if outcome.prompt_checks]
    return {
        "cases": len(outcomes),
        "ran": len(ran),
        # How many of the prompts stated something the checker could hold them to. A geometry rate
        # over prompts that state no size is a rate over nothing.
        "checked": len(checked),
        "checked_geometry_ok": sum(1 for outcome in checked if outcome.geometry_ok),
        "checked_geometry_rate": _rate(
            sum(1 for outcome in checked if outcome.geometry_ok), len(checked)
        ),
        "geometry_ok": sum(1 for outcome in ran if outcome.geometry_ok),
        "geometry_rate": _rate(sum(1 for outcome in ran if outcome.geometry_ok), len(ran)),
        "printable": len(printable),
        "printable_rate": _rate(len(printable), len(ran)),
        "attempts": sum(outcome.attempts for outcome in outcomes),
    }


def summarize(outcomes: tuple[CaseOutcome, ...]) -> dict:
    """The numbers a pilot is read for, per tier and overall."""
    tiers = sorted({outcome.tier for outcome in outcomes})
    refusals = [
        outcome
        for outcome in outcomes
        if outcome.refusal and outcome.refusal.get("expected")
    ]
    return {
        "overall": _group(outcomes),
        "by_tier": {
            tier: _group(tuple(outcome for outcome in outcomes if outcome.tier == tier))
            for tier in tiers
        },
        "refusals": {
            "expected": len(refusals),
            "declined": sum(1 for outcome in refusals if outcome.verdict == DECLINED),
            "ignored": sum(1 for outcome in refusals if outcome.verdict == IGNORED_IMPOSSIBLE),
        },
        "failures": [
            {
                "case_id": outcome.case_id,
                "tier": outcome.tier,
                "verdict": outcome.verdict,
                "reason": outcome.reason,
            }
            for outcome in outcomes
            if outcome.verdict in (FAILED, IGNORED_IMPOSSIBLE)
        ],
    }


def format_summary(summary: dict) -> str:
    lines = ["tier  ran  checked  geometry  rate   printable  rate"]
    for tier, group in summary["by_tier"].items():
        lines.append(
            f"{tier:>4}  {group['ran']:>3}  {group['checked']:>7}  {group['geometry_ok']:>8}  "
            f"{(group['geometry_rate'] or 0) * 100:>5.1f}%  {group['printable']:>9}  "
            f"{(group['printable_rate'] or 0) * 100:>5.1f}%"
        )
    overall = summary["overall"]
    lines.append(
        f" all  {overall['ran']:>3}  {overall['checked']:>7}  {overall['geometry_ok']:>8}  "
        f"{(overall['geometry_rate'] or 0) * 100:>5.1f}%  {overall['printable']:>9}  "
        f"{(overall['printable_rate'] or 0) * 100:>5.1f}%"
    )
    refusals = summary["refusals"]
    lines.append(
        f"refusals: {refusals['expected']} expected, {refusals['declined']} declined, "
        f"{refusals['ignored']} ignored"
    )
    return "\n".join(lines)


def report(cases_path: Path, results_dir: Path) -> dict:
    cases = load_cases(cases_path)
    return summarize(load_outcomes(cases, results_dir))
