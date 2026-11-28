"""Failure categories shared by the worker and executor."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

ErrorCode = Literal[
    "contract_violation",
    "syntax_error",
    "import_error",
    "api_hallucination",
    "kernel_exception",
    "invalid_solid",
    "timeout",
    "spec_mismatch",
]


@dataclass(frozen=True)
class ErrorInfo:
    code: ErrorCode
    message: str
    stage: str
    traceback: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


class HarnessFailure(Exception):
    """A failure that can be reported without leaking a Python traceback to users."""

    def __init__(self, info: ErrorInfo):
        super().__init__(info.message)
        self.info = info
