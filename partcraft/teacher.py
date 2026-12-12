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
from collections.abc import Sequence
from dataclasses import dataclass, replace
from email.utils import parsedate_to_datetime

SYSTEM = """You are an expert mechanical design engineer who writes CadQuery 2.8.0 programs.

CONTRACT — follow exactly:
- Return exactly one fenced Python code block and nothing outside it. No prose, no
  explanation, no reasoning text, no trailing commentary.
  The one exception is a request that cannot be satisfied as asked: sizes that
  contradict each other, something that must be one piece and also come apart, a part
  larger than the printer named. Then answer in two or three plain sentences, name the
  conflict, and emit no code block at all. A program that quietly builds something else
  is worse than saying the request cannot be met.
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

PRINTABILITY GUIDANCE — this request targets the checked-in default printer, and the
harness slices every part with PrusaSlicer and reports each rule below by name. A part
that trips one of these is reported as not printable even when it executes cleanly.

- Bed: fit inside 250 x 210 x 210 mm with the natural base on Z=0. Never place geometry
  below Z=0.
- Walls: aim for 1.2 mm or more at the thinnest point (three perimeters on a 0.4 mm
  nozzle). Below 0.8 mm the harness reports a failure. Judge the thinnest feature, not
  the average: one thin rib fails the whole part.
- Holes: a hole under 2.0 mm diameter will not resolve. Use 2.0 mm or larger, or model a
  narrow requirement as a slit or slot instead of a round hole.
- Overhangs: any face steeper than 45 degrees from vertical sags and is reported as a
  collapsing overhang. Chamfer the underside of a ledge, or arrange the feature so it
  grows no steeper than 45 degrees.
- Bridges: an unsupported horizontal span longer than about 10 mm sags. Keep spans short,
  put a rib beneath them, or replace the span with a chamfered taper. A bridge whose ends
  do not land on solid material is reported as a floating bridge anchor.
- Connectivity: every feature must reach the bed through solid material. A lip, shelf or
  tab that begins in mid-air with nothing beneath it is reported as a floating object
  part. Slicer support does not make it acceptable.
- Mating parts: leave 0.3 mm clearance for parts that slide, 0.4 mm for parts that press.
  A snap lip needs a flexible arm at least eight times longer than the lip is thick, or
  it snaps off instead of flexing.
- Print-in-place joints: 0.3 mm radial clearance in the joint, and no geometry in the
  joint that would need support.

The physical design comes first. If the request states explicit dimensions, they win; if
these rules conflict with a stated dimension, keep the request and let the harness report
the print failure rather than silently changing the part.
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
    "with no text outside it. If the request cannot be satisfied as stated, say so in "
    "plain sentences instead and emit no code block."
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


_SESSION_ID_LIMIT = 255


@dataclass(frozen=True)
class TeacherConfig:
    endpoint: str
    model: str
    temperature: float = 0.2
    seed: int | None = 20261127
    # Measured, not preferred: one mechanism case still truncates at 65,536, and a truncation
    # produces no measurement at all. See docs/research/request-pilot.md, Run 5.
    max_tokens: int = 65536
    reasoning_effort: str | None = None
    print_constraints: bool = False
    timeout_s: int = 1200
    api_key: str | None = None
    # Gateway identity. A continued conversation wants the same provider key and the same cache
    # partition on every turn, or the provider prompt cache is paid for again each turn.
    user_agent: str = "partcraft-curation"
    session_id: str | None = None
    cache_key: str | None = None
    # Server-side template switches, e.g. {"chat_template_kwargs": {"enable_thinking": false}}.
    # The base arm and the fine-tune must be generated under the same thinking mode, or the
    # measured gain includes a formatting change the training did not cause.
    extra_body: dict | None = None
    # Streaming is not a preference here. A gateway that accepts a long non-streaming request and
    # then parks it in a router queue returns zero bytes for minutes, which is indistinguishable
    # from a slow generation until ``timeout_s`` elapses; the same request streamed delivers its
    # first token immediately, so a stall surfaces as a read timeout on the chunk itself.
    stream: bool = False

    def __post_init__(self) -> None:
        # Bifrost drops an over-long session id and silently leaves the request ungrouped, which
        # looks exactly like a cold cache. Refuse it here instead.
        if self.session_id is not None and len(self.session_id) > _SESSION_ID_LIMIT:
            raise ValueError(
                f"session_id must be at most {_SESSION_ID_LIMIT} characters, "
                f"got {len(self.session_id)}"
            )


@dataclass(frozen=True)
class TeacherResponse:
    content: str
    usage: dict
    latency_s: float
    finish_reason: str | None
    seed_sent: bool
    # Present only for a tool-calling turn; ``content`` may be empty when the model calls a tool.
    tool_calls: list[dict] | None = None
    # The model's thinking for this turn, kept separate from ``content`` so a caller building
    # training rows can persist it without scraping <think> tags back out of the content.
    reasoning_content: str = ""
    # What an agent-loop run cost beyond a single completion: turns taken, calls spent against the
    # budget, and how the loop ended (``answered``/``call_budget``/``passed``). Absent for a plain
    # one-shot completion, so a reader can tell the two arm shapes apart without guessing.
    agent: dict | None = None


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
        earlier = feedback.get("earlier_attempts") or []
        if earlier:
            lines.append("Defects from earlier attempts on this request, so they are not traded:")
            for item in earlier:
                lines.append(
                    f"- attempt {item.get('attempt')}: "
                    f"{'; '.join(str(defect) for defect in item.get('defects') or [])}"
                )
            lines.append(
                "Correct every defect in this list in one program, not one per attempt."
            )
    elif kind == "truncated":
        lines = [
            "Your previous reply was cut off at the completion token limit, before the code "
            "block closed.",
            "Emit a shorter, complete program: fewer comments, no explanation, no unused "
            "helpers. The geometry is what matters, not the prose.",
        ]
    elif kind == "claim_mismatch":
        lines = [
            "The program ran but does not match the sizes the request states.",
            "Failed claims:",
        ]
        for claim in feedback.get("claims") or []:
            lines.append(
                f"- the request says {claim.get('source')}; measured "
                f"{claim.get('detail', 'unknown')}"
            )
        lines.append(
            "Correct the geometry to the stated size. Do not change the request, and do not "
            "quietly build a different part."
        )
    elif kind == "shape_mismatch":
        lines = [
            "The program ran but the part is not the kind of thing the request asks for.",
            "Failed shape checks:",
        ]
        for check in feedback.get("checks") or []:
            lines.append(
                f"- {check.get('metric')} should be {check.get('op')} {check.get('target')}: "
                f"{check.get('reason', '')}"
            )
        lines.append("Correct the shape while keeping every stated dimension.")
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
        tool_calls=message.get("tool_calls") or None,
        reasoning_content=message.get("reasoning_content") or message.get("reasoning") or "",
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
        self,
        prompt: str,
        feedback: dict | None,
        program: str | None = None,
        *,
        system: str | None = None,
        history: Sequence[tuple[str, str]] = (),
    ) -> TeacherResponse:
        """Request one program, optionally continuing from a failed one.

        ``system`` overrides the CAD-generation prompt for tasks that are not program synthesis —
        the interviewer, for one, is told to ask questions and never to emit code.

        ``history`` is the exchange before this prompt: a revision answers "make it taller" after
        seeing the program it just wrote, and without that turn the follow-up has no referent.
        """
        messages = [
            {
                "role": "system",
                "content": system
                if system is not None
                else build_system_prompt(self.config.print_constraints),
            },
        ]
        messages.extend({"role": role, "content": content} for role, content in history)
        messages.append({"role": "user", "content": prompt})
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

    def chat(self, messages: list[dict], *, tools: list[dict] | None = None) -> TeacherResponse:
        """Post a conversation verbatim, tools included.

        ``complete`` composes one program-shaped exchange; a tool-calling agent needs to send the
        assistant's own tool_calls and the tool results back, which only works if the caller owns
        the message list.
        """
        variants = _payload_variants(self._payload(messages, tools=tools))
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

    def _payload(self, messages: list[dict], *, tools: list[dict] | None = None) -> dict:
        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }
        if self.config.seed is not None:
            payload["seed"] = self.config.seed
        if self.config.extra_body:
            payload.update(self.config.extra_body)
        if tools:
            payload["tools"] = tools
        if self.config.reasoning_effort is not None:
            payload["reasoning_effort"] = self.config.reasoning_effort
        if self.config.stream:
            payload["stream"] = True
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

    def _headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "User-Agent": self.config.user_agent,
        }
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"
        if self.config.session_id is not None:
            headers["x-bf-session-id"] = self.config.session_id
        if self.config.cache_key is not None:
            headers["x-bf-cache-key"] = self.config.cache_key
        return headers

    def with_session(self, session_id: str) -> TeacherClient:
        """The same teacher, pinned to one conversation.

        Session affinity is what keeps a multi-turn case on the provider and key that first served
        it, so the provider's prompt cache covers the prefix instead of being re-read every turn.
        """
        return TeacherClient(replace(self.config, session_id=session_id))

    def _post(self, payload: dict) -> dict:
        """POST one payload; tests replace this single HTTP seam."""
        if payload.get("stream"):
            return self._post_streaming(payload)
        body = json.dumps(payload).encode("utf-8")
        headers = self._headers()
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

    def _post_streaming(self, payload: dict) -> dict:
        """POST one payload as server-sent events and reassemble a non-streaming reply.

        The reply is rebuilt in the shape ``_response`` already parses, so nothing downstream
        needs to know which transport produced it. Thinking is accumulated separately under either
        of the names providers use (``reasoning`` on Vultr, ``reasoning_content`` on the vLLM-style
        gateways): a thinking model emits its whole chain of thought before any ``content``, and
        folding the two together would put analysis inside the code block.
        """
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self._url,
            data=body,
            headers={**self._headers(), "Accept": "text/event-stream"},
            method="POST",
        )
        content: list[str] = []
        reasoning: list[str] = []
        # Tool calls arrive as fragments keyed by index: the id and name in one chunk, the argument
        # JSON split across the rest. Rebuilding only ``content`` meant a streamed tool-calling turn
        # came back with no calls at all, which reads as a model that answered without building.
        calls: dict[int, dict] = {}
        usage: dict = {}
        finish_reason: str | None = None
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_s) as response:
                if "text/event-stream" not in (response.headers.get("Content-Type") or ""):
                    # A gateway may ignore ``stream`` and answer in one JSON document.
                    return json.loads(response.read())
                for raw_line in response:
                    line = raw_line.decode("utf-8", errors="replace").strip()
                    if not line or not line.startswith("data:"):
                        continue
                    data = line[len("data:") :].strip()
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                    except json.JSONDecodeError as exc:
                        raise TeacherTransportError(
                            f"invalid streaming chunk: {exc}"
                        ) from None
                    if isinstance(chunk.get("usage"), dict) and chunk["usage"]:
                        usage = chunk["usage"]
                    choices = chunk.get("choices") or []
                    if not choices:
                        continue
                    choice = choices[0] or {}
                    finish_reason = choice.get("finish_reason") or finish_reason
                    delta = choice.get("delta") or {}
                    piece = delta.get("content")
                    if isinstance(piece, str) and piece:
                        content.append(piece)
                    for name in ("reasoning_content", "reasoning"):
                        thought = delta.get(name)
                        if isinstance(thought, str) and thought:
                            reasoning.append(thought)
                    for fragment in delta.get("tool_calls") or []:
                        slot = int(fragment.get("index") or 0)
                        call = calls.setdefault(
                            slot,
                            {"id": None, "type": "function",
                             "function": {"name": "", "arguments": ""}},
                        )
                        if fragment.get("id"):
                            call["id"] = fragment["id"]
                        function = fragment.get("function") or {}
                        if function.get("name"):
                            call["function"]["name"] = function["name"]
                        arguments = function.get("arguments")
                        if isinstance(arguments, str):
                            call["function"]["arguments"] += arguments
        except urllib.error.HTTPError as exc:
            detail = exc.read() if exc.fp is not None else b""
            body_text = detail.decode("utf-8", errors="replace")
            header = exc.headers.get("Retry-After") if exc.headers is not None else None
            raise TeacherHTTPError(
                exc.code, body_text, retry_after=_parse_retry_after(header)
            ) from None
        except urllib.error.URLError as exc:
            raise TeacherTransportError(f"transport failure: {exc.reason}") from None
        except (TimeoutError, ConnectionError, http.client.HTTPException, OSError) as exc:
            raise TeacherTransportError(f"transport failure: {exc}") from None
        return {
            "choices": [
                {
                    "message": {
                        "content": "".join(content),
                        "reasoning_content": "".join(reasoning),
                        **(
                            {"tool_calls": [calls[slot] for slot in sorted(calls)]}
                            if calls
                            else {}
                        ),
                    },
                    "finish_reason": finish_reason,
                }
            ],
            "usage": usage,
        }
