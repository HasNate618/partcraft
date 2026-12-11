"""Least-busy dispatch over identical endpoints: the next free server takes the next case.

This replaces a static split of the bank across servers. A static half idles whichever card drew
the shorter cases; a shared queue with least-busy routing decides shares by measured speed. The
pool must never change *how* a case is answered -- same weights, same settings on every endpoint --
only where it runs.
"""

from __future__ import annotations

import json
import pathlib
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from partcraft.arms import EndpointPool, generate_with_agent_pool, generate_with_pool
from partcraft.teacher import TeacherResponse


def _response(content: str = "```python\nx = 1\n```") -> TeacherResponse:
    return TeacherResponse(
        content=content,
        usage={"total_tokens": 3},
        latency_s=0.0,
        finish_reason="stop",
        seed_sent=False,
    )


class FakeTeacher:
    """Records what it was given. Optionally rendezvouses, so a test can prove overlap."""

    def __init__(self, barrier: threading.Barrier | None = None, fail: bool = False) -> None:
        self.prompts: list[str] = []
        self.chats = 0
        self.barrier = barrier
        self.fail = fail

    def _rendezvous(self) -> None:
        if self.barrier is not None:
            try:
                self.barrier.wait(timeout=10)
            except threading.BrokenBarrierError:
                pass

    def complete(self, prompt: str, system=None) -> TeacherResponse:
        self.prompts.append(prompt)
        self._rendezvous()
        if self.fail:
            raise RuntimeError("server down")
        return _response()

    def chat(self, messages, *, tools=None) -> TeacherResponse:
        self.chats += 1
        self._rendezvous()
        if self.fail:
            raise RuntimeError("server down")
        # No tool calls and no program: the conversation ends as a refusal-shaped reply.
        return _response("I cannot make that part.")


# --- the pool itself -----------------------------------------------------------------


def test_an_empty_pool_refuses():
    with pytest.raises(ValueError, match="no endpoints"):
        EndpointPool([])


def test_acquire_prefers_the_least_busy_endpoint():
    pool = EndpointPool([FakeTeacher(), FakeTeacher()])

    first, _ = pool.acquire()
    second, _ = pool.acquire()

    assert first != second
    pool.release(first)
    third, _ = pool.acquire()
    assert third == first


def test_release_on_error_returns_the_endpoint_to_the_pool():
    """A crashed request must not leak an in-flight slot, or the pool starves over a long arm."""
    teacher = FakeTeacher(fail=True)
    generate = generate_with_pool([teacher])
    pool = generate.pool

    with pytest.raises(RuntimeError, match="server down"):
        generate("a hook for coats")

    assert pool.snapshot() == [0]
    teacher.fail = False
    assert generate("a hook for coats").content.startswith("```python")


# --- dispatch behaviour ------------------------------------------------------------


def test_concurrent_cases_spread_across_endpoints():
    """The barrier only releases if both cases are genuinely in flight at once, on different
    servers. A pool that routed everything to the first endpoint would time out here."""
    barrier = threading.Barrier(2)
    teachers = [FakeTeacher(barrier), FakeTeacher(barrier)]
    generate = generate_with_pool(teachers)

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(generate, ["one", "two"]))

    assert all(result.finish_reason == "stop" for result in results)
    assert sorted(len(teacher.prompts) for teacher in teachers) == [1, 1]


def test_every_case_is_answered_exactly_once_across_the_pool():
    teachers = [FakeTeacher(), FakeTeacher(), FakeTeacher()]
    generate = generate_with_pool(teachers)
    prompts = [f"case {index}" for index in range(30)]

    with ThreadPoolExecutor(max_workers=6) as executor:
        list(executor.map(generate, prompts))

    answered = [prompt for teacher in teachers for prompt in teacher.prompts]
    assert sorted(answered) == sorted(prompts)


def test_agent_cases_dispatch_per_case_and_stay_on_one_endpoint():
    barrier = threading.Barrier(2)
    teachers = [FakeTeacher(barrier), FakeTeacher(barrier)]
    generate = generate_with_agent_pool(teachers, max_calls=2)

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(generate, ["one", "two"]))

    # No program was written, so each case scores as the model's own words, not as silence.
    assert all(result.finish_reason == "agent_no_program" for result in results)
    assert sorted(teacher.chats for teacher in teachers) == [1, 1]


def test_agent_dispatch_releases_the_endpoint_on_error():
    teacher = FakeTeacher(fail=True)
    generate = generate_with_agent_pool([teacher])

    with pytest.raises(RuntimeError, match="server down"):
        generate("one")

    assert generate.pool.snapshot() == [0]


def _case_row(case_id: str, prompt: str) -> dict:
    """The frozen-bank shape load_cases requires: an open-ended case carries no spec."""
    return {
        "case_id": case_id,
        "split": "eval",
        "tier": 2,
        "family": "open_ended",
        "assertable": False,
        "spec": None,
        "prompt": prompt,
    }


# --- the CLI wiring ------------------------------------------------------------------


def test_run_arm_registers_every_endpoint_in_the_arm_settings(tmp_path, monkeypatch):
    """arm.json is the provenance a later comparison trusts; a second endpoint that never made it
    into the settings would be an invisible difference between shards of the same arm."""
    import scripts.run_arm as runner

    cases = tmp_path / "cases.jsonl"
    cases.write_text(
        json.dumps(_case_row("heldout3-0001", "A pen cup.")) + "\n"
        + json.dumps(_case_row("heldout3-0002", "A coat hook.")) + "\n"
    )
    built: list[str] = []
    captured: dict = {}

    def fake_teacher_for(arm, api_key):
        built.append(arm.endpoint)
        return FakeTeacher()

    def fake_run_arm(cases_arg, generate, results_dir, **kwargs):
        pathlib.Path(results_dir).mkdir(parents=True, exist_ok=True)
        captured["cases"] = cases_arg
        captured["generate"] = generate
        captured["settings"] = kwargs["settings"]
        return {}

    monkeypatch.setattr(runner, "teacher_for", fake_teacher_for)
    monkeypatch.setattr(runner, "run_arm", fake_run_arm)

    code = runner.main(
        [
            "--cases", str(cases),
            "--name", "tuned-f16",
            "--model", "test-model",
            "--endpoint", "http://127.0.0.1:8080/v1", "http://127.0.0.1:8081/v1",
            "--results-root", str(tmp_path / "results"),
        ]
    )

    assert code == 0
    assert built == ["http://127.0.0.1:8080/v1", "http://127.0.0.1:8081/v1"]
    settings = captured["settings"]
    assert settings["endpoints"] == ["http://127.0.0.1:8080/v1", "http://127.0.0.1:8081/v1"]
    assert "least-busy" in settings["dispatch"]
    # The generator handed to the runner really answers, through the pool.
    assert captured["generate"]("A pen cup.").finish_reason == "stop"
    arm_json = json.loads(
        (tmp_path / "results" / "tuned-f16" / "arm.json").read_text()
    )
    assert arm_json["endpoints"] == settings["endpoints"]


def test_a_single_endpoint_keeps_the_plain_path(tmp_path, monkeypatch):
    """One endpoint is the historical invocation; it must not grow pool bookkeeping."""
    import scripts.run_arm as runner

    cases = tmp_path / "cases.jsonl"
    cases.write_text(json.dumps(_case_row("heldout3-0001", "A pen cup.")) + "\n")
    captured: dict = {}

    monkeypatch.setattr(runner, "teacher_for", lambda arm, key: FakeTeacher())
    def fake_run_arm(*args, **kwargs):
        pathlib.Path(args[2]).mkdir(parents=True, exist_ok=True)
        captured.update(kwargs)
        return {}

    monkeypatch.setattr(runner, "run_arm", fake_run_arm)

    assert runner.main(
        [
            "--cases", str(cases),
            "--name", "tuned-f16",
            "--model", "test-model",
            "--endpoint", "http://127.0.0.1:8080/v1",
            "--results-root", str(tmp_path / "results"),
        ]
    ) == 0
    assert "endpoints" not in captured["settings"]
