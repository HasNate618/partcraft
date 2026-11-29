"""Offline teacher client and repair-feedback formatter for dataset curation.

Nothing on the runtime path imports this module. The system prompt is copied
verbatim from the teacher comparison runs; the print-constraint appendix is
opt-in so the default prompt never asks the model to fit a printer bed.
"""

from __future__ import annotations

import http.client
import json
import random
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from email.utils import parsedate_to_datetime

SYSTEM = """You are an expert mechanical design engineer who writes CadQuery 2.8.0 programs.

CONTRACT — follow exactly:
- Return exactly one fenced Python code block and nothing outside it. No prose, no
  explanation, no reasoning text, no trailing commentary.
- The block must be a complete, self-contained program: `import cadquery as cq` (and
  `math` / `numpy` only if needed). No file reads or writes, no `show_object`, no
  plotting, no network, no other packages.
- The final part must be assigned to `result`.
- `result` must be a single connected solid (cq.Workplane or cq.Solid).
- Units are millimetres. Model at true physical size, not normalised.
- The program must execute in under 20 seconds.

GEOMETRY GUIDANCE — these are the failure modes that actually break generated CadQuery:
1. Prefer feature operations over global-coordinate booleans. Cut a hole with
   `.faces(">Z").workplane().hole(d)`; cut a pocket with `.rect().cutBlind(-depth)`.
   Use `.union()`/`.cut()` only for genuinely separate solids.
2. `.translate()` is a Shape method taking `cq.Vector`, not a Workplane method. Use
   `.center(x, y)`, `.transformed(offset=...)`, or `cq.Plane(origin=...)` instead.
3. `.faces(">Z").workplane()` centres the sketch using `centerOption="ProjectedOrigin"`
   by default, which is the projection of the global origin and NOT the face centre.
   Pass `centerOption="CenterOfBoundBox"` whenever you mean the face centre.
4. `cutBlind(depth)` cuts in the negative normal direction. If the direction is
   uncertain use `.cutThruAll()`, or extrude both ways.
5. Index selectors like `faces(">Z")[0]` or `edges("|Z")[2]` silently change meaning
   when the model changes. Prefer geometric selectors, or tag a face and reuse it:
   `.faces(">Z").tag("top")` then `.workplaneFromTagged("top")`.
6. Fillet and chamfer radii must be smaller than the shortest adjacent edge and under
   half the local wall thickness, or OpenCascade raises an error. Apply them late.
   Never drop a requested feature to make the program run.
7. Avoid degenerate geometry: zero-thickness walls, coincident or tangent faces,
   self-intersecting profiles, and open shells. Prefer closed solids.
8. Do not add features that were not requested. Do not omit requested features.
"""

PRINT_CONSTRAINTS = """

PRINT CONSTRAINTS — this request explicitly targets the checked-in default printer:
- Build volume: 250 x 210 x 210 mm.
- 0.4 mm nozzle FDM profile: use at least 1.2 mm walls, 2.0 mm holes, and 0.3 mm
  clearance for mating parts.
- Sit the part's natural base on Z=0 with no floating geometry.
These constraints apply only because this request asks to fit that printer. Do not
silently shrink the requested geometry; if it cannot fit, preserve the design and let
the harness report the print failure.
"""

_POST_ATTEMPTS = 3
_RETRY_BACKOFF_S = 0.5
_RETRY_CAP_S = 60.0

# A deployment without published rate limits still fails transiently: overload, redeploy, timeout.
# These are retried with full jitter so a stalled backend does not get every worker at once.
_RETRYABLE_STATUS = frozenset({408, 409, 425, 429, 500, 502, 503, 504})
# Credential and billing failures are identical on every retry, and a billing limit must stop a
# sweep rather than burn it one call at a time.
_MAX_TOKENS_DOWNGRADES = (8192, 2048)


def _parse_retry_after(value: str | None) -> float | None:
    """Parse a Retry-After header, accepting delta-seconds or an HTTP date."""
    if value is None:
        return None
    text = value.strip()
    if not text:
        return None
    try:
        return max(0.0, float(text))
    except ValueError:
        pass
    try:
        when = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return None
    if when is None:
        return None
    return max(0.0, when.timestamp() - time.time())


def _retry_delay(attempt: int, retry_after: float | None) -> float:
    """Return the sleep before retry ``attempt``: honour the server, else jitter."""
    if retry_after is not None:
        return min(max(retry_after, 0.0), _RETRY_CAP_S)
    ceiling = min(_RETRY_CAP_S, _RETRY_BACKOFF_S * (2**attempt))
    return random.uniform(0.0, ceiling)
_MAX_ERROR_BODY = 400
_CONTRACT_REMINDER = (
    "Return the complete corrected program in exactly one ```python fenced block, "
    "with no text outside it."
)


class TeacherError(RuntimeError):
    """Base class for teacher transport and HTTP failures."""


class TeacherHTTPError(TeacherError):
    """A non-2xx response carrying only the status and a bounded body."""

    def __init__(self, status: int, body: str, retry_after: float | None = None) -> None:
        self.status = status
        self.body = body[:_MAX_ERROR_BODY]
        self.retry_after = retry_after
        super().__init__(f"HTTP {status}: {self.body}")


class TeacherTransportError(TeacherError):
    """A failure before a usable response arrived; never carries headers."""


@dataclass(frozen=True)
class TeacherConfig:
    endpoint: str
    model: str
    temperature: float = 0.2
    seed: int | None = 20261127
    max_tokens: int = 49152
    reasoning_effort: str | None = None
    print_constraints: bool = False
    timeout_s: int = 1200
    api_key: str | None = None


@dataclass(frozen=True)
class TeacherResponse:
    content: str
    usage: dict
    latency_s: float
    finish_reason: str | None
    seed_sent: bool


def build_system_prompt(print_constraints: bool = False) -> str:
    """Return the comparison-run prompt, optionally with printer constraints."""
    if print_constraints:
        return SYSTEM + PRINT_CONSTRAINTS
    return SYSTEM


def _format_value(value: object) -> str:
    if isinstance(value, float):
        return f"{value:g}"
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, sort_keys=True)
    return str(value)


def _bullets(values: list[str]) -> list[str]:
    return [f"- {value}" for value in values] or ["- none"]


def format_feedback(feedback: dict) -> str:
    """Render one typed failure packet as a repair instruction."""
    kind = feedback.get("kind")
    if kind == "execution_error":
        lines = ["The program failed. Fix it.", f"Failure class: {feedback.get('code')}"]
        if feedback.get("stage"):
            lines.append(f"Stage: {feedback['stage']}")
        if feedback.get("line"):
            lines.append(f"Failing source line: {feedback['line']}")
        lines.append(f"Message: {feedback.get('message')}")
    elif kind == "spec_mismatch":
        lines = [
            "The program ran but does not match the required specification.",
            "Failed checks:",
        ]
        failures = feedback.get("failures") or []
        if failures:
            for failure in failures:
                lines.append(
                    f"- {failure.get('name')}: "
                    f"expected {_format_value(failure.get('expected'))}, "
                    f"actual {_format_value(failure.get('actual'))}"
                )
        else:
            lines.append("- none")
    elif kind == "print_warning":
        lines = [
            "The part executed but the print check reported warnings.",
            "Hard warnings:",
            *_bullets(list(feedback.get("hard_warnings") or [])),
            "Stability warnings:",
            *_bullets(list(feedback.get("stability_warnings") or [])),
            "These are printability labels, not requested geometry changes. The "
            "requested design must not be shrunk to fit the build volume; correct the "
            "geometry while preserving every requested dimension and feature.",
        ]
    elif kind == "visual_critique":
        lines = [
            "A visual critic added the following advisory critique:",
            str(feedback.get("text") or ""),
            "This critique is advisory only and must not override deterministic "
            "execution, specification, or print results.",
        ]
    else:
        raise ValueError(f"unsupported feedback kind: {kind!r}")
    lines.append(_CONTRACT_REMINDER)
    return "\n".join(lines)


def _payload_variants(payload: dict) -> list[dict]:
    """Order the 400-recovery payloads so no degraded request repeats a field."""
    variants = [payload]
    current = dict(payload)
    if "reasoning_effort" in current:
        current = {key: value for key, value in current.items() if key != "reasoning_effort"}
        variants.append(current)
    if "seed" in current:
        current = {key: value for key, value in current.items() if key != "seed"}
        variants.append(current)
    for ceiling in _MAX_TOKENS_DOWNGRADES:
        if current.get("max_tokens") is not None and current["max_tokens"] > ceiling:
            current = {**current, "max_tokens": ceiling}
            variants.append(current)
    return variants


def _response(reply: dict, latency_s: float, *, seed_sent: bool) -> TeacherResponse:
    choice = (reply.get("choices") or [{}])[0]
    message = choice.get("message") or {}
    return TeacherResponse(
        content=message.get("content") or "",
        usage=reply.get("usage") or {},
        latency_s=latency_s,
        finish_reason=choice.get("finish_reason"),
        seed_sent=seed_sent,
    )


class TeacherClient:
    """OpenAI-compatible chat client with bounded transport and field-drop retries."""

    def __init__(self, config: TeacherConfig) -> None:
        self.config = config

    @property
    def _url(self) -> str:
        endpoint = self.config.endpoint.rstrip("/")
        if endpoint.endswith("/chat/completions"):
            return endpoint
        return f"{endpoint}/chat/completions"

    def complete(
        self, prompt: str, feedback: dict | None, program: str | None = None
    ) -> TeacherResponse:
        """Request one program, optionally continuing from a failed one."""
        messages = [
            {"role": "system", "content": build_system_prompt(self.config.print_constraints)},
            {"role": "user", "content": prompt},
        ]
        if program is not None:
            messages.append({"role": "assistant", "content": program})
        if feedback is not None:
            messages.append({"role": "user", "content": format_feedback(feedback)})
        variants = _payload_variants(self._payload(messages))
        for variant in variants[:-1]:
            try:
                reply, latency = self._post_with_retries(variant)
            except TeacherHTTPError as exc:
                if exc.status == 400:
                    continue
                raise
            return _response(reply, latency, seed_sent="seed" in variant)
        final = variants[-1]
        reply, latency = self._post_with_retries(final)
        return _response(reply, latency, seed_sent="seed" in final)

    def _payload(self, messages: list[dict]) -> dict:
        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }
        if self.config.seed is not None:
            payload["seed"] = self.config.seed
        if self.config.reasoning_effort is not None:
            payload["reasoning_effort"] = self.config.reasoning_effort
        return payload

    def _post_with_retries(self, payload: dict) -> tuple[dict, float]:
        last: Exception | None = None
        retryable = (
            TeacherTransportError,
            OSError,
            http.client.HTTPException,
            json.JSONDecodeError,
        )
        for attempt in range(_POST_ATTEMPTS):
            started = time.monotonic()
            retry_after: float | None = None
            try:
                reply = self._post(payload)
            except TeacherHTTPError as exc:
                if exc.status not in _RETRYABLE_STATUS:
                    raise
                last = exc
                retry_after = exc.retry_after
            except retryable as exc:
                last = exc
            else:
                return reply, time.monotonic() - started
            if attempt + 1 < _POST_ATTEMPTS:
                time.sleep(_retry_delay(attempt, retry_after))
        if isinstance(last, TeacherError):
            raise last
        raise TeacherTransportError(
            f"transport failure after {_POST_ATTEMPTS} attempts: {last}"
        ) from last

    def _post(self, payload: dict) -> dict:
        """POST one payload; tests replace this single HTTP seam."""
        body = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"
        request = urllib.request.Request(
            self._url,
            data=body,
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_s) as response:
                raw = response.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read() if exc.fp is not None else b""
            body_text = detail.decode("utf-8", errors="replace")
            header = exc.headers.get("Retry-After") if exc.headers is not None else None
            raise TeacherHTTPError(
                exc.code, body_text, retry_after=_parse_retry_after(header)
            ) from None
        except urllib.error.URLError as exc:
            raise TeacherTransportError(f"transport failure: {exc.reason}") from None
        except (TimeoutError, ConnectionError) as exc:
            raise TeacherTransportError(f"transport failure: {exc}") from None
        except http.client.HTTPException as exc:
            raise TeacherTransportError(f"transport failure: {exc}") from None
        except OSError as exc:
            raise TeacherTransportError(f"transport failure: {exc}") from None
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise TeacherTransportError(f"invalid JSON response: {exc}") from None
