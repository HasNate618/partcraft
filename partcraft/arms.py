"""Run one model arm over a case bank and write the records the report reads.

An arm is one configuration of a model answering every case once. It is deliberately not curation:
curation may repair, ask again, and spend turns, which is how training data gets made but not how a
comparison gets made. A case here is one request answered once, judged by the same deterministic
checks either way, so base and tuned differ only in the model.

The records are the ones ``partcraft.curation`` writes, imported rather than reimplemented: a report
that reads one shape and a runner that writes another is how a comparison quietly stops comparing.
"""

from __future__ import annotations

import dataclasses
import json
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from partcraft.curation import (
    ATTEMPTS_FILE,
    INDEX_FILE,
    _now,
    append_attempt,
    execute_attempt,
    index_payload,
    write_index,
)
from partcraft.evaluation import Case
from partcraft.teacher import TeacherClient, TeacherError

Generate = Callable[[str], object]


@dataclasses.dataclass(frozen=True)
class Arm:
    """One model, one endpoint, one set of generation settings."""

    name: str
    endpoint: str
    model: str
    max_tokens: int = 65536
    reasoning_effort: str | None = None
    extra_body: dict | None = None

    def settings(self) -> dict:
        settings = {
            "arm": self.name,
            "endpoint": self.endpoint,
            "model": self.model,
            "max_tokens": self.max_tokens,
        }
        if self.reasoning_effort is not None:
            settings["reasoning_effort"] = self.reasoning_effort
        if self.extra_body is not None:
            settings["extra_body"] = self.extra_body
        return settings


def run_case(
    case: Case,
    generate: Generate,
    results_dir: Path,
    *,
    settings: dict,
    resume: bool = False,
) -> dict:
    """Answer one case once and write its index, attempts, and receipt."""
    case_dir = Path(results_dir) / "runs" / case.case_id
    index_path = case_dir / INDEX_FILE
    attempts_path = case_dir / ATTEMPTS_FILE
    if resume and index_path.is_file():
        existing = json.loads(index_path.read_text(encoding="utf-8"))
        if existing.get("complete") is True:
            return existing
    case_dir.mkdir(parents=True, exist_ok=True)
    if attempts_path.exists() and attempts_path.stat().st_size and not resume:
        raise FileExistsError(f"{attempts_path}: pass resume=True to continue this case")

    started_at = _now()
    transport_error = None
    try:
        response = generate(case.prompt)
    except TeacherError as exc:
        transport_error = f"{type(exc).__name__}: {exc}"
        payload = index_payload(
            case,
            attempts=(),
            status="transport_error",
            complete=True,
            stop_reason="teacher_error",
            transport_error=transport_error,
            transport_errors=[{"at": _now(), "error": transport_error}],
            provenance=settings,
            case_dir=case_dir,
        )
        write_index(index_path, payload)
        return payload

    record = execute_attempt(
        case,
        response,
        None,  # no feedback: an arm answers the request, it is not told what was wrong
        1,
        turn=1,
        prompt=case.prompt,
        case_dir=case_dir,
        started_at=started_at,
        prompt_hash=_hash(case.prompt),
        spec_hash=(
            None
            if case.spec is None
            else _hash(json.dumps(case.spec.to_dict(), sort_keys=True))
        ),
        teacher_settings=settings,
    )
    append_attempt(attempts_path, record)
    status = "success" if record.execution.ok else "failed"
    payload = index_payload(
        case,
        attempts=[record],
        status=status,
        complete=True,
        stop_reason="answered",
        transport_error=None,
        transport_errors=[],
        provenance=settings,
        case_dir=case_dir,
    )
    write_index(index_path, payload)
    return payload


def _hash(text: str) -> str:
    import hashlib

    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def run_arm(
    cases: Sequence[Case],
    generate: Generate,
    results_dir: Path,
    *,
    settings: dict,
    workers: int = 1,
    resume: bool = False,
    on_done: Callable[[int, int, dict], None] | None = None,
) -> dict[str, int]:
    """Answer every case with one arm and report how the arm did."""
    results_dir = Path(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    tallies: dict[str, int] = {}
    done = 0
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {
            pool.submit(
                run_case, case, generate, results_dir, settings=settings, resume=resume
            ): case
            for case in cases
        }
        for future in futures:
            case = futures[future]
            try:
                payload = future.result()
            except Exception as error:  # one bad case must not end an arm
                payload = {"status": "error", "error": repr(error)[:200], "case_id": case.case_id}
            status = str(payload.get("status", "unknown"))
            tallies[status] = tallies.get(status, 0) + 1
            done += 1
            if on_done is not None:
                on_done(done, len(cases), payload)
    return tallies


def teacher_for(arm: Arm, api_key: str | None) -> TeacherClient:
    """The client an arm speaks through."""
    from partcraft.teacher import TeacherConfig

    return TeacherClient(
        TeacherConfig(
            endpoint=arm.endpoint,
            model=arm.model,
            api_key=api_key,
            max_tokens=arm.max_tokens,
            reasoning_effort=arm.reasoning_effort,
            extra_body=arm.extra_body,
        )
    )


def generate_with(teacher: TeacherClient) -> Generate:
    """A one-argument generator, which is all an arm is allowed to do."""

    def generate(prompt: str):
        # An arm sends the request and nothing else: no feedback, no previous program.
        return teacher.complete(prompt, None)

    return generate
