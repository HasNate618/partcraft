"""Compare two model arms on the frozen eval bank, with the statistics a claim needs.

Two rates and a delta are not a result: with 235 cases, a three-point difference is well inside the
noise. So every comparison here reports the paired outcome counts, an exact McNemar test over the
cases where the arms disagreed, and a bootstrap interval on the difference. All of it is plain
Python -- a binomial sum and a resampler -- so the numbers can be reproduced without installing a
statistics stack.

The other half of an honest table is the denominator. Only some cases can be scored by a
``PartSpec`` assertion; the open-ended and sampled requests carry their own prompt checks, and a
case with neither is not a failure, it is an absence. Treating an unavailable metric as ``False``
silently shrinks a rate to "passed the assertions divided by every case in the bank", which is how a
77% spec-pass rate gets published as 20%.
"""

from __future__ import annotations

import json
import random
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from partcraft.evaluation import load_pilot_records


@dataclass(frozen=True)
class CaseVerdict:
    """One arm's outcome on one case; optional booleans so pairing invents no failures."""

    case_id: str
    tier: int
    exec_ok: bool
    spec_pass: bool | None = None
    checks_pass: bool | None = None
    print_ready: bool | None = None

    @property
    def geometry_pass(self) -> bool | None:
        """The best verdict this case admits: its own assertions, else its prompt checks."""
        if self.spec_pass is not None:
            return self.spec_pass
        return self.checks_pass


METRICS = ("exec_ok", "geometry_pass", "print_ready")

# End-to-end metrics count a case that could not be scored as a failure, because the product either
# produces a correct part or it does not. Conditional metrics measure quality *among* the programs
# that ran. Reporting only the conditional pair let a +52.8-point gain in execution appear as "+27
# points of geometry on eleven cases"; reporting only the end-to-end pair hides *why* a model fails.
# Both belong in the table, labelled, with their own n.
END_TO_END = {
    "e2e_geometry_pass": "geometry_pass",
    "e2e_print_ready": "print_ready",
}


def _as_optional_bool(value: object) -> bool | None:
    return value if isinstance(value, bool) else None


def _checks_pass(attempt: dict | None) -> bool | None:
    """Whether every prompt check on the attempt passed, or ``None`` when there were none."""
    if not attempt:
        return None
    checks = attempt.get("prompt_checks") or []
    statuses = [check.get("status") for check in checks if isinstance(check, dict)]
    if not statuses:
        return None
    return all(status == "pass" for status in statuses)


def _read_last_attempt(case_dir: Path) -> dict | None:
    path = case_dir / "attempts.jsonl"
    if not path.is_file():
        return None
    last = None
    for line in path.read_text().splitlines():
        if line.strip():
            last = json.loads(line)
    return last


def _refusal_met(record: dict) -> bool:
    """Whether the request was impossible and the model said so, which is the right answer.

    The refusal is recorded per attempt, on every attempt of an impossible case, so a correct
    refusal looks exactly like a contract violation to a scorer that only reads ``exec``. Both the
    top-level and the nested shape are read: curation writes it into ``attempts[]``.
    """
    candidates = [record.get("refusal")]
    candidates.extend(
        attempt.get("refusal")
        for attempt in record.get("attempts") or ()
        if isinstance(attempt, dict)
    )
    for refusal in candidates:
        if isinstance(refusal, dict) and refusal.get("expected") and refusal.get("observed"):
            return True
    return False


def verdicts_for(results_dir: Path, cases: Sequence) -> dict[str, CaseVerdict]:
    records = load_pilot_records(results_dir, cases)
    verdicts: dict[str, CaseVerdict] = {}
    for record in records:
        case_dir = Path(results_dir) / "runs" / record["case_id"]
        verdicts[record["case_id"]] = CaseVerdict(
            case_id=record["case_id"],
            tier=int(record.get("tier") or 0),
            exec_ok=record.get("exec") is True or _refusal_met(record),
            spec_pass=_as_optional_bool(record.get("final_spec_pass")),
            checks_pass=_checks_pass(_read_last_attempt(case_dir)),
            print_ready=_as_optional_bool(record.get("print_ready")),
        )
    return verdicts


def repair_effect(results_dir: Path, cases: Sequence) -> dict[str, int]:
    """How often a repair turn fixed a failure, measured inside one arm.

    This exists because a cross-arm comparison of a single-shot arm against a repair arm is
    contaminated: two runs of the same model on the same server differ on a few percent of cases
    purely from batch composition, and at 235 cases that noise is worth more than a weak effect.

    Measured within the arm instead: of the cases whose *first* attempt failed, how many did a later
    attempt fix? That is immune to the noise, because both numbers come from the same requests.
    """
    first_failures = 0
    repaired = 0
    first_successes = 0
    for case in cases:
        attempts_path = Path(results_dir) / "runs" / case.case_id / "attempts.jsonl"
        if not attempts_path.is_file():
            continue
        rows = [
            json.loads(line) for line in attempts_path.read_text().splitlines() if line.strip()
        ]
        if not rows:
            continue
        ok = [bool((row.get("execution") or {}).get("ok")) for row in rows]
        if ok[0]:
            first_successes += 1
        else:
            first_failures += 1
            repaired += int(any(ok[1:]))
    rate_fixed = repaired / first_failures if first_failures else None
    return {
        "first_attempt_successes": first_successes,
        "first_attempt_failures": first_failures,
        "repaired": repaired,
        "repair_rate": rate_fixed,
    }


def failure_breakdown(results_dir: Path, cases: Sequence) -> dict[tuple[str, str], int]:
    """Why each failed case failed, split by the stage that caught it.

    A bare "contract_violation" count is misleading: the same code covers "your answer had no code
    block" and "your program called CadQuery with an argument that does not exist". Those are
    different failures with different fixes, and the stage says which one it was.
    """
    counts: dict[tuple[str, str], int] = {}
    for case in cases:
        attempts_path = Path(results_dir) / "runs" / case.case_id / "attempts.jsonl"
        if not attempts_path.is_file():
            continue
        last = None
        for line in attempts_path.read_text().splitlines():
            if line.strip():
                last = json.loads(line)
        if not last:
            continue
        error = (last.get("execution") or {}).get("error") or {}
        if not error:
            continue
        key = (str(error.get("code") or "unknown"), str(error.get("stage") or "unknown"))
        counts[key] = counts.get(key, 0) + 1
    return counts


def available(verdicts: dict[str, CaseVerdict], field_name: str) -> dict[str, CaseVerdict]:
    """The cases where this metric means something on this arm."""
    return {
        case_id: verdict
        for case_id, verdict in verdicts.items()
        if getattr(verdict, field_name) is not None
    }


def rate(verdicts: dict[str, CaseVerdict], field_name: str) -> float | None:
    """Pass rate over the cases that could be scored, or ``None`` when none could."""
    scored = available(verdicts, field_name)
    if not scored:
        return None
    return sum(1 for verdict in scored.values() if getattr(verdict, field_name)) / len(scored)


def by_tier(verdicts: dict[str, CaseVerdict], field_name: str) -> dict[int, float]:
    tiers: dict[int, dict[str, CaseVerdict]] = {}
    for verdict in verdicts.values():
        tiers.setdefault(verdict.tier, {})[verdict.case_id] = verdict
    rates = {}
    for tier, members in sorted(tiers.items()):
        tier_rate = rate(members, field_name)
        if tier_rate is not None:
            rates[tier] = tier_rate
    return rates


def mcnemar_p(wins: int, losses: int) -> float:
    """Exact two-sided McNemar on the discordant pairs, by binomial sum.

    The test only looks at cases where the arms disagreed: agreement carries no evidence about which
    arm is better, which is why counting all cases would overstate the significance.
    """
    discordant = wins + losses
    if discordant == 0:
        return 1.0
    extreme = max(wins, losses)
    tail = sum(_choose(discordant, k) for k in range(extreme, discordant + 1)) / (2**discordant)
    return min(1.0, 2 * tail)


def _choose(n: int, k: int) -> int:
    result = 1
    for index in range(k):
        result = result * (n - index) // (index + 1)
    return result


def bootstrap_delta(
    a: dict[str, CaseVerdict],
    b: dict[str, CaseVerdict],
    field_name: str,
    *,
    samples: int = 10_000,
    seed: int = 20261206,
) -> tuple[float, float] | None:
    """95% interval on (b - a), resampling the paired cases that both arms could score."""
    shared = sorted(set(available(a, field_name)) & set(available(b, field_name)))
    if not shared:
        return None
    generator = random_generator(seed)
    deltas = []
    for _ in range(samples):
        draw = [generator.choice(shared) for _ in shared]
        b_rate = sum(getattr(b[i], field_name) for i in draw) / len(draw)
        a_rate = sum(getattr(a[i], field_name) for i in draw) / len(draw)
        deltas.append(b_rate - a_rate)
    deltas.sort()
    return (deltas[int(0.025 * samples)], deltas[int(0.975 * samples)])


def _bootstrap_proportions(left: Sequence[bool], right: Sequence[bool]) -> tuple[float, float]:
    """Bootstrap the difference of two paired proportions over cases."""
    if not left:
        return (0.0, 0.0)
    generator = random_generator(20261206)
    deltas = []
    pairs = list(zip(left, right, strict=True))
    for _ in range(10_000):
        sample = [pairs[generator.randrange(len(pairs))] for _ in range(len(pairs))]
        deltas.append(
            sum(int(pair[1]) for pair in sample) / len(sample)
            - sum(int(pair[0]) for pair in sample) / len(sample)
        )
    deltas.sort()
    low = deltas[int(0.025 * len(deltas))]
    high = deltas[min(int(0.975 * len(deltas)), len(deltas) - 1)]
    return (low, high)


def random_generator(seed: int) -> random.Random:
    return random.Random(seed)


@dataclass
class Comparison:
    baseline: str
    candidate: str
    per_metric: dict[str, dict] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "baseline": self.baseline,
            "candidate": self.candidate,
            "metrics": self.per_metric,
        }


def end_to_end(verdicts: dict[str, CaseVerdict], field_name: str) -> tuple[int, int, int]:
    """(passed, scored, unscored) for one end-to-end metric.

    One definition, used by both the summary table and the paired statistics. Two definitions is
    how the same benchmark reported 34.0% in a table and 37.7% in the comparison underneath it.
    """
    scored = _end_to_end(verdicts, field_name)
    passed = sum(1 for value in scored.values() if value is True)
    available = sum(1 for value in scored.values() if value is not None)
    return passed, available, len(scored) - available


def _end_to_end(
    verdicts: dict[str, CaseVerdict], field_name: str
) -> dict[str, bool | None]:
    """Whether the product produced a correct part, with absence kept distinct from failure.

    A program that never ran cannot have produced a correct or printable part, so it is a failure.
    A program that ran on a case with nothing to check it against is a different thing: the case
    carries no assertions and no prompt checks, so there is no fact of the matter. Counting those
    as failures put a ceiling of 79% on a bank that 44 of whose 235 cases cannot score geometry at
    all, and the ceiling was read as model weakness.
    """
    scored: dict[str, bool | None] = {}
    for case_id, verdict in verdicts.items():
        value = getattr(verdict, field_name)
        if value is not None:
            scored[case_id] = bool(value)
        elif verdict.exec_ok:
            scored[case_id] = None
        else:
            scored[case_id] = False
    return scored


def compare(
    a: dict[str, CaseVerdict], b: dict[str, CaseVerdict], *, a_name: str, b_name: str
) -> Comparison:
    comparison = Comparison(baseline=a_name, candidate=b_name)
    e2e_a = {name: _end_to_end(a, field_name) for name, field_name in END_TO_END.items()}
    e2e_b = {name: _end_to_end(b, field_name) for name, field_name in END_TO_END.items()}
    for metric in METRICS:
        shared = sorted(set(available(a, metric)) & set(available(b, metric)))
        baseline_rate = rate({case: a[case] for case in shared}, metric)
        candidate_rate = rate({case: b[case] for case in shared}, metric)
        if baseline_rate is None or candidate_rate is None:
            continue
        wins = sum(
            1 for case in shared if getattr(b[case], metric) and not getattr(a[case], metric)
        )
        losses = sum(
            1 for case in shared if getattr(a[case], metric) and not getattr(b[case], metric)
        )
        comparison.per_metric[metric] = {
            "baseline_rate": baseline_rate,
            "candidate_rate": candidate_rate,
            "wins": wins,
            "losses": losses,
            "ties": len(shared) - wins - losses,
            "delta": candidate_rate - baseline_rate,
            "delta_ci95": bootstrap_delta(a, b, metric),
            "mcnemar_p": mcnemar_p(wins, losses),
            "n": len(shared),
            "kind": "conditional",
        }
    for metric in END_TO_END:
        shared = sorted(
            case
            for case in set(e2e_a[metric]) & set(e2e_b[metric])
            if e2e_a[metric][case] is not None and e2e_b[metric][case] is not None
        )
        if not shared:
            continue
        left = sum(e2e_a[metric][case] for case in shared) / len(shared)
        right = sum(e2e_b[metric][case] for case in shared) / len(shared)
        wins = sum(1 for c in shared if e2e_b[metric][c] and not e2e_a[metric][c])
        losses = sum(1 for c in shared if e2e_a[metric][c] and not e2e_b[metric][c])
        comparison.per_metric[metric] = {
            "baseline_rate": left,
            "candidate_rate": right,
            "wins": wins,
            "losses": losses,
            "ties": len(shared) - wins - losses,
            "delta": right - left,
            "delta_ci95": _bootstrap_proportions(
                [e2e_a[metric][c] for c in shared], [e2e_b[metric][c] for c in shared]
            ),
            "mcnemar_p": mcnemar_p(wins, losses),
            "n": len(shared),
            "unscored": sum(
                1
                for case in set(e2e_a[metric]) & set(e2e_b[metric])
                if e2e_a[metric][case] is None or e2e_b[metric][case] is None
            ),
            "kind": "end-to-end",
        }
    return comparison


def write_markdown(comparisons: Sequence[Comparison], path: Path) -> Path:
    lines = ["# Arm comparison", ""]
    for comparison in comparisons:
        lines.append(f"## {comparison.candidate} vs {comparison.baseline}")
        lines.append("")
        lines.append(
            "| metric | kind | baseline | candidate | delta | 95% CI | wins | losses "
            "| McNemar p | n |"
        )
        lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
        for metric, values in comparison.per_metric.items():
            interval = values["delta_ci95"]
            shown = f"[{interval[0]:+.1%}, {interval[1]:+.1%}]" if interval else "n/a"
            lines.append(
                f"| {metric} | {values.get('kind', 'conditional')} "
                f"| {values['baseline_rate']:.1%} | {values['candidate_rate']:.1%} | "
                f"{values['delta']:+.1%} | {shown} | {values['wins']} | "
                f"{values['losses']} | {values['mcnemar_p']:.4f} | {values['n']} |"
            )
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    return path


def write_json(comparisons: Sequence[Comparison], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps([comparison.to_dict() for comparison in comparisons], indent=2) + "\n"
    )
    return path
