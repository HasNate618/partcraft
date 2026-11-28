"""Provider-neutral interface for harness generation callbacks."""

from collections.abc import Callable
from typing import Protocol, runtime_checkable

from partcraft.pipeline import Generate


@runtime_checkable
class Backend(Protocol):
    """A named source of generated model responses."""

    name: str

    def generate(self, prompt: str, feedback: dict | None) -> str: ...


class CallbackBackend:
    """Adapt an existing generation callback to the backend interface."""

    def __init__(self, name: str, callback: Callable[[str, dict | None], str]) -> None:
        self.name = name
        self._callback = callback

    def generate(self, prompt: str, feedback: dict | None) -> str:
        return self._callback(prompt, feedback)


def as_generator(backend: Backend) -> Generate:
    """Expose a backend's bound generation method as a harness callback."""
    return backend.generate
