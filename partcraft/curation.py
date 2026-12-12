"""Checkpointed offline curation loop over development cases.

``curate_case`` owns the attempt loop. Each attempt asks the teacher for one
program, executes that response through ``run_program`` (with the harness retry
disabled so this loop owns retries), checks the measured geometry against the
offline spec, and slices only after no spec check failed. Every attempt is
appended to ``case_dir/attempts.jsonl`` and summarised in
``case_dir/curation.json`` before the next teacher call, so a transport failure
cannot lose the work already done.

Nothing on the runtime path imports this module.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import threading
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from partcraft.archetypes import checks_for, classify_object, evaluate
from partcraft.checking import Check, SpecCheck, check_spec
from partcraft.contract import OutputContractError, extract_program
from partcraft.evaluation import (
    Case,
    build_pilot_plan,
    load_cases,
    load_pilot_records,
    validate_cases,
    write_pilot_report,
)
from partcraft.executor import ExecutionResult
from partcraft.pipeline import run_program, slice_existing_run
from partcraft.prompt_checks import (
    Expectation,
    ExpectationResult,
    check_expectations,
    extract_expectations,
    revised_expectation,
)
from partcraft.retry import RETRYABLE
from partcraft.specs import PartSpec
from partcraft.teacher import TeacherClient, TeacherConfig, TeacherError, TeacherResponse

VisualCritic = Callable[[Case, dict, Path], str] | None


class Teacher(Protocol):
    """The single teacher seam the curation loop consumes."""

    def complete(
        self,
        prompt: str,
        feedback: dict | None,
        program: str | None = None,
        *,
        history: tuple[tuple[str, str], ...] = (),
    ) -> TeacherResponse: ...


SCHEMA_VERSION = 1
ATTEMPTS_FILE = "attempts.jsonl"
INDEX_FILE = "curation.json"

# Contract violations are repairable offline even though the runtime retry arm
# treats them as terminal. Every other repairable class comes from the runtime's
# own taxonomy so the two loops cannot drift.
REPAIRABLE_EXECUTION_ERRORS = frozenset(RETRYABLE) | {"contract_violation"}

# "train" is where the corpus is built. "eval" is frozen and must never be curated: a case the
# model has seen is not an eval case, and the leak is undetectable after the fact.
CURATABLE_SPLITS = frozenset({"dev", "train"})

# A truncated reply is retried without spending a repair attempt, but not for ever: a model that
# emits 65k tokens twice is not going to finish the third time either.
MAX_TRUNCATION_RETRIES = 2

_STABILITY_PREFIX = "PrusaSlicer stability: "

_TRACE_FRAME = re.compile(r'File "([^"]+)", line (\d+)')
_TEACHER_FIELDS = (
    "model",
    "endpoint",
    "temperature",
    "seed",
    "max_tokens",
    "reasoning_effort",
    "print_constraints",
)


@dataclass(frozen=True)
class AttemptRecord:
    """One checkpointed teacher call and everything the harness learned from it."""

    attempt: int
    run_id: str
    prompt: str
    feedback: dict | None
    response: str
    program: str | None
    execution: ExecutionResult
    spec_check: SpecCheck | None
    print_verdict: dict | None
    usage: dict
    latency_s: float
    finish_reason: str | None
    error: dict | None
    created_at: str
    metadata: dict
    prompt_checks: tuple = ()
    # Shape assertions the object's own archetype implies. A housing with no cavity is wrong in a
    # way no stated dimension catches, and until this was wired the checks were never consulted.
    archetype_checks: tuple = ()
    # What the request asked for and what the reply did, when the request was one that cannot be
    # built. Recorded on every attempt in an impossible case so a refusal is evidence rather than
    # an absence of evidence.
    refusal: dict | None = None
    # Which user turn this attempt answers: 1 for the request, 2 for "make it taller".
    turn: int = 1

    def to_dict(self) -> dict:
        return {
            "attempt": self.attempt,
            "turn": self.turn,
            "run_id": self.run_id,
            "prompt": self.prompt,
            "feedback": self.feedback,
            "response": self.response,
            "program": self.program,
            "execution": asdict(self.execution),
            "spec_check": None if self.spec_check is None else self.spec_check.to_dict(),
            "refusal": self.refusal,
            "archetype_checks": [dict(check) for check in self.archetype_checks],
            "prompt_checks": [
                {
                    "kind": check.expectation.kind,
                    "values_mm": list(check.expectation.values_mm),
                    "source": check.expectation.source,
                    "status": check.status,
                    "detail": check.detail,
                }
                for check in self.prompt_checks
            ],
            "print_verdict": self.print_verdict,
            "usage": self.usage,
            "latency_s": self.latency_s,
            "finish_reason": self.finish_reason,
            "error": self.error,
            "created_at": self.created_at,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> AttemptRecord:
        execution = data["execution"]
        return cls(
            attempt=int(data["attempt"]),
            turn=int(data.get("turn", 1)),
            run_id=data["run_id"],
            prompt=data["prompt"],
            feedback=data.get("feedback"),
            response=data.get("response", ""),
            program=data.get("program"),
            execution=ExecutionResult(
                ok=execution["ok"],
                elapsed_s=execution.get("elapsed_s", 0.0),
                measurement=execution.get("measurement"),
                dfam=execution.get("dfam"),
                error=execution.get("error"),
                stderr=execution.get("stderr", ""),
                stl_path=execution.get("stl_path"),
                render_path=execution.get("render_path"),
                step_path=execution.get("step_path"),
            ),
            spec_check=_spec_check_from_dict(data.get("spec_check")),
            print_verdict=data.get("print_verdict"),
            usage=data.get("usage") or {},
            latency_s=data.get("latency_s") or 0.0,
            finish_reason=data.get("finish_reason"),
            error=data.get("error"),
            created_at=data["created_at"],
            metadata=data.get("metadata") or {},
            prompt_checks=tuple(
                _prompt_check_from_dict(check) for check in data.get("prompt_checks") or ()
            ),
            archetype_checks=tuple(data.get("archetype_checks") or ()),
            refusal=data.get("refusal"),
        )


@dataclass(frozen=True)
class CurationResult:
    """The final state of one curated case, whether completed or interrupted."""

    case_id: str
    split: str
    tier: int
    attempts: tuple[AttemptRecord, ...]
    status: str
    complete: bool
    stop_reason: str
    transport_error: str | None
    curation_path: Path
    provenance: dict

    @property
    def final_spec_check(self) -> SpecCheck | None:
        return self.attempts[-1].spec_check if self.attempts else None

    @property
    def final_execution(self) -> ExecutionResult | None:
        return self.attempts[-1].execution if self.attempts else None

    @property
    def final_print_verdict(self) -> dict | None:
        return self.attempts[-1].print_verdict if self.attempts else None


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _spec_hash(spec: PartSpec) -> str:
    return _sha256_text(json.dumps(spec.to_dict(), sort_keys=True))


def _prompt_check_from_dict(data: dict) -> ExpectationResult:
    """Rebuild one prompt check so a resumed case sees the same type a live attempt produced."""
    return ExpectationResult(
        expectation=Expectation(
            kind=str(data.get("kind", "")),
            values_mm=tuple(float(value) for value in data.get("values_mm") or ()),
            source=str(data.get("source", "")),
        ),
        status=str(data.get("status", "")),
        detail=str(data.get("detail", "")),
    )


def _spec_check_from_dict(data: dict | None) -> SpecCheck | None:
    if data is None:
        return None
    return SpecCheck(
        status=data["status"],
        passed=data["passed"],
        checks=tuple(Check(**check) for check in data["checks"]),
        unasserted=tuple(data["unasserted"]),
    )


def _teacher_settings(teacher: Teacher) -> dict:
    config = getattr(teacher, "config", None)
    return {field: getattr(config, field, None) for field in _TEACHER_FIELDS}


def _failure_line(error: dict) -> int | None:
    """Return the last traceback frame that names the generated program."""
    traceback_text = error.get("traceback")
    if not isinstance(traceback_text, str):
        return None
    lines = [
        int(line)
        for path, line in _TRACE_FRAME.findall(traceback_text)
        if Path(path).name == "program.py"
    ]
    return lines[-1] if lines else None


def _execution_feedback(error: dict) -> dict:
    feedback = {
        "kind": "execution_error",
        "code": error.get("code"),
        "message": error.get("message", ""),
    }
    if error.get("stage"):
        feedback["stage"] = error["stage"]
    line = _failure_line(error)
    if line is not None:
        feedback["line"] = line
    return feedback


def _spec_feedback(spec_check: SpecCheck) -> dict:
    return {
        "kind": "spec_mismatch",
        "failures": [
            {
                "name": check.name,
                "expected": check.expected,
                "actual": check.actual,
            }
            for check in spec_check.checks
            if check.status == "fail"
        ],
    }


def _attempt_defects(record: AttemptRecord) -> list[str]:
    """Every printing defect this attempt showed, hard and stability alike."""
    verdict = record.print_verdict
    if not isinstance(verdict, dict):
        return []
    # A stability warning that made the part unprintable appears in both lists, once with the
    # slicer's prefix and once without. Repeating a defect makes the packet look like nine problems
    # where there are three.
    seen: dict[str, str] = {}
    for warning in list(verdict.get("hard_warnings") or []) + list(
        verdict.get("stability_warnings") or []
    ):
        text = str(warning)
        key = text.removeprefix(_STABILITY_PREFIX).strip().casefold()
        seen.setdefault(key, text)
    return list(seen.values())


def _earlier_defects(attempts: Sequence[AttemptRecord]) -> list[dict]:
    """Defects from every earlier attempt, so a repair fixes all of them at once.

    A living hinge that thickened its wall and then collapsed an overhang was told about the wall
    and nothing else, spent its second attempt on the overhang, and ran out on the third. Naming
    the history turns three attempts spent discovering defects into one attempt fixing them.
    """
    seen: list[dict] = []
    for record in attempts:
        defects = _attempt_defects(record)
        error = record.error or {}
        if error.get("code"):
            defects = [*defects, f"{error['code']}: {str(error.get('message', ''))[:120]}"]
        if defects:
            seen.append({"attempt": record.attempt, "defects": defects})
    return seen


def _is_truncated(record: AttemptRecord) -> bool:
    return (record.error or {}).get("code") == "truncated"


def _print_feedback(verdict: dict, earlier: Sequence[dict] = ()) -> dict:
    packet = {
        "kind": "print_warning",
        "hard_warnings": list(verdict.get("hard_warnings") or []),
        "stability_warnings": list(verdict.get("stability_warnings") or []),
    }
    if earlier:
        packet["earlier_attempts"] = [dict(item) for item in earlier]
    return packet


def _print_repair_declared(case: Case) -> bool:
    """A case opts into print repair through either flag, or through its spec.

    Open-ended cases carry no spec, so without a flag the richest feedback in the pipeline would be
    unreachable for exactly the requests where printability is the hard part.

    ``print_feedback`` asks for the repair without asking print readiness to decide the verdict: a
    teacher can be shown a 0.2 mm wall and asked to fix it while geometry stays the measure.
    """
    if case.print_intent or case.print_feedback:
        return True
    return case.spec is not None and case.spec.print.intent


def _print_required(case: Case) -> bool:
    """Whether print readiness decides the verdict, as opposed to being recorded beside it."""
    if case.print_intent:
        return True
    return case.spec is not None and case.spec.print.intent


def _withheld(record: AttemptRecord, earlier: Sequence[AttemptRecord]) -> bool:
    """Whether this reply is a repeat of a reply that carried no program at all.

    The sampler occasionally asks for something that cannot exist, and a model that says so is
    right. The harness cannot tell that prose from a contract violation, so it repairs; but a second
    programless reply is evidence enough that another attempt will produce a third.
    """
    programless = (record.error or {}).get("code") == "contract_violation"
    if not programless:
        return False
    return any(
        (earlier_record.error or {}).get("code") == "contract_violation"
        for earlier_record in earlier
    )


def _feedback_for(
    case: Case,
    record: AttemptRecord,
    *,
    can_retry: bool,
    visual_critic: VisualCritic,
    earlier: Sequence[AttemptRecord] = (),
) -> dict | None:
    """Select the next repair packet, or ``None`` when the loop should stop."""
    if _withheld(record, earlier):
        # A reply with no program at all, twice, is not a repairable defect: the model is answering
        # the request rather than the contract. Paying for a third attempt buys the same paragraph.
        return None
    if _refusal_is_the_answer(record):
        # The request could not be met; naming that is the answer, and asking for a program
        # would be asking the teacher to stop being right.
        return None
    if record.error is not None:
        if record.error.get("code") == "truncated":
            return {"kind": "truncated"}
        if record.error.get("code") == "slice_error" and _print_repair_declared(case):
            return {
                "kind": "print_warning",
                "hard_warnings": [
                    "The slicer could not process the exported mesh: "
                    f"{record.error.get('message', 'unknown slicer error')}. "
                    "The model must export as one closed, manifold solid."
                ],
                "stability_warnings": [],
            }
        return None
    execution = record.execution
    if not execution.ok:
        error = execution.error or {}
        if error.get("code") in REPAIRABLE_EXECUTION_ERRORS:
            return _execution_feedback(error)
        return None
    if record.spec_check is not None and record.spec_check.status == "fail":
        return _spec_feedback(record.spec_check)
    failed_claims = [
        check.to_dict() for check in record.prompt_checks if check.status == "fail"
    ]
    if failed_claims:
        return {"kind": "claim_mismatch", "claims": failed_claims}
    failed_shapes = [check for check in record.archetype_checks if check.get("status") == "fail"]
    if failed_shapes:
        return {"kind": "shape_mismatch", "checks": failed_shapes}
    if (
        _print_repair_declared(case)
        and record.print_verdict is not None
        and record.print_verdict.get("print_ready") is False
    ):
        return _print_feedback(record.print_verdict, _earlier_defects(earlier))
    if can_retry and visual_critic is not None and execution.stl_path:
        critique = visual_critic(case, execution.to_dict(), Path(execution.stl_path))
        if critique:
            return {"kind": "visual_critique", "text": critique}
    return None


def _declined(response: TeacherResponse, program: str | None) -> bool:
    """Prose and no program: a decline, not a malformed reply.

    Distinguished from a truncated answer, which also has no program, by the finish reason. A reply
    that declined and a reply that ran out of tokens both fail the output contract, and repairing
    the second one is useful while repairing the first one asks the teacher to stop declining.
    """
    if program is not None or response.finish_reason == "length":
        return False
    text = response.content.strip()
    return bool(text) and "```" not in text


def _refusal_state(case: Case, response: TeacherResponse, program: str | None) -> dict | None:
    """The refusal record for an impossible request, or for a reply that declined anyway."""
    request = getattr(case, "request", None)
    expected = bool(request is not None and request.expects_refusal)
    observed = _declined(response, program)
    if not expected and not observed:
        return None
    return {
        "expected": expected,
        "observed": observed,
        "kind": None if request is None else request.impossible_kind,
    }


def _refusal_is_the_answer(record: AttemptRecord) -> bool:
    refusal = record.refusal or {}
    return bool(refusal.get("expected")) and bool(refusal.get("observed"))


def _attempt_outcome(case: Case, record: AttemptRecord) -> str:
    if _refusal_is_the_answer(record):
        return "success"
    if record.error is not None or not record.execution.ok:
        return "failed"
    if record.spec_check is not None and record.spec_check.status == "fail":
        return "failed"
    if any(check.status == "fail" for check in record.prompt_checks):
        return "failed"
    if any(check.get("status") == "fail" for check in record.archetype_checks):
        return "failed"
    if _print_required(case):
        verdict = record.print_verdict
        if not isinstance(verdict, dict) or verdict.get("print_ready") is not True:
            return "failed"
    return "success"


def append_attempt(path: Path, record: AttemptRecord) -> None:
    """Append one complete JSON line; the file is append-only evidence."""
    data = (json.dumps(record.to_dict(), sort_keys=True, allow_nan=False) + "\n").encode()
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        written = os.write(descriptor, data)
        if written != len(data):
            raise OSError(f"short write to {path}: {written} of {len(data)} bytes")
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def write_index(path: Path, payload: dict) -> None:
    """Replace the index atomically so no truncated JSON file can survive."""
    text = json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n"
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with temporary.open("w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _load_index(path: Path) -> dict | None:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path}: corrupt curation index: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path}: curation index must be a JSON object")
    return data


def _load_attempts(path: Path) -> list[AttemptRecord]:
    if not path.exists():
        return []
    records = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            data = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: corrupt attempt record: {exc}") from exc
        if not isinstance(data, dict):
            raise ValueError(f"{path}:{line_number}: attempt record must be a JSON object")
        if data.get("attempt") != len(records) + 1:
            raise ValueError(
                f"{path}:{line_number}: attempt number {data.get('attempt')!r} "
                f"is not {len(records) + 1}"
            )
        records.append(AttemptRecord.from_dict(data))
    return records


def _checkpoint_identity(
    attempts: Sequence[AttemptRecord], index: dict | None
) -> dict:
    """Return the prompt/spec hashes that produced the checkpointed attempts."""
    provenance = (index or {}).get("provenance") or {}
    first_metadata = attempts[0].metadata or {}
    prompt_hash = provenance.get("prompt_hash") or first_metadata.get("prompt_hash")
    if "spec_hash" in provenance:
        spec_hash = provenance["spec_hash"]
    else:
        spec_hash = first_metadata.get("spec_hash")
    return {"prompt_hash": prompt_hash, "spec_hash": spec_hash}


def _assert_checkpoint_identity(
    case: Case,
    attempts: Sequence[AttemptRecord],
    index: dict | None,
    prompt_hash: str,
    spec_hash: str | None,
) -> None:
    """Refuse to mix a resumed case with a different prompt or spec."""
    stored = _checkpoint_identity(attempts, index)
    for field, expected in (("prompt_hash", prompt_hash), ("spec_hash", spec_hash)):
        actual = stored[field]
        if actual != expected:
            raise ValueError(
                f"case {case.case_id!r} checkpoint {field} {actual!r} "
                f"does not match the requested {expected!r}"
            )


def _print_ready(verdict: dict | None) -> bool | None:
    if isinstance(verdict, dict):
        ready = verdict.get("print_ready")
        if isinstance(ready, bool):
            return ready
    return None


def index_payload(
    case: Case,
    *,
    attempts: Sequence[AttemptRecord],
    status: str,
    complete: bool,
    stop_reason: str,
    transport_error: str | None,
    transport_errors: list[dict],
    provenance: dict,
    case_dir: Path,
) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "case_id": case.case_id,
        "split": case.split,
        "tier": case.tier,
        "family": case.family,
        "status": status,
        "complete": complete,
        "stop_reason": stop_reason,
        "transport_error": transport_error,
        "transport_errors": transport_errors,
        "attempt_count": len(attempts),
        "attempts": [
            {
                "attempt": record.attempt,
                "run_id": record.run_id,
                "receipt": str(case_dir / "runs" / record.run_id / "receipt.json"),
                "code_hash": record.metadata.get("code_hash"),
                "created_at": record.created_at,
                "execution_ok": record.execution.ok,
                "spec_status": (
                    None if record.spec_check is None else record.spec_check.status
                ),
                "print_ready": _print_ready(record.print_verdict),
                "refusal": record.refusal,
                "archetype_checks": [
                    {"metric": check.get("metric"), "status": check.get("status")}
                    for check in record.archetype_checks
                ],
            }
            for record in attempts
        ],
        "provenance": {**provenance, "updated_at": _now()},
    }


def _result_from_index(
    case: Case, attempts: list[AttemptRecord], index: dict, index_path: Path
) -> CurationResult:
    declared = index.get("attempt_count")
    if isinstance(declared, int) and declared != len(attempts):
        raise ValueError(
            f"{index_path} records {declared} attempts but the checkpoint has {len(attempts)}"
        )
    return CurationResult(
        case_id=case.case_id,
        split=case.split,
        tier=case.tier,
        attempts=tuple(attempts),
        status=index.get("status", "failed"),
        complete=bool(index.get("complete")),
        stop_reason=index.get("stop_reason", "unknown"),
        transport_error=index.get("transport_error"),
        curation_path=index_path,
        provenance=index.get("provenance", {}),
    )


def _exceeds_bed(execution: ExecutionResult) -> bool:
    dfam = execution.dfam or {}
    return dfam.get("fits_bed") is False


def _bed_message(execution: ExecutionResult) -> str:
    dfam = execution.dfam or {}
    bbox = dfam.get("bbox_mm") or []
    bed = dfam.get("bed_mm") or []
    longest = max((value for value in bbox if isinstance(value, (int, float))), default=None)
    return (
        f"the part is {longest:.1f} mm on its longest side and the bed is "
        f"{' x '.join(f'{value:g}' for value in bed)} mm"
        if longest is not None and bed
        else "the part does not fit the printer bed"
    )


# One extrusion width of hinge, not a wall: below the profile's 0.8 mm wall floor and above the
# thickness at which PLA tears instead of bending.
LIVING_HINGE_FLOOR_MM = 0.4


def _wall_floor_for(case: Case) -> float | None:
    """The wall floor this request implies, or ``None`` for the profile default.

    A living hinge is a compliant mechanism whose leaf thickness is the whole design, so judging it
    against the minimum printable *wall* fails precisely the feature that was asked for. Everything
    else keeps the wall floor.
    """
    text = " ".join(part for part in (case.prompt, case.followup) if part).lower()
    return LIVING_HINGE_FLOOR_MM if "living hinge" in text else None


def execute_attempt(
    case: Case,
    response: TeacherResponse,
    feedback: dict | None,
    attempt_number: int,
    *,
    turn: int = 1,
    prompt: str | None = None,
    case_dir: Path,
    started_at: str,
    prompt_hash: str,
    spec_hash: str | None,
    teacher_settings: dict,
) -> AttemptRecord:
    run_id = f"harness-attempt-{attempt_number}"
    truncated = response.finish_reason == "length"
    try:
        program = extract_program(response.content)
    except OutputContractError:
        program = None
    code_hash = None if program is None else _sha256_text(program)
    metadata = {
        "arm": "curation",
        "case_id": case.case_id,
        "split": case.split,
        "tier": case.tier,
        "attempt": attempt_number,
        "run_id": run_id,
        "started_at": started_at,
        "prompt_hash": prompt_hash,
        "spec_hash": spec_hash,
        "code_hash": code_hash,
        **({"agent": response.agent} if getattr(response, "agent", None) else {}),
        **teacher_settings,
    }
    saved = run_program(
        response.content,
        prompt=case.prompt,
        results_dir=case_dir,
        metadata=metadata,
        slice_part=False,
        max_attempts=1,
        typed=True,
        model_output=True,
        run_id=run_id,
        min_wall_mm=_wall_floor_for(case),
    )
    execution = saved["execution"]
    spec_check = None
    if case.spec is not None and execution.ok:
        spec_check = check_spec(case.spec, execution.measurement)

    prompt_checks = ()
    archetype_checks: tuple[dict, ...] = ()
    if case.spec is None and execution.ok and execution.measurement:
        # The text a turn answers is the text its claims come from. Reading turn one's prompt on
        # turn two checked a revision against the size it was asked to abandon.
        answered = case.followup if (turn == 2 and case.followup) else case.prompt
        prompt_checks = check_expectations(extract_expectations(answered), execution.measurement)
        request = getattr(case, "request", None)
        if request is not None and turn == 2:
            asked_for = request.revised_dimensions
            source = f"{request.change_mm} mm {request.change}"
            if asked_for is None and request.revised_rough_size is not None:
                asked_for = (request.revised_rough_size,)
                source = f"{request.revised_rough_size} mm across"
            if asked_for is not None:
                # The harness knows the answer, so it is judged tightly, and the loose band on the
                # same axis is dropped rather than reported twice with two verdicts.
                prompt_checks = tuple(
                    check
                    for check in prompt_checks
                    if check.expectation.kind != "longest_dimension"
                ) + check_expectations(
                    (revised_expectation(asked_for, source),), execution.measurement
                )
        if request is not None:
            archetype_checks = tuple(
                evaluate(checks_for(classify_object(request.object)), execution.measurement)
            )

    print_verdict = None
    error = None
    if truncated and program is None:
        # A reply cut off at the token ceiling has no closing fence, so the contract check reports
        # a malformed block. Recording that as contract_violation tells the teacher to fix its
        # formatting and sends it back to truncate identically, and the error histogram blames
        # the model for a budget the harness set.
        error = {
            "code": "truncated",
            "message": f"reply hit the {response.usage.get('completion_tokens', '?')} token limit",
        }
    if error is None and execution.ok and (spec_check is None or spec_check.status != "fail"):
        try:
            receipt = slice_existing_run(case_dir, run_id)
            print_verdict = receipt.get("print_verdict")
        except (FileNotFoundError, OSError) as exc:
            # The slicer could not run at all: no geometry was judged, so this is not evidence
            # about the part and must not be fed back as "your mesh is not manifold".
            error = {
                "code": "slicer_unavailable",
                "message": f"{type(exc).__name__}: {exc}",
            }
        except Exception as exc:  # noqa: BLE001 - a slicer failure is attempt evidence
            if _exceeds_bed(execution):
                # The slicer produced nothing because the part is larger than the bed, which is a
                # fact about the part and not a mesh defect. Reporting it as a slice error sent the
                # teacher "your mesh is not manifold", which is both untrue and unrepairable.
                error = {"code": "exceeds_bed", "message": _bed_message(execution)}
            else:
                error = {"code": "slice_error", "message": f"{type(exc).__name__}: {exc}"}
    return AttemptRecord(
        attempt=attempt_number,
        turn=turn,
        run_id=run_id,
        prompt=case.prompt if prompt is None else prompt,
        feedback=feedback,
        response=response.content,
        program=program,
        execution=execution,
        spec_check=spec_check,
        print_verdict=print_verdict,
        usage=response.usage,
        latency_s=response.latency_s,
        finish_reason=response.finish_reason,
        error=error,
        created_at=_now(),
        metadata=metadata,
        prompt_checks=prompt_checks,
        archetype_checks=archetype_checks,
        refusal=_refusal_state(case, response, program),
    )


def _pinned(teacher: Teacher, session_id: str) -> Teacher:
    """Pin a client that supports it to one conversation; leave a plain teacher alone.

    A case is one conversation: the first attempt and every repair attempt after it read the same
    system prompt. Session affinity keeps them on the provider key that served the first, so the
    prefix is a cache read rather than a fresh prompt priced again on each attempt. A teacher that
    does not offer affinity (a fake in a test, a local server) is used as it comes.
    """
    pin = getattr(teacher, "with_session", None)
    if pin is None:
        return teacher
    return pin(session_id)


def _conversation(
    case: Case, attempts: list[AttemptRecord], turn: int
) -> tuple[str, tuple[tuple[str, str], ...]]:
    """The prompt this turn answers and the exchange it continues.

    The follow-up is meaningless alone: "make it 15 mm taller" needs the part it refers to. The
    teacher sees its own accepted program from turn one, exactly as a user would be looking at it.
    """
    if turn == 1 or not case.followup:
        return case.prompt, ()
    accepted = [record for record in attempts if record.turn == 1 and record.program]
    history: list[tuple[str, str]] = [("user", case.prompt)]
    if accepted:
        history.append(("assistant", accepted[-1].program))
    return case.followup, tuple(history)


def curate_case(
    case: Case,
    teacher: Teacher,
    *,
    results_dir: Path,
    max_attempts: int = 3,
    visual_critic: VisualCritic = None,
    resume: bool = False,
) -> CurationResult:
    """Curate one development case with checkpointed offline repair attempts.

    ``teacher`` supplies ``complete(prompt, feedback, program=None)``. The loop
    never re-calls an attempt already present in ``attempts.jsonl``. A case is
    complete unless the teacher failed before a response arrived; pass
    ``resume=True`` to continue such a case. The frozen eval split is rejected
    here rather than by CLI convention.
    """
    teacher = _pinned(teacher, case.case_id)
    if case.split not in CURATABLE_SPLITS:
        raise ValueError(
            f"case {case.case_id!r} has split {case.split!r}; curation accepts "
            f"{', '.join(sorted(CURATABLE_SPLITS))}"
        )
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    case_dir = Path(results_dir) / "runs" / case.case_id
    attempts_path = case_dir / ATTEMPTS_FILE
    index_path = case_dir / INDEX_FILE
    prompt_hash = _sha256_text(case.prompt)
    spec_hash = None if case.spec is None else _spec_hash(case.spec)

    if resume:
        index = _load_index(index_path)
        attempts = _load_attempts(attempts_path)
        if attempts:
            _assert_checkpoint_identity(case, attempts, index, prompt_hash, spec_hash)
        if index is not None and index.get("complete"):
            return _result_from_index(case, attempts, index, index_path)
    else:
        if index_path.exists() or (attempts_path.exists() and attempts_path.stat().st_size > 0):
            raise FileExistsError(
                f"{case_dir} already has curation evidence; pass resume=True to continue"
            )
        index = None
        attempts = []

    case_dir.mkdir(parents=True, exist_ok=True)
    teacher_settings = _teacher_settings(teacher)
    provenance = {
        "case_id": case.case_id,
        "split": case.split,
        "tier": case.tier,
        "prompt_hash": prompt_hash,
        "spec_hash": spec_hash,
        "teacher": type(teacher).__name__,
        **teacher_settings,
        "created_at": (index or {}).get("provenance", {}).get("created_at") or _now(),
    }
    transport_errors = list((index or {}).get("transport_errors", []))
    status = "running"
    stop_reason = "in_progress"
    transport_error: str | None = None
    final_status = "failed"
    complete = False
    try:
        attempt_number = len(attempts) + 1
        turn = attempts[-1].turn if attempts else 1
        total_turns = 2 if case.followup else 1
        spent = sum(
            1 for record in attempts if record.turn == turn and not _is_truncated(record)
        )
        truncations = sum(
            1 for record in attempts if record.turn == turn and _is_truncated(record)
        )
        next_feedback = (
            _feedback_for(
                case,
                attempts[-1],
                can_retry=spent < max_attempts,
                visual_critic=visual_critic,
                earlier=[
                    record for record in attempts[:-1] if record.turn == attempts[-1].turn
                ],
            )
            if attempts
            else None
        )
        while True:
            turn_prompt, history = _conversation(case, attempts, turn)
            previous = (
                attempts[-1].response
                if attempts and attempts[-1].turn == turn
                else None
            )
            started_at = _now()
            try:
                response = teacher.complete(
                    turn_prompt,
                    next_feedback,
                    previous,
                    **({"history": history} if history else {}),
                )
            except TeacherError as exc:
                text = f"{type(exc).__name__}: {exc}"
                transport_error = text
                transport_errors.append({"at": _now(), "error": text})
                status = "transport_error"
                stop_reason = "teacher_error"
                break
            record = execute_attempt(
                case,
                response,
                next_feedback,
                attempt_number,
                turn=turn,
                prompt=turn_prompt,
                case_dir=case_dir,
                started_at=started_at,
                prompt_hash=prompt_hash,
                spec_hash=spec_hash,
                teacher_settings=teacher_settings,
            )
            attempts.append(record)
            append_attempt(attempts_path, record)
            write_index(
                index_path,
                index_payload(
                    case,
                    attempts=attempts,
                    status="running",
                    complete=False,
                    stop_reason="in_progress",
                    transport_error=None,
                    transport_errors=transport_errors,
                    provenance=provenance,
                    case_dir=case_dir,
                ),
            )
            spent += 0 if _is_truncated(record) else 1
            next_feedback = _feedback_for(
                case,
                record,
                can_retry=spent < max_attempts,
                visual_critic=visual_critic,
                earlier=[
                    earlier for earlier in attempts[:-1] if earlier.turn == record.turn
                ],
            )
            if next_feedback is None:
                status = _attempt_outcome(case, record)
                if status == "success" and turn < total_turns:
                    # The part is built; now the change it was asked for. A fresh budget, because
                    # the follow-up is a second request rather than a repair of the first.
                    turn += 1
                    spent = 0
                    truncations = 0
                    attempt_number += 1
                    continue
                stop_reason = "success" if status == "success" else "non_retryable_error"
                break
            if _is_truncated(record):
                # A reply cut off at the token ceiling says nothing about whether the model can do
                # the job, so it gets its attempt back. Two such retries and the case is spending
                # money on a runaway, not on a repair.
                truncations += 1
                if truncations > MAX_TRUNCATION_RETRIES:
                    status = _attempt_outcome(case, record)
                    stop_reason = "attempts_exhausted"
                    break
                attempt_number += 1
                continue
            if spent >= max_attempts:
                status = _attempt_outcome(case, record)
                if status == "success" and next_feedback is not None:
                    # A repair was still owed when the budget ran out: the case did not pass,
                    # it just stopped being retried.
                    status = "failed"
                stop_reason = "success" if status == "success" else "attempts_exhausted"
                break
            attempt_number += 1
    finally:
        interrupted = status == "running"
        final_status = "failed" if interrupted else status
        complete = not interrupted and final_status != "transport_error"
        if interrupted:
            stop_reason = "interrupted"
        write_index(
            index_path,
            index_payload(
                case,
                attempts=attempts,
                status=final_status,
                complete=complete,
                stop_reason=stop_reason,
                transport_error=transport_error,
                transport_errors=transport_errors,
                provenance=provenance,
                case_dir=case_dir,
            ),
        )

    return CurationResult(
        case_id=case.case_id,
        split=case.split,
        tier=case.tier,
        attempts=tuple(attempts),
        status=final_status,
        complete=complete,
        stop_reason=stop_reason,
        transport_error=transport_error,
        curation_path=index_path,
        provenance=provenance,
    )


@dataclass(frozen=True)
class SweepResult:
    """Outcome of curating several cases, including what the halt rule refused."""

    results: tuple[CurationResult, ...]
    skipped: tuple[str, ...]
    halted: bool
    halt_reason: str | None
    errors: tuple[tuple[str, str], ...] = ()


def link_assembly(
    first: CurationResult,
    second: CurationResult,
    *,
    output: Path | None = None,
) -> dict:
    """Judge two curated parts as one assembly and write the verdict beside the second case.

    A pair is only judged when both parts reached a printable-ish final attempt; anything else is
    ``assembly_unverifiable`` with the reason, because "we could not build part A" is not a
    statement about whether the two fit.
    """
    verdict = _assembly_verdict(first, second)
    destination = (
        Path(output) if output is not None else second.curation_path.parent / "assembly.json"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "case_ids": [first.case_id, second.case_id],
        "created_at": _now(),
        **verdict,
    }
    destination.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def _final_step(result: CurationResult) -> Path | None:
    for record in reversed(result.attempts):
        if record.execution.ok and record.execution.step_path:
            return Path(record.execution.step_path)
    return None


def _assembly_verdict(first: CurationResult, second: CurationResult) -> dict:
    from partcraft.assembly import assembly_check

    shape_a, shape_b = _final_step(first), _final_step(second)
    missing = [
        result.case_id
        for result, step in ((first, shape_a), (second, shape_b))
        if step is None
    ]
    if missing:
        return {
            "status": "assembly_unverifiable",
            "reason": "missing_part",
            "detail": f"no successful attempt with a STEP file for {', '.join(missing)}",
        }
    if not (shape_a.is_file() and shape_b.is_file()):
        return {
            "status": "assembly_unverifiable",
            "reason": "missing_step_file",
            "detail": f"{shape_a.name} or {shape_b.name} is absent",
        }

    import cadquery as cq

    from partcraft.measure import measure_solid

    part_a = cq.importers.importStep(str(shape_a)).val()
    part_b = cq.importers.importStep(str(shape_b)).val()
    return assembly_check(part_a, part_b, measure_solid(part_a), measure_solid(part_b))


def curate_cases(
    cases: Sequence[Case],
    teacher: Teacher,
    *,
    results_dir: Path,
    max_attempts: int = 3,
    visual_critic: VisualCritic = None,
    resume: bool = False,
    max_workers: int = 1,
    stop_after_transport_failures: int = 3,
) -> SweepResult:
    """Curate cases through a bounded worker pool, halting on a dead endpoint.

    Concurrency is what turns a 36,000-generation sweep from days into hours, and it is also
    what turns a broken endpoint into a spent budget: every worker keeps calling a dead host
    until the pool drains. ``stop_after_transport_failures`` halts submission after that many
    consecutive per-case transport failures, leaving the remaining cases untouched so a later
    ``resume=True`` run picks them up. A success resets the counter.

    Results come back in input order regardless of completion order, and each case still
    checkpoints into its own directory, so workers never share writable state.
    """
    if max_workers < 1:
        raise ValueError("max_workers must be at least 1")
    if stop_after_transport_failures < 1:
        raise ValueError("stop_after_transport_failures must be at least 1")

    ordered = list(cases)
    pending = enumerate(ordered)
    halt = threading.Event()
    lock = threading.Lock()
    collected: dict[int, CurationResult] = {}
    errors: list[tuple[str, str]] = []
    consecutive = 0
    halt_reason: str | None = None

    def worker() -> None:
        nonlocal consecutive, halt_reason
        while True:
            with lock:
                if halt.is_set():
                    return
                try:
                    _, case = next(pending)
                except StopIteration:
                    return
            try:
                result = curate_case(
                    case,
                    teacher,
                    results_dir=results_dir,
                    max_attempts=max_attempts,
                    visual_critic=visual_critic,
                    resume=resume,
                )
            except Exception as exc:  # noqa: BLE001 - a lost case must be reported, not dropped
                # ThreadPoolExecutor does not re-raise worker exceptions and the futures here are
                # never inspected, so an uncaught failure silently removes the case from the
                # sweep while the process exits zero.
                with lock:
                    errors.append((case.case_id, f"{type(exc).__name__}: {exc}"))
                    collected.pop(index_of[id(case)], None)
                continue
            with lock:
                collected[index_of[id(case)]] = result
                if result.transport_error:
                    consecutive += 1
                    if consecutive >= stop_after_transport_failures:
                        halt_reason = (
                            f"{consecutive} consecutive transport failures; "
                            f"stopped after {case.case_id}"
                        )
                        halt.set()
                else:
                    consecutive = 0

    index_of = {id(case): position for position, case in enumerate(ordered)}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        for _ in range(min(max_workers, len(ordered))):
            pool.submit(worker)

    results = tuple(collected[position] for position in sorted(collected))
    done = {result.case_id for result in results}
    skipped = tuple(case.case_id for case in ordered if case.case_id not in done)
    return SweepResult(
        results=results,
        skipped=skipped,
        halted=halt_reason is not None,
        halt_reason=halt_reason,
        errors=tuple(errors),
    )


# The teacher is the offline model that writes training transcripts. It is not the model the
# dashboard serves: that one is the runtime product, with its own budget and its own failure mode,
# and pointing curation at a cloud teacher must not silently repoint the app. Teacher settings
# therefore have their own names, and fall back to the runtime ones so one checkout describes both.
# COHERE_API_KEY stays last because earlier runs used it and its transcripts are still on disk.
_TEACHER_ENV: dict[str, tuple[str, ...]] = {
    "endpoint": ("PARTCRAFT_TEACHER_BASE_URL", "PARTCRAFT_MODEL_BASE_URL"),
    "model": ("PARTCRAFT_TEACHER_MODEL", "PARTCRAFT_MODEL"),
    "api_key": (
        "PARTCRAFT_TEACHER_API_KEY",
        "PARTCRAFT_MODEL_API_KEY",
        "COHERE_API_KEY",
    ),
}


def _teacher_from_env(name: str) -> str | None:
    """The first non-empty teacher setting the environment provides, or None."""
    for variable in _TEACHER_ENV[name]:
        value = os.environ.get(variable)
        if value:
            return value
    return None


def _timeout_from_env() -> int:
    """Read the documented per-request budget, ignoring an unparseable value."""
    for variable in ("PARTCRAFT_TEACHER_TIMEOUT_SECONDS", "PARTCRAFT_MODEL_TIMEOUT_SECONDS"):
        raw = os.environ.get(variable)
        if not raw:
            continue
        try:
            return int(raw)
        except ValueError:
            continue
    return 1200


def _parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="curate_dataset",
        description="Curate development cases, print the pilot plan, or write the pilot report.",
    )
    parser.add_argument("--cases", type=Path, help="JSONL case file.")
    parser.add_argument("--results-dir", type=Path, help="Curation root directory.")
    parser.add_argument("--model", help="Teacher model identifier.")
    parser.add_argument("--endpoint", help="OpenAI-compatible endpoint.")
    parser.add_argument("--resume", action="store_true", help="Continue interrupted cases.")
    parser.add_argument("--max-attempts", type=int, default=3, help="Attempts per case.")
    parser.add_argument(
        "--max-workers",
        type=int,
        default=1,
        help="Concurrent cases. Throughput is bounded by the endpoint, not by this number.",
    )
    parser.add_argument(
        "--stop-after-transport-failures",
        type=int,
        default=3,
        help="Halt submission after this many consecutive per-case transport failures.",
    )
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=20261127)
    parser.add_argument("--max-tokens", type=int, default=65536)
    parser.add_argument("--reasoning-effort", default=None)
    parser.add_argument(
        "--timeout",
        type=int,
        default=None,
        help=(
            "Per-request seconds. With --stream this is the read timeout on the next chunk, so a "
            "stalled gateway fails fast instead of holding a worker for the whole budget. "
            "Defaults to PARTCRAFT_TEACHER_TIMEOUT_SECONDS, then 1200."
        ),
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help=(
            "Request server-sent events and reassemble the reply. Use for gateways that park long "
            "non-streaming requests in a queue and return nothing until they finish."
        ),
    )
    parser.add_argument(
        "--print-constraints",
        action="store_true",
        help="Opt in to printer guidance in the teacher prompt.",
    )
    parser.add_argument(
        "--pilot-plan",
        action="store_true",
        help="Print the deterministic 100-request pilot plan and exit.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the pilot plan without constructing a teacher and exit.",
    )
    parser.add_argument(
        "--pilot-report",
        action="store_true",
        help="Write summary.json and measured Markdown tables from pilot results.",
    )
    parser.add_argument("--summary-out", type=Path, default=None)
    parser.add_argument("--doc-out", type=Path, default=None)
    args = parser.parse_args(argv)
    # A flag wins; otherwise the environment. Without this, a configured checkout still needed the
    # endpoint, the model and an export repeated from memory on every run.
    for attr in ("endpoint", "model"):
        if getattr(args, attr) is None:
            setattr(args, attr, _teacher_from_env(attr))
    if args.pilot_report:
        for name, attr in (("--cases", "cases"), ("--results-dir", "results_dir")):
            if getattr(args, attr) is None:
                parser.error(f"{name} is required with --pilot-report")
    elif not (args.pilot_plan or args.dry_run):
        for name, attr in (
            ("--cases", "cases"),
            ("--results-dir", "results_dir"),
            ("--model", "model"),
            ("--endpoint", "endpoint"),
        ):
            if getattr(args, attr) is None:
                parser.error(f"the following arguments are required: {name}")
    return args


def main(argv: Sequence[str] | None = None) -> int:
    """Run the curation loop, print the pilot plan, or write the pilot report."""
    args = _parse_args(argv)
    if args.pilot_plan or args.dry_run:
        print(json.dumps(build_pilot_plan(), indent=2, sort_keys=True))
        return 0
    if args.pilot_report:
        cases = load_cases(args.cases)
        validate_cases(cases)
        records = load_pilot_records(args.results_dir, cases)
        summary_path = args.summary_out or args.results_dir / "summary.json"
        doc_path = args.doc_out or Path("docs/research/teacher-pilot.md")
        summary = write_pilot_report(
            records,
            summary_path=summary_path,
            doc_path=doc_path,
        )
        print(f"pilot report: gate_passed={summary['gate_passed']} -> {summary_path}")
        return 0

    cases = load_cases(args.cases)
    validate_cases(cases, splits=tuple(sorted(CURATABLE_SPLITS)))
    teacher = TeacherClient(
        TeacherConfig(
            endpoint=args.endpoint,
            model=args.model,
            temperature=args.temperature,
            seed=args.seed,
            max_tokens=args.max_tokens,
            reasoning_effort=args.reasoning_effort,
            print_constraints=args.print_constraints,
            api_key=_teacher_from_env("api_key"),
            timeout_s=args.timeout if args.timeout is not None else _timeout_from_env(),
            stream=args.stream,
        )
    )
    sweep = curate_cases(
        cases,
        teacher,
        results_dir=args.results_dir,
        max_attempts=args.max_attempts,
        max_workers=args.max_workers,
        stop_after_transport_failures=args.stop_after_transport_failures,
        resume=args.resume,
    )
    for result in sweep.results:
        print(f"{result.case_id}: {result.status} ({len(result.attempts)} attempts)")
    if sweep.halted:
        print(f"halted: {sweep.halt_reason}")
    for case_id, message in sweep.errors:
        print(f"error: {case_id}: {message}", file=sys.stderr)
    for case_id in sweep.skipped:
        print(f"skipped: {case_id}")
    if sweep.halted or sweep.errors or sweep.skipped:
        return 1
    transport_failures = sum(1 for result in sweep.results if result.transport_error)
    return 1 if transport_failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
