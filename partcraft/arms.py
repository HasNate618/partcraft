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
import threading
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
from partcraft.teacher import TeacherClient, TeacherError, TeacherResponse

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
    # Decoding is part of the arm's identity: two arms compared under different sampling settings
    # are not a controlled experiment, and the difference is invisible in the scores.
    temperature: float = 0.0
    top_p: float = 1.0
    repetition_penalty: float | None = None
    enable_thinking: bool = False
    max_attempts: int = 1

    def settings(self) -> dict:
        settings = {
            "arm": self.name,
            "endpoint": self.endpoint,
            "model": self.model,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "enable_thinking": self.enable_thinking,
            "max_attempts": self.max_attempts,
        }
        if self.repetition_penalty is not None:
            settings["repetition_penalty"] = self.repetition_penalty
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
    max_attempts: int = 1,
    repair=None,
) -> dict:
    """Answer one case, repairing up to ``max_attempts`` times, and write its index and attempts.

    With ``max_attempts > 1`` and a ``repair`` callable, a failed attempt is handed back with the
    complaint the kernel produced (see ``partcraft.repair``). The attempt records are the same shape
    whether one attempt or three happened, so a repair arm is scored by the same report as a
    single-shot arm -- on its final answer.
    """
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

    prompt = case.prompt
    records: list = []
    started_at = _now()
    transport_error = None
    try:
        response = generate(prompt)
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

    for attempt in range(1, max(1, max_attempts) + 1):
        record = execute_attempt(
            case,
            response,
            None,  # the complaint, if any, is appended to the prompt by ``repair`` below
            attempt,
            turn=1,
            prompt=prompt,
            case_dir=case_dir,
            started_at=started_at,
            prompt_hash=_hash(prompt),
            spec_hash=(
                None
                if case.spec is None
                else _hash(json.dumps(case.spec.to_dict(), sort_keys=True))
            ),
            teacher_settings=settings,
        )
        append_attempt(attempts_path, record)
        records.append(record)
        # Executing is not being right. The loop used to stop the moment the kernel accepted the
        # program, so a case that ran but missed its stated dimensions, its shape checks or the
        # print check was never repaired -- and ``repair``'s dimension and print feedback was dead
        # code. Whether there is anything left to fix is ``repair``'s question, not the kernel's.
        if repair is None or attempt >= max_attempts:
            break
        prompt = repair(case, records)
        if prompt is None:
            break
        try:
            response = generate(prompt)
        except TeacherError as exc:
            transport_error = f"{type(exc).__name__}: {exc}"
            break
    record = records[-1]
    status = "success" if record.execution.ok else "failed"
    payload = index_payload(
        case,
        attempts=records,
        status=status,
        complete=True,
        stop_reason="answered" if len(records) == 1 else "repaired",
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
    max_attempts: int = 1,
    repair=None,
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
                run_case,
                case,
                generate,
                results_dir,
                settings=settings,
                resume=resume,
                max_attempts=max_attempts,
                repair=repair,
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
            # Decoding settings are part of the arm's identity. They were recorded on every result
            # and never sent: TeacherConfig defaults to 0.2, so every arm decoded at 0.2 while its
            # arm.json claimed 0.0, and single-shot arms were compared against repair arms under
            # different sampling. The measurement is only controlled if the request carries them.
            temperature=arm.temperature,
            max_tokens=arm.max_tokens,
            reasoning_effort=arm.reasoning_effort,
            extra_body=_server_body(arm),
        )
    )


def _server_body(arm: Arm) -> dict | None:
    """The sampling switches that live in the request body rather than in the client config."""
    body = dict(arm.extra_body or {})
    body.setdefault("top_p", arm.top_p)
    if arm.repetition_penalty is not None:
        body.setdefault("repetition_penalty", arm.repetition_penalty)
    template = dict(body.get("chat_template_kwargs") or {})
    template.setdefault("enable_thinking", arm.enable_thinking)
    body["chat_template_kwargs"] = template
    return body


def _last_content(messages: list[dict]) -> str:
    """The model's final words, so a refusal is scored as a refusal rather than as silence."""
    for message in reversed(messages):
        if message.get("role") == "assistant" and str(message.get("content") or "").strip():
            return str(message["content"])
    return ""


def generate_with_agent(teacher, *, max_calls: int = 4) -> Generate:
    """A generator that runs the tool-calling loop and hands back its final program.

    The scored object stays the same: one response per case, executed and judged by the same
    kernel. What changes is how the model got there -- it may call build and edit, and the harness
    answers with the verdict, exactly as the training transcripts do.
    """

    def generate(prompt: str):
        return _run_agent_case(teacher, prompt, max_calls)

    return generate


def _run_agent_case(teacher, prompt: str, max_calls: int) -> TeacherResponse:
    """One agent-loop conversation against one endpoint, shaped for the scorer."""
    from partcraft.agent_arms import run_conversation  # noqa: PLC0415 - needs cadquery

    result = run_conversation(
        lambda messages, tools: teacher.chat(messages, tools=tools),
        prompt,
        max_calls=max_calls,
    )
    # The program left ``resolve`` unfenced, and everything downstream expects one fenced block:
    # ``extract_program`` rejects raw Python, so handing it back as-is scores every case as a
    # contract violation. A case with no program keeps the model's own words, because a refusal
    # is a reply and an empty string is not.
    if result.program:
        content = f"```python\n{result.program}\n```"
        reason = "stop"
    else:
        content = _last_content(result.messages)
        reason = "agent_no_program"
    # Token totals are summed across turns, because this response stands for the whole case. The
    # per-turn detail (and with it whether a case died at the thinking cap or the slot context)
    # travels beside them: without it a case total cannot tell the three failure modes apart.
    prompt_tokens = sum(t.get("prompt_tokens") or 0 for t in result.turns)
    completion_tokens = sum(t.get("completion_tokens") or 0 for t in result.turns)
    usage = {"total_tokens": result.tool_tokens}
    if prompt_tokens or completion_tokens:
        usage["prompt_tokens"] = prompt_tokens
        usage["completion_tokens"] = completion_tokens
    agent = {
        "stopped": result.stopped,
        "scored": result.scored,
        "calls": result.calls,
        "max_calls": max_calls,
        "builds": result.builds,
        "edits": result.edits,
        "first_pass_call": result.first_pass_call,
        "turns": result.turns,
    }
    return TeacherResponse(
        content=content,
        usage=usage,
        latency_s=0.0,
        finish_reason=reason,
        seed_sent=False,
        agent=agent,
    )


def generate_with(teacher: TeacherClient) -> Generate:
    """A one-argument generator, which is all an arm is allowed to do."""

    def generate(prompt: str):
        # An arm sends the request and nothing else: no feedback, no previous program.
        return teacher.complete(prompt, None)

    return generate


class EndpointPool:
    """Least-busy dispatch over identical servers, so the next free card takes the next case.

    The alternative is a static split of the bank across servers, which idles whichever card drew
    the shorter cases while the other is still finishing its half. Dispatching per case from one
    queue means a server's share is decided by how fast it actually answers. Every endpoint in the
    pool must serve the same weights under the same settings -- the pool changes *where* a case
    runs, never *how* it is answered, so the arm's identity is unchanged and ``arm.json`` records
    the whole list.
    """

    def __init__(self, teachers: Sequence) -> None:
        if not teachers:
            raise ValueError("an endpoint pool with no endpoints can answer nothing")
        self._teachers = list(teachers)
        self._inflight = [0] * len(self._teachers)
        self._lock = threading.Lock()

    def acquire(self) -> tuple[int, object]:
        """Claim the least-busy endpoint. The caller must ``release`` it, even on error."""
        with self._lock:
            index = min(range(len(self._inflight)), key=self._inflight.__getitem__)
            self._inflight[index] += 1
            return index, self._teachers[index]

    def release(self, index: int) -> None:
        with self._lock:
            self._inflight[index] -= 1

    def snapshot(self) -> list[int]:
        """In-flight counts per endpoint, for tests and progress reporting."""
        with self._lock:
            return list(self._inflight)

    def __len__(self) -> int:
        return len(self._teachers)


def generate_with_pool(teachers: Sequence) -> Generate:
    """``generate_with`` over several identical endpoints, least-busy first."""
    pool = EndpointPool(teachers)

    def generate(prompt: str):
        index, teacher = pool.acquire()
        try:
            return teacher.complete(prompt, None)
        finally:
            pool.release(index)

    generate.pool = pool  # type: ignore[attr-defined]
    return generate


def generate_with_agent_pool(teachers: Sequence, *, max_calls: int = 4) -> Generate:
    """Agent loop over several identical endpoints.

    A case's whole conversation stays on the one endpoint it started on: switching servers
    mid-conversation would throw away the prefix cache and re-prefill on every tool turn, and the
    tool state is per-conversation. Dispatch is per case, at conversation start.
    """
    pool = EndpointPool(teachers)

    def generate(prompt: str):
        index, teacher = pool.acquire()
        try:
            return _run_agent_case(teacher, prompt, max_calls)
        finally:
            pool.release(index)

    generate.pool = pool  # type: ignore[attr-defined]
    return generate
