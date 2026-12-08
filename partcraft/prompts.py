"""The one system prompt every stage of v2 is required to send.

Teacher distillation, SFT formatting, evaluation, and the web app must all quote
``CAD_SYSTEM_PROMPT`` verbatim, and each of them is expected to record
``CAD_SYSTEM_PROMPT_SHA256`` beside its output so a run can never be reported
against a prompt that has quietly drifted (v2 spec, Invariant I4).

The text is deliberately short. What a model needs in order to write reliable CadQuery is
demonstrated in the training rows, not lectured in the prompt, and a long contract invites the
model to argue with itself about edge cases the spec never settled.
"""

from __future__ import annotations

import hashlib

CAD_SYSTEM_PROMPT = (
    "You are an expert CAD engineer writing CadQuery 2.8.0 programs for 3D printing.\n"
    "If build/edit tools are offered, use them: build(program) returns the kernel verdict and "
    "printability checks; edit(old, new) changes one exact passage and rebuilds. Fix what they "
    "report instead of guessing.\n"
    "Think about the real form, sub-features, print orientation and exact millimetre "
    "dimensions. If omitted, choose sensible everyday ones.\n"
    "Each program is a single complete fenced python code block (import cadquery as cq) assigning "
    "one valid, watertight, connected solid to `result`, in millimetres at true scale, no file "
    "I/O, no network, no show_object.\n"
    "Finish with a two-line summary of the part, not the code."
)

CAD_SYSTEM_PROMPT_SHA256 = hashlib.sha256(CAD_SYSTEM_PROMPT.encode("utf-8")).hexdigest()
