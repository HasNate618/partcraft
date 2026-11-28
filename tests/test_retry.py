from partcraft.retry import execute_with_retry

GOOD = "import cadquery as cq\nresult = cq.Workplane('XY').box(10, 10, 10)\n"
BAD_API = "import cadquery as cq\nresult = cq.Workplane('XY').notARealMethod()\n"


def test_typed_retry_repairs_api_error():
    feedback_seen = []

    def generate(prompt, feedback):
        feedback_seen.append(feedback)
        return BAD_API if feedback is None else GOOD

    outcome = execute_with_retry("make a cube", generate, model_output=False)
    assert outcome.ok
    assert len(outcome.attempts) == 2
    assert outcome.attempts[0].error["code"] == "api_hallucination"
    assert feedback_seen[1]["code"] == "api_hallucination"
    assert feedback_seen[1]["message"]
    assert feedback_seen[1]["stage"] == "execute"
    assert feedback_seen[1]["line"] == 2


def test_syntax_retry_feedback_has_line_number():
    feedback_seen = []

    def generate(prompt, feedback):
        feedback_seen.append(feedback)
        return "result = (\n" if feedback is None else GOOD

    outcome = execute_with_retry("make a cube", generate, model_output=False)
    assert outcome.ok
    assert feedback_seen[1]["code"] == "syntax_error"
    assert feedback_seen[1]["line"] == 1


def test_naive_retry_feedback_contains_only_class():
    feedback_seen = []

    def generate(prompt, feedback):
        feedback_seen.append(feedback)
        return BAD_API if feedback is None else GOOD

    outcome = execute_with_retry("make a cube", generate, typed=False, model_output=False)
    assert outcome.ok
    assert feedback_seen[1] == {"code": "api_hallucination"}


def test_retry_stops_after_three_total_attempts():
    calls = 0

    def generate(prompt, feedback):
        nonlocal calls
        calls += 1
        return BAD_API

    outcome = execute_with_retry("make a cube", generate, model_output=False)
    assert not outcome.ok
    assert calls == 3
    assert len(outcome.attempts) == 3
    assert outcome.final.error["code"] == "api_hallucination"


def test_contract_violation_is_not_retried():
    calls = 0

    def generate(prompt, feedback):
        nonlocal calls
        calls += 1
        return "import cadquery as cq\ncq.Workplane('XY').box(1, 1, 1)\n"

    outcome = execute_with_retry("make a cube", generate, model_output=False)
    assert not outcome.ok
    assert calls == 1
    assert outcome.final.error["code"] == "contract_violation"


def test_model_output_contract_violation_is_not_retried():
    calls = 0

    def generate(prompt, feedback):
        nonlocal calls
        calls += 1
        return (
            "Here is your cube:\n"
            "```python\n"
            "import cadquery as cq\n"
            "result = cq.Workplane('XY').box(1, 1, 1)\n"
            "```"
        )

    outcome = execute_with_retry("make a cube", generate)
    assert not outcome.ok
    assert calls == 1
    assert outcome.final.error["code"] == "contract_violation"
    assert outcome.final.error["stage"] == "contract"
