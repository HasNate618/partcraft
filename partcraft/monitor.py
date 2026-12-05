"""Watch a curation run while it is still running, and say when it has started going wrong.

A sweep on a per-hour deployment is bought in wall-clock, so the two questions that decide whether
to keep paying are "is it still producing what it produced an hour ago" and "how many hours are
left". Both are answerable from what the loop has already checkpointed, without touching the sweep
itself: this module only reads `curation.json` and `attempts.jsonl`.

Verdicts come from `request_report.load_outcomes` so a live snapshot cannot disagree with the report
printed at the end. Everything else — truncation, execution errors, tokens, wall clock — is read
from the attempt records, which is the only place it exists.

Deliberately advisory. A halt file checked by the sweep would stop a run on a rolling window of
twenty cases, and the last time this project trusted a metric over a small sample it deleted the
behaviour it was measuring.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from partcraft.evaluation import Case
from partcraft.request_report import (
    ATTEMPTS_FILE,
    NOT_RUN,
    AttemptView,
    load_outcomes,
)

# A drift warning needs enough cases that the window is not one bad case. Fifteen is low enough to
# fire inside the first quarter of an hour of billing.
# The loop checkpoints each case under `<results-dir>/runs/<case-id>`, which request_report already
# assumes when it reads verdicts back.
RUNS = "runs"

DRIFT_WINDOW = 20
DRIFT_MINIMUM = 10
# Relative drop that is worth printing. Below this the run is noisy, not adrift.
DRIFT_MARGIN = 0.25


@dataclass(frozen=True)
class Snapshot:
    """What a run looks like from the outside, mid-flight."""

    total: int
    done: int
    attempts: int
    judged: int
    geometry_rate: float | None
    printable_rate: float | None
    truncation_rate: float | None
    execution_error_rate: float | None
    decline_expected: int
    decline_observed: int
    output_tokens: int
    wall_seconds: float | None
    by_tier: dict[int, tuple[int, int]] = field(default_factory=dict)
    opening_geometry_rate: float | None = None
    recent_geometry_rate: float | None = None

    @property
    def remaining(self) -> int:
        return max(0, self.total - self.done)

    def cases_per_hour(self) -> float | None:
        if not self.wall_seconds or self.done == 0:
            return None
        return self.done / (self.wall_seconds / 3600.0)

    def hours_remaining(self) -> float | None:
        rate = self.cases_per_hour()
        if not rate:
            return None
        return self.remaining / rate

    def output_tokens_per_second(self) -> float | None:
        if not self.wall_seconds:
            return None
        return self.output_tokens / self.wall_seconds


def _rate(numerator: int, denominator: int) -> float | None:
    return None if denominator == 0 else numerator / denominator


def _attempts(case_dir: Path) -> list[dict]:
    path = case_dir / ATTEMPTS_FILE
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


def _created_at(record: dict) -> datetime | None:
    value = record.get("created_at")
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def snapshot(cases: tuple[Case, ...], results_dir: Path) -> Snapshot:
    """Read a run in progress. Any case still writing its index is simply not counted yet."""
    outcomes = load_outcomes(cases, results_dir)
    done = [outcome for outcome in outcomes if outcome.verdict != NOT_RUN]
    judged = [outcome for outcome in done if outcome.geometry_ok]
    printable = [outcome for outcome in done if outcome.print_ready is True]

    records: list[dict] = []
    for case in cases:
        case_dir = Path(results_dir) / RUNS / case.case_id
        if case_dir.is_dir():
            records.extend(_attempts(case_dir))

    views = [AttemptView.from_dict(record) for record in records]
    truncated = sum(1 for record in records if record.get("finish_reason") == "length")
    failed = sum(1 for view in views if not view.execution_ok and view.execution_error)
    expected = sum(1 for outcome in done if (outcome.refusal or {}).get("expected"))
    observed = sum(
        1
        for outcome in done
        if (outcome.refusal or {}).get("expected") and (outcome.refusal or {}).get("observed")
    )
    tokens = sum(
        int((record.get("usage") or {}).get("completion_tokens") or 0) for record in records
    )
    stamps = [stamp for stamp in (_created_at(record) for record in records) if stamp is not None]
    wall = (max(stamps) - min(stamps)).total_seconds() if len(stamps) >= 2 else None

    by_tier: dict[int, list[int]] = {}
    for outcome in done:
        bucket = by_tier.setdefault(outcome.tier, [0, 0])
        bucket[0] += 1
        bucket[1] += 1 if outcome.geometry_ok else 0

    return Snapshot(
        total=len(cases),
        done=len(done),
        attempts=len(records),
        judged=len(judged),
        geometry_rate=_rate(len(judged), len(done)),
        printable_rate=_rate(len(printable), len(done)),
        truncation_rate=_rate(truncated, len(records)),
        execution_error_rate=_rate(failed, len(records)),
        decline_expected=expected,
        decline_observed=observed,
        output_tokens=tokens,
        wall_seconds=wall,
        by_tier={tier: (counts[0], counts[1]) for tier, counts in by_tier.items()},
        **drift(cases, results_dir, done),
    )


def drift(
    cases: tuple[Case, ...], results_dir: Path, done: list | None = None
) -> dict[str, float | None]:
    """Compare the run's opening cases against its most recent ones, on geometry alone.

    Geometry is the metric that moves when a deployment degrades or a different model answers:
    printability is the printer's opinion and truncation is the budget's. Reported as a pair rather
    than a verdict — the caller decides whether a drop is noise.
    """
    if done is None:
        done = [o for o in load_outcomes(cases, results_dir) if o.verdict != NOT_RUN]
    order = {case.case_id: position for position, case in enumerate(cases)}
    ordered = sorted(done, key=lambda outcome: order.get(outcome.case_id, 0))
    if len(ordered) < DRIFT_MINIMUM + DRIFT_WINDOW:
        return {"opening_geometry_rate": None, "recent_geometry_rate": None}
    opening = ordered[:DRIFT_WINDOW]
    recent = ordered[-DRIFT_WINDOW:]
    return {
        "opening_geometry_rate": _rate(sum(1 for o in opening if o.geometry_ok), len(opening)),
        "recent_geometry_rate": _rate(sum(1 for o in recent if o.geometry_ok), len(recent)),
    }


def drift_warning(state: Snapshot) -> str | None:
    """The sentence that says a run has moved, or nothing when it has not."""
    opening = state.opening_geometry_rate
    recent = state.recent_geometry_rate
    if opening is None or recent is None:
        return None
    if opening == 0:
        return None
    drop = (opening - recent) / opening
    if drop >= DRIFT_MARGIN:
        return (
            f"geometry fell from {opening:.0%} over the opening {DRIFT_WINDOW} cases "
            f"to {recent:.0%} over the last {DRIFT_WINDOW} ({drop:.0%} down)"
        )
    return None


def format_snapshot(state: Snapshot, *, hourly_cost: float | None = None) -> str:
    lines: list[str] = []
    hours = state.hours_remaining()
    throughput = state.cases_per_hour()
    head = f"[{state.done:>5}/{state.total} done] {state.attempts} attempts"
    if throughput is not None:
        head += f"  {throughput:.1f} cases/h"
    if hours is not None:
        head += f"  eta {hours:.1f} h"
    lines.append(head)

    bill = ""
    if hours is not None and hourly_cost is not None:
        spent = (state.wall_seconds or 0) / 3600 * hourly_cost
        bill = f"  bill so far ${spent:.2f}  projected ${spent + hours * hourly_cost:.2f}"
    if state.output_tokens:
        rate = state.output_tokens_per_second()
        tokens = f"  {state.output_tokens / 1000:.0f}k out"
        if rate is not None:
            tokens += f" ({rate:.0f} tok/s)"
        lines.append(tokens + bill)
    elif bill:
        lines.append(bill.strip())

    lines.append(
        "  "
        + "  ".join(
            part
            for part in (
                _percent("geometry", state.geometry_rate, state.done),
                _percent("printable", state.printable_rate, state.done),
                _percent("truncated", state.truncation_rate, state.attempts),
                _percent("exec errors", state.execution_error_rate, state.attempts),
                _declines(state),
            )
            if part
        )
    )
    if state.by_tier:
        tiers = "  ".join(
            f"t{tier} {passed}/{count}" for tier, (count, passed) in sorted(state.by_tier.items())
        )
        lines.append(f"  {tiers}")

    warning = drift_warning(state)
    if warning:
        lines.append(f"  DRIFT: {warning}")
    return "\n".join(lines)


def _percent(name: str, value: float | None, denominator: int) -> str:
    if value is None:
        return ""
    return f"{name} {value:.0%} of {denominator}"


def _declines(state: Snapshot) -> str:
    if not state.decline_expected:
        return ""
    return f"declines {state.decline_observed}/{state.decline_expected}"
