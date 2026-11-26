"""Strict extraction of the model-facing CadQuery output contract."""

from __future__ import annotations


class OutputContractError(ValueError):
    """The model response does not contain exactly one bare Python block."""


def extract_program(model_output: str) -> str:
    """Return code only when the response is exactly one fenced Python block."""
    lines = model_output.splitlines(keepends=True)
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    if len(lines) < 3 or lines[0].strip() != "```python" or lines[-1].strip() != "```":
        raise OutputContractError(
            "model output must be exactly one fenced python block with no prose outside it"
        )
    code_lines = lines[1:-1]
    if any(line.lstrip(" \t").startswith("```") for line in code_lines):
        raise OutputContractError("model output must contain exactly one fenced python block")
    code = "".join(code_lines)
    if not code.strip():
        raise OutputContractError("model output's python block must not be empty")
    return code if code.endswith("\n") else code + "\n"
