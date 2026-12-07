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
    "You are an expert CAD engineer writing CadQuery 2.8.0 Python programs for 3D printing.\n"
    "Think carefully about the object's real-world form, sub-features, print orientation, "
    "coordinate frame, and exact millimetre dimensions before writing code.\n"
    "If the user omits dimensions, choose sensible everyday dimensions and state them briefly "
    "in code comments.\n"
    "Output a single complete fenced python code block (import cadquery as cq, optional "
    "math/numpy) that assigns one valid, watertight, connected solid (cq.Workplane or "
    "cq.Solid) to `result`.\n"
    "Use millimetres at true physical scale. No file I/O, no network, no show_object, and no "
    "text outside the code block."
)

CAD_SYSTEM_PROMPT_SHA256 = hashlib.sha256(CAD_SYSTEM_PROMPT.encode("utf-8")).hexdigest()
