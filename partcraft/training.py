"""Turn SFT rows into masked training examples, without importing a deep-learning stack.

The whole risk of this stage is the mask. A chat transcript is mostly things the model must *read*:
the system prompt, the user's request, and -- after we found the bug -- the program that failed
and the complaint about it. Only the turns listed in ``train_on`` may carry loss. Getting that
wrong does not raise; it quietly teaches the student to write broken programs, and the loss curve
looks better than the model does.

So the masking lives here, in pure functions over a tokenizer, and the GPU script is a thin shell
around it that can only pass the wrong arguments, not invent a different mask.
"""

from __future__ import annotations

import bisect
import json
import os
import re
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from partcraft.agent_loop import TOOL_SPECS

IGNORE_INDEX = -100

# ``retention_table`` tokenises without a budget so a row's length is measured, not clamped. A cap
# this large is not a context: it is the absence of one.
NO_CAP = 1_000_000_000


class Tokenizer(Protocol):
    """The slice of a Hugging Face tokenizer this module needs."""

    def apply_chat_template(
        self,
        messages: Sequence[dict],
        *,
        tokenize: bool = False,
        add_generation_prompt: bool = False,
        **kwargs,
    ) -> str: ...

    def encode(self, text: str, *, add_special_tokens: bool = True) -> list[int]: ...


@dataclass(frozen=True)
class Example:
    """One row, tokenised, with the loss limited to the turns that are targets."""

    case_id: str
    input_ids: list[int]
    labels: list[int]

    @property
    def tokens(self) -> int:
        return len(self.input_ids)

    @property
    def trained_tokens(self) -> int:
        return sum(1 for label in self.labels if label != IGNORE_INDEX)


def load_rows(path: Path) -> list[dict]:
    """Read the SFT JSONL, refusing a row whose targets point at nothing."""
    rows = []
    for line_number, line in enumerate(Path(path).read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: corrupt JSON: {exc}") from exc
        messages = row.get("messages")
        train_on = row.get("train_on")
        if not isinstance(messages, list) or not messages:
            raise ValueError(f"{path}:{line_number}: row has no messages")
        if not isinstance(train_on, list) or not train_on:
            raise ValueError(f"{path}:{line_number}: row trains on nothing")
        for index in train_on:
            if not isinstance(index, int) or index < 0 or index >= len(messages):
                raise ValueError(f"{path}:{line_number}: train_on index {index!r} is out of range")
            if messages[index].get("role") != "assistant":
                raise ValueError(
                    f"{path}:{line_number}: train_on index {index} is not an assistant turn;"
                    " training on a user turn teaches the model to write requests"
                )
        rows.append(row)
    return rows


def _template_messages(messages: Sequence[dict]) -> list[dict]:
    """The conversation as the chat template wants it, which is not how it is stored.

    Transcripts carry OpenAI wire format, where `tool_calls[].function.arguments` is a JSON string.
    Qwen3.5's template indexes it as a mapping and raises `Can only get item pairs from a mapping`,
    so every tool row would have failed to render and been dropped as "the template refused this
    conversation" -- a silent zero-example row rather than an error.
    """
    normalised: list[dict] = []
    for message in messages:
        copy = dict(message)
        calls = copy.get("tool_calls")
        if calls:
            fixed = []
            for call in calls:
                call = dict(call)
                function = dict(call.get("function") or {})
                arguments = function.get("arguments")
                if isinstance(arguments, str):
                    try:
                        function["arguments"] = json.loads(arguments) if arguments else {}
                    except json.JSONDecodeError:
                        # Never invent an empty mapping: that renders as a call that passed no
                        # program at all, which is a different (and untrainable) action from the one
                        # the model made. The raw text is preserved so the row stays honest.
                        function["arguments"] = {"_unparsed": arguments}
                call["function"] = function
                fixed.append(call)
            copy["tool_calls"] = fixed
        normalised.append(copy)
    return normalised


def _apply(tokenizer: Tokenizer, messages: Sequence[dict], extra: dict) -> str:
    return tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=False, **extra
    )


def _render_text(
    tokenizer: Tokenizer,
    messages: Sequence[dict],
    *,
    enable_thinking: bool = False,
) -> str | None:
    """The template's text for this conversation, or ``None`` when it refuses it.

    A template may reject a prefix that is not a valid conversation on its own -- Qwen raises
    "No user query found" for a system-only prefix. A refused prefix is a fact about the template,
    not a defect in the row.

    The tools are passed because the student is being trained to emit `<tool_call>` blocks: without
    the definitions in the system prompt it learns to call tools it was never shown. Templates that
    do not accept `tools` or `enable_thinking` are given the arguments they can take rather than
    being treated as broken.
    """
    attempts: list[dict] = [
        {"enable_thinking": enable_thinking, "tools": TOOL_SPECS},
        {"tools": TOOL_SPECS},
        {"enable_thinking": enable_thinking},
        {},
    ]
    # The stored shape first, so a template that takes the wire format sees exactly what the row
    # holds; Qwen3.5 is the other case and needs the arguments parsed.
    for extra in attempts:
        for candidate in (messages, _template_messages(messages)):
            try:
                return _apply(tokenizer, candidate, extra)
            except TypeError as error:
                if "mapping" not in str(error):
                    break
                continue
            except Exception:  # noqa: BLE001 - a refused prefix is a fact, not an error
                return None
    for extra in attempts:
        try:
            return _apply(tokenizer, messages, extra)
        except TypeError as error:
            # Only step down when the template rejected the argument itself. A TypeError raised
            # inside the template for any other reason is not a reason to render the row without
            # tool definitions -- that would train calls to tools the row never defined.
            if "unexpected keyword argument" not in str(error):
                return None
            continue
        except Exception:  # noqa: BLE001 - a refused prefix is a fact, not an error
            return None
    return None


def _render(
    tokenizer: Tokenizer,
    messages: Sequence[dict],
    *,
    enable_thinking: bool = False,
) -> list[int] | None:
    """Tokenise a conversation, or ``None`` when the template refuses it."""
    text = _render_text(tokenizer, messages, enable_thinking=enable_thinking)
    if text is None:
        return None
    return list(tokenizer.encode(text, add_special_tokens=False))


def _prefix_offsets(
    tokenizer: Tokenizer,
    messages: Sequence[dict],
    full_text: str,
    *,
    enable_thinking: bool = False,
) -> list[tuple[int, int]] | None:
    """Character span of every message, as the prefix renderings place them.

    This is the generic route and it is only valid for a prefix-consistent template, so it checks
    that instead of assuming it: a rendering that is not a string prefix of the full conversation
    means the template rewrites earlier turns based on later ones, and the caller must not use
    these offsets. A boundary the template refuses to render alone comes back as ``None``; only the
    turns that need it care.
    """
    ends: list[int | None] = []
    for count in range(1, len(messages) + 1):
        text = _render_text(tokenizer, messages[:count], enable_thinking=enable_thinking)
        if text is None:
            ends.append(None)
            continue
        if not full_text.startswith(text):
            return None
        ends.append(len(text))
    offsets: list[tuple[int | None, int | None]] = []
    for index, message in enumerate(messages):
        start = 0 if index == 0 else ends[index - 1]
        end = ends[index]
        # Both routes have to agree about the role header: the template emits it, so training it
        # teaches the model to write a token it never has to produce. The marker route skips it;
        # this one starts the turn at the previous turn's end, which is the header itself.
        if (
            message.get("role") == "assistant"
            and start is not None
            and end is not None
            and full_text.startswith("<", start)
        ):
            newline = full_text.find("\n", start)
            if newline != -1 and newline < end:
                start = newline + 1
        offsets.append((start, end))
    return offsets


def rendered_roles(messages: Sequence[dict]) -> list[str]:
    """The turn names a template actually emits, which is not one per message.

    Qwen3.5 renders a `tool` message as a `user` turn wrapped in `<tool_response>`, and merges a run
    of tool messages into one such turn. Comparing rendered turn names to message roles therefore
    fails on every tool row, which is why this maps first: one `user` per run of tool messages (or
    per user message), and everything else one to one.
    """
    roles: list[str] = []
    previous_was_tool = False
    for message in messages:
        role = str(message.get("role"))
        if role == "tool":
            if not previous_was_tool:
                roles.append("user")
            previous_was_tool = True
            continue
        roles.append(role)
        previous_was_tool = False
    return roles


def rendered_turns(messages: Sequence[dict]) -> list[int]:
    """The rendered turn each message lands in, so a collapsed run keeps its message indices.

    :func:`rendered_roles` says which turns the template emits; this says which of those turns each
    message ended up inside. They are built the same way on purpose -- one ``user`` turn per run of
    tool messages, everything else one to one -- because a mask is applied by message index while
    the marker route measures rendered turns. Without this, the two index spaces drift apart the
    moment a run collapses, and the drift points at a neighbouring turn rather than raising.
    """
    turns: list[int] = []
    turn = -1
    previous_was_tool = False
    for message in messages:
        role = str(message.get("role"))
        if role == "tool" and previous_was_tool:
            turns.append(turn)
            continue
        turn += 1
        turns.append(turn)
        previous_was_tool = role == "tool"
    return turns


def _marker_offsets(full_text: str, messages: Sequence[dict]) -> list[tuple[int, int]] | None:
    """Character span of every message, found from the turn markers in the rendered text.

    Qwen3.5 renders an assistant turn differently depending on whether a later user turn exists
    (it opens a thinking block only for turns after the last query), so its prefixes are not
    prefixes. The rendered conversation is still a sequence of marked turns, and those markers can
    be matched against the message roles -- refusing the match rather than guessing when they do not
    line up.
    """
    pattern = re.compile(r"<\|im_start\|>([A-Za-z_]+)\n")
    hits = [(match.start(), match.group(1)) for match in pattern.finditer(full_text)]
    if [role for _, role in hits] != rendered_roles(messages):
        return None
    # Loss on "<|im_start|>assistant" teaches the model to emit a role header, which the template
    # emits for it. The turn starts after the newline that closes the header.
    starts = [full_text.find("\n", start) + 1 for start, _ in hits]
    # A turn ends where the next turn's marker begins, not where its header ends: using the next
    # turn's content start would put `<|im_start|>user\n` inside this turn's span, teaching the
    # model to emit a role header the template already writes for it.
    ends = [start for start, _ in hits[1:]] + [len(full_text)]
    return list(zip(starts, ends, strict=True))


def _token_bounds(
    tokenizer: Tokenizer, full_text: str, boundaries: Sequence[int]
) -> list[int] | None:
    """Token index of each character boundary, in one pass over the text.

    Encoding ``full_text[:offset]`` once per boundary is correct and quadratic: a 20-message
    transcript re-encodes most of its own text twenty times, and the corpus does that for every row
    on both ranks at startup. The tokenizer already reports where each token starts and ends, so
    one encode answers every boundary at once.

    Returns ``None`` when the tokenizer has no offsets to give, which is the signal to fall back.
    """
    try:
        encoded = tokenizer(full_text, add_special_tokens=False, return_offsets_mapping=True)
    except (TypeError, ValueError, NotImplementedError):
        return None
    offsets = getattr(encoded, "offset_mapping", None)
    if offsets is None and isinstance(encoded, dict):
        offsets = encoded.get("offset_mapping")
    if not offsets:
        return None
    ends = [end for _, end in offsets]
    # A token that ends at or before the boundary is entirely inside the prefix.
    return [bisect.bisect_right(ends, boundary) for boundary in boundaries]


def _turn_spans(
    tokenizer: Tokenizer,
    messages: Sequence[dict],
    train_on: Sequence[int] = (),
    *,
    enable_thinking: bool = False,
) -> list[tuple[int, int]]:
    """Token span of each message in the full rendering.

    The mask is applied to one tokenised conversation, so every span has to be expressed in that
    conversation's coordinates. Measuring each turn by rendering a prefix only works when the
    template is prefix-consistent; when it is not, the marker match places the turn instead. If
    neither route can place a turn, this raises: a mask that is wrong is not visibly wrong, it only
    makes the loss curve lie.
    """
    full_text = _render_text(tokenizer, messages, enable_thinking=enable_thinking)
    if full_text is None:
        raise ValueError("the chat template refused the full conversation")
    offsets = _prefix_offsets(tokenizer, messages, full_text, enable_thinking=enable_thinking)
    if offsets is None:
        rendered = _marker_offsets(full_text, messages)
        if rendered is not None:
            # The marker route counts rendered turns; the mask counts messages. Expanding here is
            # what keeps both routes in one index space, so a run of tool messages that renders as
            # a single turn cannot shift which turn a message index names.
            offsets = [rendered[turn] for turn in rendered_turns(messages)]
    if offsets is None:
        raise ValueError(
            "this template rewrites earlier turns according to later ones and has no turn markers"
            " to place them; refusing to guess where the trainable turn begins"
        )
    # No negative indices: Python would wrap them onto the last turn and train the wrong message,
    # which is the failure this whole function exists to prevent.
    beyond = [index for index in train_on if not 0 <= index < len(offsets)]
    if beyond:
        raise ValueError(
            f"turn {beyond[0]} is a training target but this conversation has {len(offsets)} "
            "messages; refusing to train on a turn that does not exist"
        )
    spans: list[tuple[int, int]] = []
    for index, (start, end) in enumerate(offsets):
        if start is None or end is None:
            if index in train_on:
                raise ValueError(
                    f"turn {index} is a training target but the template will not render it in"
                    " place; refusing to train on a span this cannot locate"
                )
            spans.append((0, 0))
            continue
        spans.append((start, end))

    boundaries = [position for span in spans for position in span]
    bounds = _token_bounds(tokenizer, full_text, boundaries)
    if bounds is None:
        return [
            (
                len(tokenizer.encode(full_text[:start], add_special_tokens=False)),
                len(tokenizer.encode(full_text[:end], add_special_tokens=False)),
            )
            for start, end in spans
        ]
    return [(bounds[index], bounds[index + 1]) for index in range(0, len(bounds), 2)]


def build_example(
    tokenizer: Tokenizer,
    messages: Sequence[dict],
    train_on: Sequence[int],
    *,
    max_length: int = 16384,
    case_id: str = "",
    enable_thinking: bool = False,
) -> Example | None:
    """One masked example, or ``None`` when the row does not fit the context.

    A row is dropped rather than truncated. Cutting the tail teaches an answer to a question the
    model never saw, and cutting the head amputates the system prompt -- the runtime contract the
    student is supposed to be following. Both produce a row that runs, costs a full sequence, and
    teaches the wrong thing, so the honest response is to leave it out and count it.
    """
    rendered = _render(tokenizer, messages, enable_thinking=enable_thinking)
    if rendered is None:
        raise ValueError("the chat template refused this conversation")
    input_ids = rendered
    if len(input_ids) > max_length:
        return None
    spans = _turn_spans(
        tokenizer, messages, train_on=list(train_on), enable_thinking=enable_thinking
    )
    labels = [IGNORE_INDEX] * len(input_ids)
    trained = 0
    for index in train_on:
        start, end = spans[index]
        for position in range(start, min(end, len(input_ids))):
            labels[position] = input_ids[position]
            trained += 1
    if trained == 0:
        return None
    return Example(case_id=case_id, input_ids=input_ids, labels=labels)


def default_tokenize_workers() -> int:
    """How many rows to tokenize at once.

    The tokenizer is Rust and releases the GIL while encoding, so threads give real parallelism
    here without forking a process that may already hold a CUDA context. Eight is enough to hide
    the serial cost without starving the dataloader on a shared box.
    """
    return max(1, min(8, (os.cpu_count() or 1)))


def build_examples(
    tokenizer: Tokenizer,
    rows: Sequence[dict],
    *,
    max_length: int = 16384,
    enable_thinking: bool = False,
    workers: int | None = None,
) -> tuple[list[Example], dict[str, int]]:
    """Every example the rows can give, plus what was dropped and why.

    Rows are independent, so they are tokenized concurrently. Encoding one row at a time left
    eleven of twelve cores idle and made a single corpus pass take minutes; the mask for each row is
    computed exactly as before, so the output is identical either way.
    """
    # "longer than the context" is the message ``check_drops`` shows when it refuses a run, so a row
    # that was dropped for having no trainable tokens must not be counted there: raising
    # --max-length would not bring it back.
    dropped = {"longer than the context": 0, "nothing to train on": 0}

    def one(row: dict) -> tuple[Example | None, str | None]:
        messages = row["messages"]
        example = build_example(
            tokenizer,
            messages,
            row["train_on"],
            max_length=max_length,
            case_id=str(row.get("case_id", "")),
            enable_thinking=enable_thinking,
        )
        if example is not None:
            return example, None
        # Re-rendered only for the rows that were dropped, to say which way they were dropped.
        # Doing it first would tokenize all 37.6M tokens twice, on both DDP ranks.
        rendered = _render(tokenizer, messages, enable_thinking=enable_thinking)
        too_long = rendered is not None and len(rendered) > max_length
        return None, "longer than the context" if too_long else "nothing to train on"

    count = default_tokenize_workers() if workers is None else max(1, workers)
    if count == 1 or len(rows) < 32:
        results = map(one, rows)
    else:
        with ThreadPoolExecutor(max_workers=count) as pool:
            results = pool.map(one, rows)

    examples: list[Example] = []
    for example, reason in results:
        if reason is not None:
            dropped[reason] += 1
        else:
            examples.append(example)
    return examples, dropped


def retention_table(
    tokenizer: Tokenizer,
    rows: Sequence[dict],
    lengths: Sequence[int],
    *,
    enable_thinking: bool = True,
) -> list[dict]:
    """How many rows survive each candidate ``max_length``, from one tokenisation pass.

    A row longer than the budget is dropped whole, never truncated -- truncation is what amputated
    the system prompt in run 1. So the only question a length budget raises is what it costs, and
    that is measured against the corpus in hand rather than guessed from a percentile of a
    different corpus. Rows are tokenised without a cap and then bucketed, so adding lengths does
    not add passes.
    """
    budgets = sorted({*lengths})
    kept: list[int] = []
    for row in rows:
        example = build_example(
            tokenizer,
            row["messages"],
            row["train_on"],
            max_length=NO_CAP,
            case_id=str(row.get("case_id", "")),
            enable_thinking=enable_thinking,
        )
        if example is not None:
            kept.append(example.tokens)
    kept.sort()
    total = len(rows)
    table = []
    for budget in budgets:
        survived = [tokens for tokens in kept if tokens <= budget]
        table.append(
            {
                "max_length": budget,
                "rows": total,
                "kept": len(survived),
                "dropped": total - len(survived),
                "tokens": sum(survived),
                "longest": max(survived, default=0),
                "retained_fraction": round(len(survived) / total, 4) if total else 0.0,
            }
        )
    return table


def packing_summary(examples: Sequence[Example], *, batch_size: int) -> dict:
    """What one pass costs, so a run can be planned before it is paid for."""
    tokens = sum(example.tokens for example in examples)
    trained = sum(example.trained_tokens for example in examples)
    return {
        "examples": len(examples),
        "tokens": tokens,
        "trained_tokens": trained,
        "longest": max((example.tokens for example in examples), default=0),
        "optimizer_steps_per_epoch": (len(examples) + batch_size - 1) // batch_size,
        "trained_fraction": round(trained / tokens, 3) if tokens else 0.0,
    }
