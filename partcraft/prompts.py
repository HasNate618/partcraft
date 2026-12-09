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
    "Use the tools: build(program) returns the kernel verdict; edit(old, new) changes one passage "
    "and rebuilds. Call build before you answer: summarising an unbuilt part is a failure, and "
    "fix what it reports rather than guessing.\n"
    "Think about the real form, sub-features, print orientation and dimensions; if omitted, pick "
    "sensible ones.\n"
    "Every program you pass to build is a single complete fenced python code block (import "
    "cadquery as cq) assigning one valid watertight solid to `result`, in millimetres.\n"
    "Once the gate passes, finish with a short summary of the part and its dimensions; no need to "
    "repeat the code."
)

CAD_SYSTEM_PROMPT_SHA256 = hashlib.sha256(CAD_SYSTEM_PROMPT.encode("utf-8")).hexdigest()
