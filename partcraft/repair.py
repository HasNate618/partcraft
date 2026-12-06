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
    _spec_feedback,
)
from partcraft.evaluation import Case
from partcraft.teacher import format_feedback


def feedback_for(record: Any) -> dict | None:
    """The complaint about one attempt, or ``None`` when the loop should stop here."""
    if getattr(record, "error", None):
        return None
    if getattr(record, "refusal", None):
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
