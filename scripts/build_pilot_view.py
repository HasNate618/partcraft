"""One card per curated case: what was asked, what came back, how it was judged.

    uv run python scripts/build_pilot_view.py --cases data/cases/pilot.jsonl \
        --results-dir results/pilot-22-rerun --out results/pilot-22-rerun/view.html

The dataset viewer shows every attempt of every experiment, which is right for auditing a run and
wrong for reading one: a pilot's question is one verdict per case, next to the words that produced
it and the picture of what came out.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from collections.abc import Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_dataset_view import _inline_svg  # noqa: E402 - sibling script, not a package import

from partcraft.evaluation import Case, load_cases  # noqa: E402
from partcraft.prompt_checks import check_expectations, extract_expectations  # noqa: E402
from partcraft.request_report import (  # noqa: E402
    DECLINED,
    FAILED,
    IGNORED_IMPOSSIBLE,
    NOT_RUN,
    PASSED,
    load_outcomes,
    summarize,
)

COLOURS = {
    PASSED: "#1f7a3d",
    DECLINED: "#1f7a3d",
    FAILED: "#b3261e",
    IGNORED_IMPOSSIBLE: "#b3261e",
    NOT_RUN: "#6b6b6b",
}

STYLE = """
body { font: 15px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
       margin: 0; padding: 24px 32px; background: #f7f7f5; color: #1b1b1b; }
h1 { font-size: 20px; margin: 0 0 4px; }
p.sub { margin: 0 0 20px; color: #555; }
table.summary { border-collapse: collapse; margin: 0 0 24px; }
table.summary th, table.summary td {
  padding: 4px 12px; border-bottom: 1px solid #ddd; text-align: right; }
table.summary th:first-child, table.summary td:first-child { text-align: left; }
.card { background: #fff; border: 1px solid #e0e0dd; border-radius: 8px; padding: 14px 16px;
        margin: 0 0 14px; display: grid; grid-template-columns: 260px 1fr; gap: 16px; }
.card .meta { font-size: 13px; color: #666; }
.prompt { font-size: 15px; margin: 6px 0 10px; }
.badge { display: inline-block; padding: 1px 8px; border-radius: 10px; color: #fff;
         font-size: 12px; font-weight: 600; letter-spacing: .02em; }
.kv { font-size: 13px; color: #333; }
.kv b { font-weight: 600; }
.fail { color: #b3261e; }
.pass { color: #1f7a3d; }
svg { max-width: 100%; height: auto; background: #fbfbfa; border-radius: 6px; }
h2 { font-size: 16px; margin: 28px 0 10px; }
"""


def _attempt_rows(case_dir: Path) -> list[dict]:
    path = case_dir / "attempts.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _render(case_dir: Path, attempt: dict | None) -> str:
    if attempt is None:
        return "<div class='kv'>no attempt</div>"
    run_id = attempt.get("run_id") or ""
    for candidate in (case_dir / "runs" / run_id / "part.svg",):
        if candidate.is_file():
            svg = _inline_svg(candidate.read_text(encoding="utf-8", errors="replace"))
            if svg is not None:
                return svg
    return "<div class='kv'>no render</div>"


def _check_lines(case: Case, attempt: dict | None) -> list[str]:
    if attempt is None:
        return []
    lines = []
    recorded = attempt.get("prompt_checks")
    if recorded:
        for check in recorded:
            css = "pass" if check.get("status") == "pass" else "fail"
            lines.append(
                f"<div class='kv'><b>{html.escape(str(check.get('source')))}</b> "
                f"<span class='{css}'>{html.escape(str(check.get('status')))}</span> — "
                f"{html.escape(str(check.get('detail')))}</div>"
            )
    else:
        measurement = (attempt.get("execution") or {}).get("measurement") or {}
        for result in check_expectations(extract_expectations(case.prompt), measurement):
            css = "pass" if result.status == "pass" else "fail"
            lines.append(
                f"<div class='kv'><b>{html.escape(result.expectation.source)}</b> "
                f"<span class='{css}'>{html.escape(result.status)}</span> — "
                f"{html.escape(result.detail)}</div>"
            )
    for check in attempt.get("archetype_checks") or []:
        css = "pass" if check.get("status") == "pass" else "fail"
        lines.append(
            f"<div class='kv'><b>{html.escape(str(check.get('metric')))}</b> "
            f"<span class='{css}'>{html.escape(str(check.get('status')))}</span> — "
            f"{html.escape(str(check.get('detail')))}"
            f" <span class='meta'>{html.escape(str(check.get('reason') or ''))}</span></div>"
        )
    return lines


def _warnings(attempt: dict | None) -> list[str]:
    if attempt is None:
        return []
    verdict = attempt.get("print_verdict") or {}
    dfam = verdict.get("dfam") or {}
    lines = []
    for warning in dfam.get("hard_warnings") or []:
        lines.append(f"<div class='kv fail'>{html.escape(str(warning))}</div>")
    error = attempt.get("error") or {}
    if error:
        lines.append(
            f"<div class='kv fail'>{html.escape(error.get('code', ''))}: "
            f"{html.escape(str(error.get('message', ''))[:200])}</div>"
        )
    return lines


def _card(case: Case, outcome, case_dir: Path) -> str:
    attempts = _attempt_rows(case_dir)
    last = attempts[-1] if attempts else None
    measurement = (last or {}).get("execution", {}).get("measurement") or {}
    bbox = measurement.get("bbox_mm") or {}
    size = " × ".join(
        f"{bbox[axis]:.1f}" for axis in ("x", "y", "z") if isinstance(bbox.get(axis), (int, float))
    )
    wall = measurement.get("min_wall_mm")
    colour = COLOURS.get(outcome.verdict, "#6b6b6b")
    request = outcome.case_id
    lines = [
        "<div class='card'>",
        "<div>",
        _render(case_dir, last),
        "</div>",
        "<div>",
        f"<div><span class='badge' style='background:{colour}'>{outcome.verdict}</span> "
        f"<span class='meta'>tier {case.tier} · {outcome.attempts} attempt(s)"
        f" · {request}</span></div>",
        f"<div class='prompt'>{html.escape(case.prompt)}</div>",
    ]
    if case.followup:
        # A revision is two turns, and the second one is the whole point of the case.
        lines.append(
            f"<div class='prompt'><span class='meta'>then:</span> "
            f"{html.escape(case.followup)}</div>"
        )
    if size:
        lines.append(
            f"<div class='kv'>measured <b>{size} mm</b>"
            + (f" · min wall <b>{wall:.2f} mm</b>" if isinstance(wall, (int, float)) else "")
            + "</div>"
        )
    lines += _check_lines(case, last)
    lines += _warnings(last)
    if outcome.reason:
        lines.append(f"<div class='kv fail'>reason: {html.escape(str(outcome.reason))}</div>")
    refusal = (last or {}).get("refusal") or {}
    if refusal.get("expected"):
        lines.append(
            f"<div class='kv'>impossible request: expected a refusal, "
            f"{'declined' if refusal.get('observed') else 'built it anyway'}</div>"
        )
    lines += ["</div>", "</div>"]
    return "".join(lines)


def _summary_table(summary: dict) -> str:
    rows = ["<table class='summary'><tr><th>tier</th><th>ran</th><th>checked</th>"
            "<th>geometry</th><th>rate</th><th>printable</th><th>rate</th></tr>"]
    for tier, group in summary["by_tier"].items():
        rows.append(
            f"<tr><td>{tier}</td><td>{group['ran']}</td><td>{group['checked']}</td>"
            f"<td>{group['geometry_ok']}</td><td>{(group['geometry_rate'] or 0) * 100:.1f}%</td>"
            f"<td>{group['printable']}</td>"
            f"<td>{(group['printable_rate'] or 0) * 100:.1f}%</td></tr>"
        )
    overall = summary["overall"]
    rows.append(
        f"<tr><td>all</td><td>{overall['ran']}</td><td>{overall['checked']}</td>"
        f"<td>{overall['geometry_ok']}</td><td>{(overall['geometry_rate'] or 0) * 100:.1f}%</td>"
        f"<td>{overall['printable']}</td>"
        f"<td>{(overall['printable_rate'] or 0) * 100:.1f}%</td></tr>"
    )
    rows.append("</table>")
    refusals = summary["refusals"]
    rows.append(
        f"<p class='sub'>refusals: {refusals['expected']} expected, "
        f"{refusals['declined']} declined, {refusals['ignored']} ignored</p>"
    )
    return "".join(rows)


def build(cases_path: Path, results_dir: Path) -> str:
    cases = load_cases(cases_path)
    outcomes = load_outcomes(cases, results_dir)
    by_id = {outcome.case_id: outcome for outcome in outcomes}
    summary = summarize(outcomes)
    parts = [
        "<!doctype html><html><head><meta charset='utf-8'>",
        f"<title>{html.escape(str(results_dir.name))}</title>",
        f"<style>{STYLE}</style></head><body>",
        f"<h1>{html.escape(str(results_dir.name))}</h1>",
        f"<p class='sub'>{len(cases)} cases from {html.escape(str(cases_path))}</p>",
        _summary_table(summary),
    ]
    for tier in sorted({case.tier for case in cases}):
        group = [case for case in cases if case.tier == tier]
        parts.append(f"<h2>tier {tier}</h2>")
        for case in group:
            outcome = by_id[case.case_id]
            parts.append(_card(case, outcome, results_dir / "runs" / case.case_id))
    parts.append("</body></html>")
    return "".join(parts)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=Path("data/cases/pilot.jsonl"))
    parser.add_argument("--results-dir", type=Path, default=Path("results/pilot"))
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    out = args.out or args.results_dir / "view.html"
    out.write_text(build(args.cases, args.results_dir), encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
