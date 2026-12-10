"""Give a model the complaint about its own last answer, and ask again.

This is the cheapest possible improvement to the benchmark: no training, no new data. Run 1's
fine-tuned model executes 58.7% of cases and its remaining execution failures are deterministic: the
kernel returns a traceback with a failure class, a source line and a message. A repair turn hands
that back and asks for a fix. The corpus already contains 50 transcripts of exactly this exchange,
so the behaviour is in distribution rather than novel.

Two design choices worth stating, because both make the number comparable rather than flattering:

* **The repair prompt is one flattened string, not alternating roles.** The arm protocol is
  ``generate(prompt) -> text`` for every model, local or remote; a message list would mean two
  generation paths and two chances to drift. The previous program and the complaint are embedded in
  one user turn instead. Both arms get the identical shape, so the comparison stays paired.
* **Only deterministic, repairable failures are fed back.** A refusal is the right answer to an
  impossible request and must not be argued with; a transport error is not the model's fault; a
  truncation is a budget problem. Feeding those back would teach the model that a correct refusal is
  wrong.
"""

from __future__ import annotations

from typing import Any

from partcraft.curation import (
    REPAIRABLE_EXECUTION_ERRORS,
    _execution_feedback,
    _print_feedback,
    _spec_feedback,
)
from partcraft.evaluation import Case
from partcraft.teacher import format_feedback


def feedback_for(record: Any) -> dict | None:
    """The complaint about one attempt, or ``None`` when the loop should stop here."""
    error = getattr(record, "error", None) or {}
    if error.get("code") == "truncated":
        return {"kind": "truncated"}
    # A reply with no program at all is prose. The harness cannot tell a considered refusal from a
    # model that forgot the contract, so it stops rather than teaching the model that declining is
    # wrong. A malformed program is different: it carries a fenced block and is repairable.
    response = getattr(record, "response", "") or ""
    if not getattr(record, "program", None) and response.strip() and "```" not in response:
        return None
    # The refusal record is present on every attempt, not only on refusals: it records what was
    # expected against what was observed. Testing it for truthiness treated every plain-prose
    # answer to a feasible request as a correct refusal, so the contract violation was never fed
    # back and the case stopped at attempt one.
    refusal = getattr(record, "refusal", None) or {}
    if refusal.get("expected") and refusal.get("observed"):
        return None
    execution = getattr(record, "execution", None)
    if execution is not None and not execution.ok:
        error = execution.error or {}
        if error.get("code") in REPAIRABLE_EXECUTION_ERRORS:
            return _execution_feedback(error)
        return None
    spec_check = getattr(record, "spec_check", None)
    if spec_check is not None and spec_check.status == "fail":
        return _spec_feedback(spec_check)
    # A program that ran can still be the wrong part: it can miss the sizes the request states,
    # be the wrong kind of object, or be unprintable. Stopping at ``execution.ok`` made all three
    # unreachable, which is why the repair arm only ever retried crashes.
    failed_claims = [
        check.to_dict() for check in getattr(record, "prompt_checks", ()) if check.status == "fail"
    ]
    if failed_claims:
        return {"kind": "claim_mismatch", "claims": failed_claims}
    failed_shapes = [
        check
        for check in getattr(record, "archetype_checks", ())
        if isinstance(check, dict) and check.get("status") == "fail"
    ]
    if failed_shapes:
        return {"kind": "shape_mismatch", "checks": failed_shapes}
    verdict = getattr(record, "print_verdict", None)
    if isinstance(verdict, dict) and verdict.get("print_ready") is False:
        return _print_feedback(verdict)
    return None


def repair_prompt(case: Case, attempts: list[Any]) -> str | None:
    """The next prompt for this case, or ``None`` when no repair is worth paying for."""
    if not attempts:
        return None
    complaint = feedback_for(attempts[-1])
    if complaint is None:
        return None
    program = (getattr(attempts[-1], "program", None) or "").strip()
    parts = [case.prompt]
    if program:
        parts.append("Your previous answer was:\n\n```python\n" + program + "\n```")
    parts.append(format_feedback(complaint))
    return "\n\n".join(parts)
