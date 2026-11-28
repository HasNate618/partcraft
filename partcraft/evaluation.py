"""Offline case loading, validation, normalization, and scoring.

Case files are hand-authored data: a prompt is written after its reference
``PartSpec`` so the prompt numbers can be checked against the spec. Nothing on
the runtime path imports this module, no case is ever sampled, and a case's
spec is never produced from a conversation.

``score_case`` is total: it never raises on missing optional evidence and never
drops a failure. ``exec``/``spec_pass``/``print_ready``/``error_code`` summarise
the receipt's final ``execution``/``print_verdict`` (``None`` when that evidence
is absent), and the per-attempt fields are their first/last-attempt equivalents:

- ``attempt_count`` -- ``len(receipt["attempts"])``, 0 when absent or empty;
- ``first_exec``/``final_exec`` -- whether that attempt's execution was ``ok``;
- ``first_spec_pass``/``final_spec_pass`` -- ``check_spec(...).status == "pass"``
  for that attempt, always ``None`` when the attempt did not execute or the
  case is open-ended. A missing measurement can never pass a spec check.

``exec`` and ``spec_pass`` stay the final-evidence summary so a pilot report can
compute execution rate and spec-pass rate as separate numbers.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from partcraft.checking import check_spec
from partcraft.specs import PartSpec

SPLITS = ("dev", "eval")
TIERS = (1, 2, 3)
ASSERTABLE_FAMILIES = ("plate", "block", "l_bracket", "u_bracket")
FAMILIES = (*ASSERTABLE_FAMILIES, "open_ended")

NUMBER_RE = re.compile(r"[-+]?\d+(?:\.\d+)?")
_POLITENESS = re.compile(r"^(?:please|could you|kindly)\b[,\s]*")


@dataclass(frozen=True)
class Case:
    """One hand-authored prompt and, unless open-ended, its reference spec."""

    case_id: str
    split: str
    tier: int
    family: str
    assertable: bool
    spec: PartSpec | None
    prompt: str


def case_from_spec(
    spec: PartSpec,
    *,
    case_id: str,
    split: str,
    tier: int,
    prompt: str,
) -> Case:
    """Build an assertable case whose family is the spec's kind."""
    return Case(
        case_id=case_id,
        split=split,
        tier=tier,
        family=spec.kind,
        assertable=True,
        spec=spec,
        prompt=prompt,
    )


def load_cases(path: Path) -> tuple[Case, ...]:
    """Parse a JSONL case file, skipping blank lines."""
    cases = []
    for line_number, line in enumerate(Path(path).read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError(f"{path}:{line_number}: case must be a JSON object")
        try:
            spec_data = data["spec"]
            cases.append(
                Case(
                    case_id=data["case_id"],
                    split=data["split"],
                    tier=data["tier"],
                    family=data["family"],
                    assertable=data["assertable"],
                    spec=None if spec_data is None else PartSpec.from_dict(spec_data),
                    prompt=data["prompt"],
                )
            )
        except KeyError as exc:
            raise ValueError(f"{path}:{line_number}: missing case field {exc}") from exc
        except ValueError as exc:
            raise ValueError(f"{path}:{line_number}: invalid case: {exc}") from exc
    return tuple(cases)


def validate_cases(cases: Sequence[Case]) -> None:
    """Reject ids, splits, families, tiers, or spec/prompt shapes a case bank cannot have."""
    seen: set[str] = set()
    for case in cases:
        if not isinstance(case.case_id, str) or not case.case_id.strip():
            raise ValueError("case_id must be a non-empty string")
        if case.case_id in seen:
            raise ValueError(f"case_id must be unique: {case.case_id!r}")
        seen.add(case.case_id)
        if case.split not in SPLITS:
            raise ValueError(
                f"{case.case_id}: unsupported split {case.split!r}; expected one of {SPLITS}"
            )
        if case.tier not in TIERS:
            raise ValueError(
                f"{case.case_id}: unsupported tier {case.tier!r}; expected one of {TIERS}"
            )
        if case.family not in FAMILIES:
            raise ValueError(
                f"{case.case_id}: unsupported family {case.family!r}; "
                "servo cases are harness-only"
            )
        if not isinstance(case.prompt, str) or not case.prompt.strip():
            raise ValueError(f"{case.case_id}: prompt must be a non-empty string")
        if case.spec is not None and not isinstance(case.spec, PartSpec):
            raise ValueError(f"{case.case_id}: spec must be a PartSpec or None")
        if "servo" in case.family.lower() or "servo" in case.case_id.lower():
            raise ValueError(f"{case.case_id}: servo cases are harness-only")
        if "servo" in case.prompt.lower():
            raise ValueError(f"{case.case_id}: servo cases are harness-only")
        if not isinstance(case.assertable, bool):
            raise ValueError(f"{case.case_id}: assertable must be a boolean")
        if case.assertable and case.spec is None:
            raise ValueError(f"{case.case_id}: assertable cases require a spec")
        if not case.assertable and case.spec is not None:
            raise ValueError(f"{case.case_id}: non-assertable cases must not carry a spec")
        if case.family == "open_ended":
            if case.assertable:
                raise ValueError(f"{case.case_id}: open_ended cases cannot be assertable")
            continue
        if not case.assertable:
            raise ValueError(
                f"{case.case_id}: non-assertable cases must use the open_ended family"
            )
        if case.family not in ASSERTABLE_FAMILIES:
            raise ValueError(f"{case.case_id}: unsupported assertable family {case.family!r}")
        if case.spec is not None and case.spec.kind != case.family:
            raise ValueError(
                f"{case.case_id}: family {case.family!r} does not match "
                f"spec kind {case.spec.kind!r}"
            )


def normalize_prompt(text: str) -> str:
    """NFKC, lowercase, collapsed whitespace, and no leading politeness prefix."""
    normalized = unicodedata.normalize("NFKC", text).lower()
    normalized = " ".join(normalized.split())
    return _POLITENESS.sub("", normalized).strip()


def numeric_signature(family: str, prompt: str) -> tuple[str, tuple[str, ...]]:
    """Return the family and the numeric tokens of a normalized prompt."""
    return (family, tuple(NUMBER_RE.findall(normalize_prompt(prompt))))


def _execution_ok(execution: object) -> bool | None:
    if not isinstance(execution, dict):
        return None
    ok = execution.get("ok")
    return ok if isinstance(ok, bool) else None


def _measurement(execution: object) -> dict | None:
    if not isinstance(execution, dict):
        return None
    measurement = execution.get("measurement")
    return measurement if isinstance(measurement, dict) else None


def _attempt_spec_pass(case: Case, execution: object) -> bool | None:
    if not case.assertable or case.spec is None:
        return None
    if _execution_ok(execution) is not True:
        return None
    return check_spec(case.spec, _measurement(execution)).status == "pass"


def _attempts(receipt: dict) -> list:
    attempts = receipt.get("attempts")
    return attempts if isinstance(attempts, list) else []


def score_case(case: Case, receipt: dict) -> dict:
    """Score one case against a harness receipt without dropping failures."""
    receipt = receipt if isinstance(receipt, dict) else {}
    execution = receipt.get("execution")
    execution_ok = _execution_ok(execution)

    if case.assertable and case.spec is not None:
        if execution_ok is True:
            spec_check = check_spec(case.spec, _measurement(execution))
            spec_pass: bool | None = spec_check.status == "pass"
            unasserted_count = len(spec_check.unasserted)
        else:
            spec_pass = False
            unasserted_count = 0
    else:
        spec_pass = None
        unasserted_count = 0

    verdict = receipt.get("print_verdict")
    print_ready = None
    if isinstance(verdict, dict):
        ready = verdict.get("print_ready")
        if isinstance(ready, bool):
            print_ready = ready

    error_code = None
    if isinstance(execution, dict):
        error = execution.get("error")
        if isinstance(error, dict) and isinstance(error.get("code"), str):
            error_code = error["code"]

    attempts = _attempts(receipt)
    first = attempts[0] if attempts else None
    final = attempts[-1] if attempts else None
    return {
        "case_id": case.case_id,
        "tier": case.tier,
        "family": case.family,
        "exec": execution_ok,
        "error_code": error_code,
        "spec_pass": spec_pass,
        "unasserted_count": unasserted_count,
        "print_ready": print_ready,
        "attempt_count": len(attempts),
        "first_exec": None if first is None else _execution_ok(first),
        "first_spec_pass": _attempt_spec_pass(case, first),
        "final_exec": None if final is None else _execution_ok(final),
        "final_spec_pass": _attempt_spec_pass(case, final),
    }
