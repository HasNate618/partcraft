"""Build a self-contained HTML viewer for a teacher-pilot curation run tree."""

from __future__ import annotations

import argparse
import html
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_RESULTS_ROOT = Path("results/teacher-pilot")
DEFAULT_OUT = Path("results/dataset-view.html")
PLACEHOLDER = "\u2014"

SVG_NAMESPACE = "http://www.w3.org/2000/svg"
_SVG_TAG = f"{{{SVG_NAMESPACE}}}svg"
_GROUP_TAG = f"{{{SVG_NAMESPACE}}}g"
_PANEL_START_Y = 430.0
_RENDER_VIEWBOX = "0 0 1200 340"
_RENDER_WIDTH = "1200"
_RENDER_HEIGHT = "340"
_COORDINATE_PRECISION = 2
_COORDINATE = re.compile(r"-?\d+\.\d+")
_ROUNDED_ATTRIBUTES = ("d", "transform", "stroke-width")
ET.register_namespace("", SVG_NAMESPACE)


@dataclass(frozen=True)
class AttemptRow:
    """The fields the viewer needs from one attempt record."""

    experiment: str
    case_id: str
    attempt: int | None
    run_id: str
    executed_ok: bool | None
    print_ready: bool | None
    dimension_status: str | None
    dimension_detail: str | None
    min_wall_mm: float | None
    hole_count: int | None
    bbox_mm: tuple[float, float, float] | None
    latency_s: float | None
    completion_tokens: int | None
    finish_reason: str | None
    warnings: tuple[str, ...]
    prompt: str | None
    program: str | None
    feedback: Any
    feedback_present: bool
    error: str | None
    svg: str | None
    render_note: str | None
    curation_status: str | None
    curation_provenance: dict[str, Any] | None
    curation_error: str | None
    record_error: str | None
    spec_status: str | None = None


def _as_dict(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_bool(value: object) -> bool | None:
    return value if isinstance(value, bool) else None


def _as_float(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def _as_int(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _as_str(value: object) -> str | None:
    return value if isinstance(value, str) else None


def _as_list(value: object) -> list[Any]:
    return value if isinstance(value, list) else []


def _bbox(value: object) -> tuple[float, float, float] | None:
    if isinstance(value, (list, tuple)) and len(value) == 3:
        parts = [_as_float(part) for part in value]
    elif isinstance(value, dict):
        parts = [_as_float(value.get(axis)) for axis in ("x", "y", "z")]
    else:
        return None
    values = [float(part) for part in parts if part is not None]
    if len(values) != 3:
        return None
    return (values[0], values[1], values[2])


def _warning_list(print_verdict: dict[str, Any], execution: dict[str, Any]) -> tuple[str, ...]:
    warnings: list[str] = []
    for value in _as_list(print_verdict.get("hard_warnings")):
        text = str(value)
        if text not in warnings:
            warnings.append(text)
    for value in _as_list(print_verdict.get("stability_warnings")):
        text = f"PrusaSlicer stability: {value}"
        if text not in warnings:
            warnings.append(text)
    if not warnings:
        dfam = _as_dict(print_verdict.get("dfam")) or _as_dict(execution.get("dfam"))
        for value in _as_list(dfam.get("hard_warnings")):
            text = str(value)
            if text not in warnings:
                warnings.append(text)
    return tuple(warnings)


def _error_text(execution: dict[str, Any]) -> str | None:
    error = execution.get("error")
    if error is None:
        return None
    if not isinstance(error, dict):
        return str(error)
    labels = [
        str(part)
        for part in (error.get("code"), error.get("stage"))
        if isinstance(part, str) and part
    ]
    message = _as_str(error.get("message"))
    prefix = " / ".join(labels)
    if prefix and message:
        return f"{prefix}: {message}"
    return prefix or message


def _local_name(tag: object) -> str:
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[-1]


def _round_coordinates(value: str) -> str:
    """Trim drawing precision to two decimals without touching text or attribute names."""

    def replace(match: re.Match[str]) -> str:
        rounded = round(float(match.group()), _COORDINATE_PRECISION)
        text = f"{rounded:.{_COORDINATE_PRECISION}f}".rstrip("0").rstrip(".")
        return "0" if text in ("", "-0") else text

    return _COORDINATE.sub(replace, value)


def _drop_scripts(root: ET.Element) -> None:
    for parent in root.iter():
        for child in list(parent):
            if _local_name(child.tag) == "script":
                parent.remove(child)


def _crop_panel(root: ET.Element) -> None:
    """Keep the drawing band only: everything before the measurement panel starts."""
    kept: list[ET.Element] = []
    for child in list(root):
        try:
            y = float(child.get("y", ""))
        except ValueError:
            y = None
        if y is not None and y >= _PANEL_START_Y:
            break
        kept.append(child)
    root[:] = kept
    root.set("viewBox", _RENDER_VIEWBOX)
    root.set("width", _RENDER_WIDTH)
    root.set("height", _RENDER_HEIGHT)


def _compact_svg(root: ET.Element) -> None:
    for element in root.iter():
        for name in _ROUNDED_ATTRIBUTES:
            value = element.get(name)
            if value is not None:
                element.set(name, _round_coordinates(value))
    for element in root.iter():
        if element.tag != _GROUP_TAG:
            continue
        seen: set[str] = set()
        children: list[ET.Element] = []
        for child in list(element):
            key = ET.tostring(child, encoding="unicode")
            if key in seen:
                continue
            seen.add(key)
            children.append(child)
        element[:] = children


def _inline_svg(text: str) -> str | None:
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return None
    if root.tag != _SVG_TAG:
        return None
    _drop_scripts(root)
    _crop_panel(root)
    _compact_svg(root)
    return ET.tostring(root, encoding="unicode")


def _load_render(case_dir: Path, run_id: str, attempt: int | None) -> tuple[str | None, str | None]:
    candidates: list[Path] = []
    if run_id:
        candidates.append(case_dir / "runs" / run_id / "part.svg")
    if attempt is not None:
        candidates.append(case_dir / "runs" / f"harness-attempt-{attempt}" / "part.svg")
    seen: set[Path] = set()
    for path in candidates:
        if path in seen:
            continue
        seen.add(path)
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            return None, f"Render could not be read: {exc}"
        svg = _inline_svg(text)
        if svg is None:
            return None, "Render is not an SVG document"
        return svg, None
    return None, "No render found"


def _load_curation(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    if not path.is_file():
        return None, "curation.json is missing"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"curation.json could not be read: {exc}"
    if not isinstance(data, dict):
        return None, "curation.json is not a JSON object"
    return data, None


def _build_row(
    *,
    experiment: str,
    case_id: str,
    case_dir: Path,
    attempt: Any,
    run_id: str,
    curation: dict[str, Any] | None,
    curation_error: str | None,
    record_error: str | None = None,
) -> AttemptRow:
    attempt_number = _as_int(attempt)
    run_id = run_id or (f"harness-attempt-{attempt_number}" if attempt_number else "")
    svg, render_note = _load_render(case_dir, run_id, attempt_number)
    return AttemptRow(
        experiment=experiment,
        case_id=case_id,
        attempt=attempt_number,
        run_id=run_id,
        executed_ok=None,
        print_ready=None,
        dimension_status=None,
        dimension_detail=None,
        min_wall_mm=None,
        hole_count=None,
        bbox_mm=None,
        latency_s=None,
        completion_tokens=None,
        finish_reason=None,
        warnings=(),
        prompt=None,
        program=None,
        feedback=None,
        feedback_present=False,
        error=None,
        svg=svg,
        render_note=render_note,
        curation_status=_as_str(curation.get("status")) if curation else None,
        curation_provenance=_as_dict(curation.get("provenance")) if curation else None,
        curation_error=curation_error,
        record_error=record_error,
    )


def _parse_attempt(
    record: dict[str, Any],
    *,
    experiment: str,
    case_id: str,
    case_dir: Path,
    curation: dict[str, Any] | None,
    curation_error: str | None,
) -> AttemptRow:
    execution = _as_dict(record.get("execution"))
    measurement = _as_dict(execution.get("measurement"))
    print_verdict = _as_dict(record.get("print_verdict"))
    dfam = _as_dict(print_verdict.get("dfam")) or _as_dict(execution.get("dfam"))
    attempt_number = _as_int(record.get("attempt"))
    run_id = _as_str(record.get("run_id")) or (
        f"harness-attempt-{attempt_number}" if attempt_number else ""
    )
    bbox = _bbox(dfam.get("bbox_mm")) or _bbox(measurement.get("bbox_mm"))
    feedback = record.get("feedback")
    dimension_status, dimension_detail = _dimension_summary(record)
    spec_check = _as_dict(record.get("spec_check"))
    svg, render_note = _load_render(case_dir, run_id, attempt_number)
    return AttemptRow(
        experiment=experiment,
        case_id=case_id,
        attempt=attempt_number,
        run_id=run_id,
        executed_ok=_as_bool(execution.get("ok")),
        print_ready=_as_bool(print_verdict.get("print_ready")),
        dimension_status=dimension_status,
        dimension_detail=dimension_detail,
        spec_status=_as_str(spec_check.get("status")),
        min_wall_mm=_as_float(dfam.get("min_wall_mm")),
        hole_count=_as_int(measurement.get("hole_count")),
        bbox_mm=bbox,
        latency_s=_as_float(record.get("latency_s")),
        completion_tokens=_as_int(_as_dict(record.get("usage")).get("completion_tokens")),
        finish_reason=_as_str(record.get("finish_reason")),
        warnings=_warning_list(print_verdict, execution),
        prompt=_as_str(record.get("prompt")),
        program=_as_str(record.get("program")),
        feedback=feedback,
        feedback_present="feedback" in record and feedback is not None,
        error=_error_text(execution),
        svg=svg,
        render_note=render_note,
        curation_status=_as_str(curation.get("status")) if curation else None,
        curation_provenance=_as_dict(curation.get("provenance")) if curation else None,
        curation_error=curation_error,
        record_error=None,
    )


def _dimension_summary(record: dict[str, Any]) -> tuple[str | None, str | None]:
    """Report the worst verdict the prompt-derived dimension checks recorded, with evidence.

    Only open-ended attempts carry these checks, so a record without them is unknown rather
    than passing.
    """
    checks = [check for check in _as_list(record.get("prompt_checks")) if isinstance(check, dict)]
    if not checks:
        return None, None
    failing = [check for check in checks if check.get("status") == "fail"]
    if failing:
        return "fail", "; ".join(
            f"{check.get('source') or 'stated dimension'} -> {check.get('detail') or ''}"
            for check in failing
        )
    passing = [check for check in checks if check.get("status") == "pass"]
    if passing:
        return "pass", "; ".join(str(check.get("detail") or "") for check in passing)
    return None, None


def _read_attempts(
    path: Path,
    *,
    experiment: str,
    case_id: str,
    case_dir: Path,
    curation: dict[str, Any] | None,
    curation_error: str | None,
) -> list[AttemptRow]:
    if not path.is_file():
        return [
            _build_row(
                experiment=experiment,
                case_id=case_id,
                case_dir=case_dir,
                attempt=None,
                run_id="",
                curation=curation,
                curation_error=curation_error,
                record_error="attempts.jsonl is missing",
            )
        ]
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        return [
            _build_row(
                experiment=experiment,
                case_id=case_id,
                case_dir=case_dir,
                attempt=None,
                run_id="",
                curation=curation,
                curation_error=curation_error,
                record_error=f"attempts.jsonl could not be read: {exc}",
            )
        ]

    rows: list[AttemptRow] = []
    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            rows.append(
                _build_row(
                    experiment=experiment,
                    case_id=case_id,
                    case_dir=case_dir,
                    attempt=None,
                    run_id="",
                    curation=curation,
                    curation_error=curation_error,
                    record_error=f"attempts.jsonl line {line_number} is malformed: {exc.msg}",
                )
            )
            continue
        if not isinstance(record, dict):
            rows.append(
                _build_row(
                    experiment=experiment,
                    case_id=case_id,
                    case_dir=case_dir,
                    attempt=None,
                    run_id="",
                    curation=curation,
                    curation_error=curation_error,
                    record_error=f"attempts.jsonl line {line_number} is not a JSON object",
                )
            )
            continue
        rows.append(
            _parse_attempt(
                record,
                experiment=experiment,
                case_id=case_id,
                case_dir=case_dir,
                curation=curation,
                curation_error=curation_error,
            )
        )
    if not rows:
        rows.append(
            _build_row(
                experiment=experiment,
                case_id=case_id,
                case_dir=case_dir,
                attempt=None,
                run_id="",
                curation=curation,
                curation_error=curation_error,
                record_error="attempts.jsonl contains no attempt records",
            )
        )
    return rows


def collect_rows(results_root: Path) -> tuple[list[AttemptRow], list[str]]:
    """Collect one row per attempt, with placeholder rows for unreadable case directories."""
    if not results_root.is_dir():
        return [], [f"Results root not found: {results_root}"]
    rows: list[AttemptRow] = []
    notices: list[str] = []
    for experiment_dir in sorted(results_root.iterdir(), key=lambda path: path.name):
        runs_dir = experiment_dir / "runs"
        if not experiment_dir.is_dir() or not runs_dir.is_dir():
            continue
        for case_dir in sorted(runs_dir.iterdir(), key=lambda path: path.name):
            if not case_dir.is_dir():
                continue
            curation, curation_error = _load_curation(case_dir / "curation.json")
            rows.extend(
                _read_attempts(
                    case_dir / "attempts.jsonl",
                    experiment=experiment_dir.name,
                    case_id=case_dir.name,
                    case_dir=case_dir,
                    curation=curation,
                    curation_error=curation_error,
                )
            )
    if not rows:
        notices.append(f"No attempt records found under {results_root}")
    return rows, notices


def _format_number(value: float | None, digits: int = 2) -> str:
    if value is None:
        return PLACEHOLDER
    text = f"{value:.{digits}f}".rstrip("0").rstrip(".")
    return text or "0"


def _format_bbox(value: tuple[float, float, float] | None) -> str:
    if value is None:
        return PLACEHOLDER
    return "\u00d7".join(_format_number(part) for part in value)


def _escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def _status_badge(value: bool | None, true_label: str = "yes", false_label: str = "no") -> str:
    if value is True:
        return f'<span class="badge badge-yes">{true_label}</span>'
    if value is False:
        return f'<span class="badge badge-no">{false_label}</span>'
    return f'<span class="placeholder">{PLACEHOLDER}</span>'


def _feedback_text(feedback: Any) -> str:
    try:
        return json.dumps(feedback, indent=2, sort_keys=True, default=str)
    except (TypeError, ValueError):
        return str(feedback)


def _render_svg_cell(row: AttemptRow) -> str:
    if row.svg is not None:
        return f'<div class="thumb">{row.svg}</div>'
    note = row.render_note or "No render found"
    return f'<div class="thumb thumb-empty">{_escape(note)}</div>'


def _render_warning_list(warnings: Sequence[str]) -> str:
    if not warnings:
        return '<p class="placeholder">No print warnings recorded.</p>'
    items = "".join(f"<li>{_escape(warning)}</li>" for warning in warnings)
    return f'<ul class="warning-list">{items}</ul>'


def _render_text_block(value: str | None, missing_label: str) -> str:
    if value is None or not value.strip():
        return f'<p class="placeholder">{_escape(missing_label)}</p>'
    return f"<pre>{_escape(value)}</pre>"


def _render_curation(row: AttemptRow) -> str:
    if row.curation_error:
        return f'<p class="placeholder">{_escape(row.curation_error)}</p>'
    parts: list[str] = []
    if row.curation_status:
        parts.append(f"<dt>status</dt><dd>{_escape(row.curation_status)}</dd>")
    provenance = row.curation_provenance or {}
    for key in ("model", "teacher", "temperature", "created_at"):
        if key in provenance:
            parts.append(f"<dt>{_escape(key)}</dt><dd>{_escape(provenance[key])}</dd>")
    if not parts:
        return '<p class="placeholder">No curation metadata recorded.</p>'
    return f'<dl class="metadata">{"".join(parts)}</dl>'


def _render_detail(row: AttemptRow) -> str:
    sections = [
        ("Prompt", _render_text_block(row.prompt, "Prompt not recorded.")),
        ("Program", _render_text_block(row.program, "Program not recorded.")),
        ("Print warnings", _render_warning_list(row.warnings)),
        ("Stated dimensions", _render_dimension_detail(row)),
    ]
    if row.feedback_present:
        feedback = f"<pre>{_escape(_feedback_text(row.feedback))}</pre>"
    else:
        feedback = '<p class="placeholder">No feedback packet was sent.</p>'
    sections.append(("Feedback packet", feedback))
    if row.error:
        sections.append(("Execution error", f"<pre>{_escape(row.error)}</pre>"))
    if row.record_error:
        sections.append(("Record problem", f'<p class="bad">{_escape(row.record_error)}</p>'))
    sections.append(("Case metadata", _render_curation(row)))
    body = "".join(
        f'<section class="detail-section"><h3>{_escape(title)}</h3>{content}</section>'
        for title, content in sections
    )
    return f'<div class="detail-grid">{body}</div>'


def _render_dimension_detail(row: AttemptRow) -> str:
    if row.dimension_status is None:
        return (
            '<p class="placeholder">No dimension was stated as a checkable envelope, or the '
            "attempt never produced a measurement.</p>"
        )
    css = "bad" if row.dimension_status == "fail" else "placeholder"
    return f'<p class="{css}">{_escape(row.dimension_detail or row.dimension_status)}</p>'


def _search_text(row: AttemptRow) -> str:
    fields = [
        row.experiment,
        row.case_id,
        str(row.attempt) if row.attempt is not None else "",
        row.run_id,
        row.prompt or "",
        row.finish_reason or "",
        row.dimension_detail or "",
        row.error or "",
        row.record_error or "",
        *row.warnings,
    ]
    return " ".join(field for field in fields if field).lower()


def _result_state(row: AttemptRow) -> tuple[str, str]:
    """Classify the attempt as pass, fail or unknown, with the reason for a failure."""
    failures: list[str] = []
    if row.executed_ok is False:
        failures.append(f"execution failed: {row.error}" if row.error else "execution failed")
    if row.print_ready is False:
        reason = row.warnings[0] if row.warnings else "no print verdict detail"
        failures.append(f"not print-ready: {reason}")
    if row.dimension_status == "fail":
        failures.append(f"dimension check failed: {row.dimension_detail or 'no detail'}")
    if row.spec_status == "fail":
        # A spec'd case that sliced cleanly at the wrong geometry is the valid_but_wrong bucket,
        # and it used to render as a green PASS because only prompt-derived checks were consulted.
        failures.append("specification check failed")
    if failures:
        return "fail", "; ".join(failures)
    if row.executed_ok is True and row.print_ready is True:
        return "pass", "executed, print-ready, no failed checks"
    if row.executed_ok is None:
        return "unknown", "execution outcome is not recorded"
    return "unknown", "executed but no print verdict is recorded"


def _result_cell(row: AttemptRow) -> str:
    state, reason = _result_state(row)
    label = {"pass": "PASS", "fail": "FAIL"}.get(state, "?")
    return (
        f'<span class="result result-{state}" title="{_escape(reason)}">{label}</span>'
    )


def _prompt_cell(row: AttemptRow) -> str:
    if row.prompt is None or not row.prompt.strip():
        return f'<span class="placeholder">{PLACEHOLDER}</span>'
    return f'<span class="prompt-text">{_escape(row.prompt)}</span>'


def _render_row(row: AttemptRow) -> str:
    first_warning = row.warnings[0] if row.warnings else None
    if first_warning:
        warning_cell = (
            f'<span class="warning" title="{_escape(first_warning)}">'
            f"{_escape(first_warning)}</span>"
        )
    else:
        warning_cell = f'<span class="placeholder">{PLACEHOLDER}</span>'
    attempt_label = str(row.attempt) if row.attempt is not None else "?"
    hole_count = str(row.hole_count) if row.hole_count is not None else PLACEHOLDER
    latency = _format_number(row.latency_s, 1) if row.latency_s is not None else PLACEHOLDER
    tokens = str(row.completion_tokens) if row.completion_tokens is not None else PLACEHOLDER
    executed = (
        "true" if row.executed_ok is True else ("false" if row.executed_ok is False else "unknown")
    )
    print_ready = (
        "true" if row.print_ready is True else ("false" if row.print_ready is False else "unknown")
    )
    failed = "true" if row.executed_ok is False or row.print_ready is False else "false"
    result, _ = _result_state(row)
    return (
        f'<tr class="attempt-row" data-experiment="{_escape(row.experiment)}" '
        f'data-executed-ok="{executed}" data-print-ready="{print_ready}" '
        f'data-failed="{failed}" data-dimension="{row.dimension_status or "none"}" '
        f'data-result="{result}" data-search="{_escape(_search_text(row))}">'
        f'<td><span class="experiment">{_escape(row.experiment)}</span></td>'
        f'<td class="case-id">{_escape(row.case_id)}</td>'
        f'<td class="number" title="{_escape(row.run_id)}">{_escape(attempt_label)}</td>'
        f'<td class="result-cell">{_result_cell(row)}</td>'
        f"<td>{_status_badge(row.executed_ok)}</td>"
        f"<td>{_status_badge(row.print_ready)}</td>"
        f"<td>{_dimension_cell(row)}</td>"
        f'<td class="number">{_escape(_format_number(row.min_wall_mm))}</td>'
        f'<td class="number">{_escape(hole_count)}</td>'
        f'<td class="number">{_escape(_format_bbox(row.bbox_mm))}</td>'
        f'<td class="number">{_escape(latency)}</td>'
        f'<td class="number">{_escape(tokens)}</td>'
        f"<td>{_escape(row.finish_reason or PLACEHOLDER)}</td>"
        f'<td class="prompt-cell">{_prompt_cell(row)}</td>'
        f"<td>{warning_cell}</td>"
        f'<td class="render-cell">{_render_svg_cell(row)}</td>'
        f'<td><button type="button" class="detail-toggle" aria-expanded="false">'
        f"Details</button></td>"
        f"</tr>"
        f'<tr class="detail-row" data-open="false" hidden><td colspan="17">'
        f"{_render_detail(row)}</td></tr>"
    )


def _dimension_cell(row: AttemptRow) -> str:
    detail = _escape(row.dimension_detail or "")
    if row.dimension_status == "fail":
        return f'<span class="bad" title="{detail}">fail</span>'
    if row.dimension_status == "pass":
        return f'<span class="placeholder" title="{detail}">pass</span>'
    return f'<span class="placeholder">{PLACEHOLDER}</span>'


def _render_experiment_toggles(rows: Sequence[AttemptRow]) -> str:
    counts = Counter(row.experiment for row in rows)
    labels = "".join(
        f'<label class="toggle"><input type="checkbox" class="experiment-toggle" '
        f'value="{_escape(experiment)}" checked> {_escape(experiment)} '
        f'<span class="count">{count}</span></label>'
        for experiment, count in sorted(counts.items())
    )
    return f'<div class="experiment-toggles" id="experiment-toggles">{labels}</div>'


def _render_notices(notices: Sequence[str]) -> str:
    return "".join(f'<div class="notice">{_escape(notice)}</div>' for notice in notices)


_STYLE = """
:root, html[data-theme="dark"] {
  color-scheme: dark;
  --bg: #0f1216; --panel: #151b22; --panel-alt: #11161c; --border: #26303b;
  --head: #1b232c; --hover: #182129; --text: #d7dee8; --muted: #8b98a6;
  --pass: #4ade80; --fail: #f87171; --warn: #fbbf24;
  --pass-bg: #12301f; --fail-bg: #35191b; --warn-bg: #33280f;
  --accent: #93c5fd; --code-bg: #0b0e12;
}
html[data-theme="light"] {
  color-scheme: light;
  --bg: #f4f7fb; --panel: #ffffff; --panel-alt: #fbfdff; --border: #d9e1ec;
  --head: #eaf0f8; --hover: #f8fbff; --text: #172033; --muted: #5b6b80;
  --pass: #166534; --fail: #b42318; --warn: #b45309;
  --pass-bg: #dcfce7; --fail-bg: #fee2e2; --warn-bg: #fef3c7;
  --accent: #1d4ed8; --code-bg: #101828;
}
* { box-sizing: border-box; }
body {
  margin: 0; padding: 24px; color: var(--text); background: var(--bg);
  font: 14px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif;
}
h1 { margin: 0 0 6px; font-size: 24px; }
h3 {
  margin: 0 0 6px; color: var(--muted); font-size: 13px;
  text-transform: uppercase; letter-spacing: 0.04em;
}
.summary { margin: 0 0 14px; color: var(--muted); }
.summary-pass { color: var(--pass); font-weight: 600; }
.summary-fail { color: var(--fail); font-weight: 600; }
.notice {
  margin: 0 0 12px; padding: 10px 12px; border: 1px solid var(--fail);
  border-radius: 6px; background: var(--fail-bg); color: var(--fail);
}
.controls {
  display: flex; flex-wrap: wrap; gap: 14px; align-items: center;
  margin: 0 0 16px; padding: 14px; border: 1px solid var(--border);
  border-radius: 8px; background: var(--panel);
}
.controls input[type="search"] {
  min-width: 300px; padding: 8px 10px; border: 1px solid var(--border);
  border-radius: 6px; background: var(--panel-alt); color: var(--text); font: inherit;
}
.controls label { white-space: nowrap; }
.experiment-toggles { display: flex; flex-wrap: wrap; gap: 8px 14px; }
.count {
  display: inline-block; min-width: 22px; padding: 0 6px; border-radius: 999px;
  background: var(--border); color: var(--text); text-align: center; font-size: 12px;
}
.visible-count { margin-left: auto; color: var(--muted); }
.theme-toggle {
  padding: 6px 11px; border: 1px solid var(--border); border-radius: 6px;
  background: var(--panel-alt); color: var(--accent); font: inherit; cursor: pointer;
}
.theme-toggle:hover { background: var(--hover); }
.table-wrap {
  overflow: auto; border: 1px solid var(--border); border-radius: 8px;
  background: var(--panel);
}
table { width: 100%; border-collapse: collapse; }
th, td { padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }
th {
  position: sticky; top: 0; z-index: 1; background: var(--head); color: var(--muted);
  font-size: 12px; text-transform: uppercase; letter-spacing: 0.03em; white-space: nowrap;
}
td { vertical-align: top; }
tbody tr.attempt-row:hover { background: var(--hover); }
tbody tr[hidden] { display: none; }
.experiment { font-weight: 600; }
.case-id { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
.number { white-space: nowrap; font-variant-numeric: tabular-nums; }
.result-cell { white-space: nowrap; }
.result {
  display: inline-block; padding: 3px 10px; border-radius: 6px;
  font-size: 12px; font-weight: 700; letter-spacing: 0.05em;
}
.result-pass { color: var(--pass); background: var(--pass-bg); }
.result-fail { color: var(--fail); background: var(--fail-bg); }
.result-unknown { color: var(--muted); background: transparent; border: 1px dashed var(--border); }
.badge { padding: 2px 7px; border-radius: 999px; font-size: 12px; font-weight: 600; }
.badge-yes { color: var(--pass); background: var(--pass-bg); }
.badge-no { color: var(--fail); background: var(--fail-bg); }
.placeholder { color: var(--muted); font-style: italic; }
.bad { color: var(--fail); font-weight: 600; }
.warning {
  display: inline-block; max-width: 260px; overflow: hidden; text-overflow: ellipsis;
  white-space: nowrap; vertical-align: bottom; color: var(--warn);
}
.prompt-cell { min-width: 280px; max-width: 360px; }
.prompt-text {
  display: block; white-space: pre-wrap; overflow-wrap: anywhere;
  font: 12px/1.45 ui-monospace, SFMono-Regular, Menlo, monospace;
}
.render-cell { width: 600px; min-width: 600px; }
.thumb { width: 100%; }
.thumb > svg {
  display: block; width: 100%; height: auto; border: 1px solid var(--border);
  border-radius: 4px; background: #fff;
}
.thumb-empty { color: var(--muted); font-style: italic; }
.detail-toggle, .theme-toggle {
  padding: 4px 9px; border: 1px solid var(--border); border-radius: 5px;
  background: var(--panel-alt); color: var(--accent); font: inherit; cursor: pointer;
}
.detail-toggle:hover { background: var(--hover); }
.detail-row > td { padding: 16px 20px 20px; background: var(--panel-alt); }
.detail-grid {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 16px;
}
.detail-section { min-width: 0; }
pre {
  max-height: 380px; margin: 0; padding: 10px; overflow: auto;
  border-radius: 6px; background: var(--code-bg); color: var(--text);
  font: 12px/1.5 ui-monospace, SFMono-Regular, Menlo, monospace;
  white-space: pre-wrap; overflow-wrap: anywhere;
}
.warning-list { margin: 0; padding-left: 20px; }
.metadata { display: grid; grid-template-columns: max-content 1fr; gap: 4px 12px; margin: 0; }
.metadata dt { font-weight: 600; }
.metadata dd { margin: 0; overflow-wrap: anywhere; }
.empty-state { padding: 24px; text-align: center; color: var(--muted); }
""".strip()

_SCRIPT = """
const THEME_KEY = 'partcraft-dataset-theme';
const filterInput = document.getElementById('filter');
const printReadyOnly = document.getElementById('print-ready-only');
const failuresOnly = document.getElementById('failures-only');
const dimensionFailsOnly = document.getElementById('dimension-fails-only');
const successfulOnly = document.getElementById('successful-only');
const experimentToggles = Array.from(document.querySelectorAll('.experiment-toggle'));
const rows = Array.from(document.querySelectorAll('tr.attempt-row'));
const visibleCount = document.getElementById('visible-count');
const emptyState = document.getElementById('empty-state');
const themeToggle = document.getElementById('theme-toggle');

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  themeToggle.textContent = theme === 'dark' ? 'Light mode' : 'Dark mode';
}

let storedTheme = null;
try {
  storedTheme = localStorage.getItem(THEME_KEY);
} catch (error) {
  storedTheme = null;
}
applyTheme(storedTheme === 'light' ? 'light' : 'dark');

themeToggle.addEventListener('click', () => {
  const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  applyTheme(next);
  try {
    localStorage.setItem(THEME_KEY, next);
  } catch (error) {
    // Private browsing: the toggle still works for this page view.
  }
});

function applyFilters() {
  const query = filterInput.value.trim().toLowerCase();
  const enabled = new Set(
    experimentToggles.filter((toggle) => toggle.checked).map((toggle) => toggle.value)
  );
  let visible = 0;
  for (const row of rows) {
    const matches =
      (!query || row.dataset.search.includes(query)) &&
      enabled.has(row.dataset.experiment) &&
      (!printReadyOnly.checked || row.dataset.printReady === 'true') &&
      (!failuresOnly.checked || row.dataset.failed === 'true') &&
      (!dimensionFailsOnly.checked || row.dataset.dimension === 'fail') &&
      (!successfulOnly.checked || row.dataset.result === 'pass');
    row.hidden = !matches;
    const detail = row.nextElementSibling;
    if (detail && detail.classList.contains('detail-row')) {
      detail.hidden = !(matches && detail.dataset.open === 'true');
    }
    if (matches) {
      visible += 1;
    }
  }
  visibleCount.textContent = `${visible} of ${rows.length} rows`;
  emptyState.hidden = visible !== 0;
}

for (const toggle of document.querySelectorAll('.detail-toggle')) {
  toggle.addEventListener('click', () => {
    const row = toggle.closest('tr');
    const detail = row.nextElementSibling;
    if (!detail || !detail.classList.contains('detail-row')) {
      return;
    }
    const open = detail.dataset.open !== 'true';
    detail.dataset.open = open ? 'true' : 'false';
    detail.hidden = !open || row.hidden;
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    toggle.textContent = open ? 'Hide' : 'Details';
  });
}

filterInput.addEventListener('input', applyFilters);
printReadyOnly.addEventListener('change', applyFilters);
failuresOnly.addEventListener('change', applyFilters);
dimensionFailsOnly.addEventListener('change', applyFilters);
successfulOnly.addEventListener('change', applyFilters);
for (const toggle of experimentToggles) {
  toggle.addEventListener('change', applyFilters);
}
applyFilters();
""".strip()


def render_html(rows: Sequence[AttemptRow], notices: Sequence[str], *, results_root: Path) -> str:
    """Render the complete viewer as one HTML document."""
    print_ready_count = sum(row.print_ready is True for row in rows)
    failure_count = sum(row.executed_ok is False or row.print_ready is False for row in rows)
    result_counts = Counter(_result_state(row)[0] for row in rows)
    experiments = len({row.experiment for row in rows})
    summary = (
        f'<p class="summary"><strong>{len(rows)}</strong> rows from '
        f"<strong>{experiments}</strong> experiments \u00b7 "
        f'<span class="summary-pass">{result_counts["pass"]} pass</span> \u00b7 '
        f'<span class="summary-fail">{result_counts["fail"]} fail</span> \u00b7 '
        f'{result_counts["unknown"]} unknown \u00b7 '
        f"{print_ready_count} print-ready \u00b7 {failure_count} failures \u00b7 "
        f"source: <code>{_escape(results_root)}</code></p>"
    )
    body_rows = "".join(_render_row(row) for row in rows)
    table = (
        '<div class="table-wrap"><table>'
        "<thead><tr>"
        "<th>Experiment</th><th>Case</th><th>Attempt</th><th>Result</th><th>Executed</th>"
        "<th>Print ready</th><th>Dims</th><th>Min wall mm</th><th>Holes</th><th>BBox mm</th>"
        "<th>Latency s</th><th>Tokens</th><th>Finish</th><th>Prompt</th><th>First warning</th>"
        "<th>Render</th><th>Detail</th>"
        "</tr></thead>"
        f"<tbody>{body_rows}</tbody></table></div>"
        f'<p class="empty-state" id="empty-state" hidden>No rows match the current filters.</p>'
    )
    return (
        "<!doctype html>\n"
        '<html lang="en" data-theme="dark">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>PartCraft dataset view</title>\n"
        f"<style>{_STYLE}</style>\n</head>\n<body>\n"
        "<h1>PartCraft dataset view</h1>\n"
        f"{summary}\n{_render_notices(notices)}\n"
        '<div class="controls">'
        '<input id="filter" type="search" '
        'placeholder="Filter case, experiment, prompt, warning...">'
        '<label><input type="checkbox" id="print-ready-only"> Print-ready only</label>'
        '<label><input type="checkbox" id="failures-only"> Failures only</label>'
        '<label><input type="checkbox" id="dimension-fails-only"> '
        "Wrong dimensions only</label>"
        '<label><input type="checkbox" id="successful-only"> Successful only</label>'
        f"{_render_experiment_toggles(rows)}"
        f'<span class="visible-count" id="visible-count">{len(rows)} of {len(rows)} rows</span>'
        '<button type="button" id="theme-toggle" class="theme-toggle">Light mode</button>'
        "</div>\n"
        f"{table}\n"
        f"<script>{_SCRIPT}</script>\n"
        "</body>\n</html>\n"
    )


def build_dataset_view(results_root: Path) -> str:
    """Build the viewer HTML for ``results_root`` without touching the filesystem."""
    rows, notices = collect_rows(results_root)
    return render_html(rows, notices, results_root=results_root)


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--results-root",
        type=Path,
        default=DEFAULT_RESULTS_ROOT,
        help=f"curation results tree (default: {DEFAULT_RESULTS_ROOT})",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help=f"output HTML file (default: {DEFAULT_OUT})",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(argv)
    rows, notices = collect_rows(args.results_root)
    for notice in notices:
        print(f"warning: {notice}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        render_html(rows, notices, results_root=args.results_root), encoding="utf-8"
    )
    print(f"wrote {len(rows)} rows to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
