"""Tests for the mask that decides what the student is taught."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from partcraft.training import (
    IGNORE_INDEX,
    _marker_offsets,
    _turn_spans,
    build_example,
    build_examples,
    load_rows,
    packing_summary,
    rendered_roles,
    rendered_turns,
)


class StubTokenizer:
    """A chat template whose tokens are one per character, so spans are visible."""

    def apply_chat_template(self, messages, *, tokenize=False, add_generation_prompt=False):
        parts = [f"<|{m['role']}|>{m['content']}<|end|>" for m in messages]
        return "".join(parts)

    def encode(self, text, *, add_special_tokens=True):
        return [ord(character) for character in text]


def decode(ids):
    return "".join(chr(i) for i in ids)


def conversation():
    return [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "make a plate"},
        {"role": "assistant", "content": "BROKEN"},
        {"role": "user", "content": "the program failed"},
        {"role": "assistant", "content": "FIXED"},
    ]


def test_only_the_listed_turns_carry_loss():
    """A repair transcript contains the program that failed; it must not be a target."""
    example = build_example(StubTokenizer(), conversation(), [4])

    trained = decode([token for token in example.labels if token != IGNORE_INDEX])

    assert "FIXED" in trained
    assert "BROKEN" not in trained
    assert "make a plate" not in trained
    assert "<|user|>" not in trained
    assert example.trained_tokens < example.tokens


def test_two_targets_train_on_both_turns():
    """A revision quotes an answer the harness accepted, so both turns are legitimate targets."""
    example = build_example(StubTokenizer(), conversation(), [2, 4])

    trained = decode([token for token in example.labels if token != IGNORE_INDEX])

    assert "BROKEN" in trained
    assert "FIXED" in trained
    assert "make a plate" not in trained


def test_a_row_that_does_not_fit_the_context_is_dropped_not_amputated():
    """A cut transcript teaches an answer to a question never seen."""
    tokenizer = StubTokenizer()

    assert build_example(tokenizer, conversation(), [4], max_length=999) is not None
    assert build_example(tokenizer, conversation(), [4], max_length=12) is None


def test_a_template_that_renders_earlier_turns_by_context_does_not_shift_the_mask():
    """Qwen3.5 opens a thinking block only on turns after the last query.

    Rendering a three-message prefix therefore produces a turn the five-message rendering produces
    differently, and a mask built from prefixes lands six tokens off -- inside the answer it means
    to teach, and over the user turn that follows. The mask must be built in the full rendering's
    coordinates.
    """

    class ContextualTokenizer(StubTokenizer):
        def apply_chat_template(self, messages, *, tokenize=False, add_generation_prompt=False):
            last_query = max(
                (i for i, m in enumerate(messages) if m["role"] == "user"), default=len(messages)
            )
            parts = []
            for index, message in enumerate(messages):
                body = message["content"]
                if message["role"] == "assistant" and index > last_query:
                    body = f"<think></think>{body}"
                parts.append(f"<|im_start|>{message['role']}\n{body}<|end|>\n")
            return "".join(parts)

    example = build_example(ContextualTokenizer(), conversation(), [2, 4])

    trained = decode([token for token in example.labels if token != IGNORE_INDEX])

    assert "BROKEN" in trained
    assert "FIXED" in trained
    assert "the program failed" not in trained
    assert "make a plate" not in trained


def test_a_row_truncated_away_from_its_answer_is_dropped_not_trained_on_nothing():
    tokenizer = StubTokenizer()

    example = build_example(tokenizer, conversation(), [2], max_length=6)

    assert example is None


def test_loading_refuses_a_target_that_is_not_an_assistant_turn(tmp_path):
    path = tmp_path / "rows.jsonl"
    path.write_text(
        '{"case_id": "a", "messages": [{"role": "user", "content": "x"},'
        ' {"role": "assistant", "content": "y"}], "train_on": [0]}\n'
    )

    with pytest.raises(ValueError, match="not an assistant turn"):
        load_rows(path)


def test_the_packing_summary_states_the_cost_of_an_epoch(tmp_path):
    tokenizer = StubTokenizer()
    rows = [
        {"case_id": "a", "messages": conversation(), "train_on": [4]},
        {"case_id": "b", "messages": conversation(), "train_on": [2, 4]},
    ]

    examples, dropped = build_examples(tokenizer, rows, max_length=4096)
    summary = packing_summary(examples, batch_size=2)

    assert dropped == {"longer than the context": 0, "nothing to train on": 0}
    assert summary["examples"] == 2
    assert summary["optimizer_steps_per_epoch"] == 1
    assert 0 < summary["trained_fraction"] < 1


def test_a_template_that_refuses_a_bare_system_prefix_still_masks_correctly():
    """Qwen raises "No user query found" on a system-only prefix.

    The prefix trick has to survive that: an assistant span comes from the prefixes around it, and
    the one immediately before an assistant turn always carries its user query.
    """

    class StrictTokenizer(StubTokenizer):
        def apply_chat_template(self, messages, *, tokenize=False, add_generation_prompt=False):
            if [m["role"] for m in messages] == ["system"]:
                raise ValueError("No user query found in messages.")
            return super().apply_chat_template(
                messages, tokenize=tokenize, add_generation_prompt=add_generation_prompt
            )

    example = build_example(StrictTokenizer(), conversation(), [4])

    trained = decode([token for token in example.labels if token != IGNORE_INDEX])
    assert "FIXED" in trained
    assert "BROKEN" not in trained


def test_thinking_is_off_for_training_and_the_template_is_told_so():
    """Base and tuned must be served with the same thinking mode.

    If the base model is evaluated while it emits <think> blocks and the fine-tune is not, the
    measured gain is partly a formatting change rather than a modelling one. Training renders with
    thinking off, and the renderer says so when the template supports it.
    """

    class ThinkingTokenizer(StubTokenizer):
        def __init__(self):
            self.calls = []

        def apply_chat_template(self, messages, *, tokenize=False, add_generation_prompt=False,
                                enable_thinking=True):
            self.calls.append(enable_thinking)
            text = super().apply_chat_template(
                messages, tokenize=tokenize, add_generation_prompt=add_generation_prompt
            )
            return "<|think|>THOUGHTS<|endthink|>" + text if enable_thinking else text

    tokenizer = ThinkingTokenizer()
    example = build_example(tokenizer, conversation(), [4])

    assert tokenizer.calls and not any(tokenizer.calls)
    assert "THOUGHTS" not in decode(example.input_ids)
    assert "FIXED" in decode([t for t in example.labels if t != IGNORE_INDEX])


def test_a_template_without_a_thinking_flag_still_works():
    """Parity is automatic when the template has no thinking mode to disable."""
    example = build_example(StubTokenizer(), conversation(), [4])

    assert "FIXED" in decode([t for t in example.labels if t != IGNORE_INDEX])


class ToolTokenizer:
    """A template that renders tool turns the way Qwen's does, one character per token."""

    def __init__(self):
        self.refused = False

    def apply_chat_template(self, messages, *, tokenize=False, add_generation_prompt=False,
                            **kwargs):
        parts = []
        for message in messages:
            role = message["role"]
            if role == "tool":
                parts.append(f"<|tool|>{message['content']}<|end|>")
                continue
            if role == "assistant" and message.get("tool_calls"):
                calls = "".join(
                    f"<|call|>{call['function']['name']}{call['function']['arguments']}<|/call|>"
                    for call in message["tool_calls"]
                )
                think = f"<|think|>{message.get('reasoning_content', '')}<|/think|>"
                parts.append(f"<|assistant|>{think}{calls}<|end|>")
                continue
            parts.append(f"<|{role}|>{message['content']}<|end|>")
        return "".join(parts)

    def encode(self, text, *, add_special_tokens=True):
        return [ord(character) for character in text]


def tool_conversation():
    return [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "make a knob"},
        {"role": "assistant", "content": "", "reasoning_content": "start with a box",
         "tool_calls": [{"id": "c1", "type": "function",
                         "function": {"name": "build", "arguments": '{"program": "A = 1"}'}}]},
        {"role": "tool", "tool_call_id": "c1", "content": "ok=True solid=1"},
        {"role": "assistant", "content": "```python\nA = 2\n```", "reasoning_content": "fixed"},
    ]


def test_a_tool_row_trains_the_calls_and_not_the_observations():
    """I2, amended for tool rows: the calls are the behaviour, the tool results are context."""
    example = build_example(ToolTokenizer(), tool_conversation(), [2, 4])

    trained = decode([token for token in example.labels if token != IGNORE_INDEX])

    assert "start with a box" in trained        # the reasoning that produced the call
    assert "build" in trained and '{"program": "A = 1"}' in trained
    assert "A = 2" in trained                   # the closing answer
    assert "ok=True solid=1" not in trained     # never trained on the kernel's own words
    assert "make a knob" not in trained


def test_a_tool_row_that_lost_its_answer_is_dropped_not_trained_on_a_prefix():
    example = build_example(ToolTokenizer(), tool_conversation(), [2, 4], max_length=50)

    assert example is None


def test_a_trainable_turn_starts_after_its_role_header():
    """The template writes `<|im_start|>assistant`; training it teaches it to write the header."""
    messages = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "a bracket"},
        {"role": "assistant", "content": "HELLO"},
    ]
    text = (
        "<|im_start|>system\nS<|im_end|>"
        "<|im_start|>user\na bracket<|im_end|>"
        "<|im_start|>assistant\nHELLO<|im_end|>"
    )

    offsets = _marker_offsets(text, messages)

    start, _ = offsets[2]
    assert text[start:].startswith("HELLO"), text[start:]
    assert "<|im_start|>" not in text[start:]


def test_the_mask_lines_up_with_the_real_qwen_template():
    """Invariant I2. A mask that is wrong is not visibly wrong; it only makes the loss curve lie.

    Skipped rather than approximated when the training extra or the tokenizer is unavailable: a stub
    tokenizer would pass this trivially, which is the one outcome worth preventing. Install the
    extra and re-run to get real coverage:

        uv pip install -e '.[train]'
        nix develop -c uv run pytest -q tests/test_training.py -k real_qwen
    """
    transformers = pytest.importorskip(
        "transformers",
        reason="needs the [train] extra: uv pip install -e '.[train]' (I2 unverified without it)",
    )
    try:
        tokenizer = transformers.AutoTokenizer.from_pretrained("Qwen/Qwen3.5-4B")
    except Exception as error:  # noqa: BLE001 - the reason matters more than the type
        pytest.skip(f"cannot fetch the Qwen3.5-4B tokenizer (I2 is unverified): {error}")

    messages = [
        {"role": "system", "content": "You are an expert CAD engineer."},
        {"role": "user", "content": "a 90 mm bracket"},
        {
            "role": "assistant",
            "reasoning_content": "The bracket needs 4 mm walls.",
            "content": "",
            "tool_calls": [{
                "id": "call_1",
                "type": "function",
                "function": {"name": "build", "arguments": '{"program": "result = 1"}'},
            }],
        },
        {"role": "tool", "tool_call_id": "call_1",
         "content": "FAIL wall_printable: 0.05mm at (14.2, 0.0, 0.7)mm"},
        {
            "role": "assistant",
            "reasoning_content": "Move the ear out by 2 mm.",
            "content": "",
            "tool_calls": [{
                "id": "call_2",
                "type": "function",
                "function": {"name": "edit", "arguments": '{"old": "a", "new": "b"}'},
            }],
        },
        {"role": "tool", "tool_call_id": "call_2", "content": "PASS: printable"},
        # A conversation has to end on an assistant turn or the template refuses to render it.
        {"role": "assistant", "content": "Bracket built: 90 mm wide, 4 mm walls."},
    ]
    # Turn 2 failed the gate and must not be trained; turn 4 produced the accepted part.
    example = build_example(tokenizer, messages, [4, 6], max_length=8192)
    assert example is not None, "the row should fit 8192 tokens"

    spans = [
        tokenizer.decode(
            [
                token
                for token, label in zip(example.input_ids, example.labels, strict=True)
                if label != -100
            ]
        )
    ]
    trained = "".join(spans)
    assert "<think" in trained, trained
    assert "Move the ear out by 2 mm." in trained, trained
    assert "</think" in trained, trained
    assert "<tool_call>" in trained or "<|tool_call|>" in trained, trained
    # Nothing that failed, nothing that answered, nothing that instructed.
    assert "0.05mm at (14.2" not in trained
    assert "The bracket needs 4 mm walls." not in trained
    assert "You are an expert CAD engineer." not in trained
    assert not trained.lstrip().startswith("<|im_start|>assistant")


class CollapsedToolTokenizer(StubTokenizer):
    """Qwen's two relevant habits together, which is the only way this bug shows up.

    It renders a run of `tool` messages as one `<|im_start|>user` turn, the way the real template
    wraps them in `<tool_response>`. And when thinking is on it strips the think block from an
    earlier assistant turn once a later user turn arrives, which is what makes the rendered text not
    a concatenation of its prefixes -- so the mask has to be placed by the turn markers.
    """

    def apply_chat_template(self, messages, *, tokenize=False, add_generation_prompt=False,
                            enable_thinking=True):
        parts: list[str] = []
        previous_was_tool = False
        for index, message in enumerate(messages):
            role = message["role"]
            if role == "tool":
                if not previous_was_tool:
                    parts.append(f"<|im_start|>user\n{message['content']}")
                else:
                    parts.append(f"\n{message['content']}")
                previous_was_tool = True
                continue
            previous_was_tool = False
            body = message["content"]
            if enable_thinking and role == "assistant" and "reasoning_content" in message:
                later_query = any(m["role"] == "user" for m in messages[index + 1 :])
                if not later_query:
                    body = f"<|think|>{message['reasoning_content']}<|/think|>{body}"
            parts.append(f"<|im_start|>{role}\n{body}<|im_end|>\n")
        return "".join(parts)


def tool_run_conversation():
    """Two tool observations in a row, which the template renders as a single user turn."""
    return [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "make a knob"},
        {"role": "assistant", "content": "", "reasoning_content": "start with a box",
         "tool_calls": [{"id": "c1", "type": "function",
                         "function": {"name": "build", "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": "c1", "content": "ok=True solid=1"},
        {"role": "tool", "tool_call_id": "c2", "content": "LEAKED_OBSERVATION"},
        {"role": "assistant", "content": "FIXED"},
    ]


def collapsed_conversation():
    """Eight messages that render as seven turns: two tool observations share one user turn.

    A later user turn is what makes the earlier assistant's think block disappear from the full
    render, so the prefixes are no longer prefixes and the mask has to be placed by turn markers.
    """
    return tool_run_conversation() + [
        {"role": "user", "content": "NOW_MAKE_IT_BLUE"},
        {"role": "assistant", "content": "NEXT_ANSWER"},
    ]


def test_a_run_of_tool_messages_does_not_shift_which_turn_is_trained():
    """`train_on` indexes messages; the marker route returns one span per rendered turn.

    A run of tool messages collapses to one turn, so indexing spans by message index lands on the
    neighbouring turn and trains the student on the user's next question instead of the answer.
    Nothing raises: the mask is simply wrong, which is the failure this code exists to prevent.
    """
    example = build_example(
        CollapsedToolTokenizer(), collapsed_conversation(), [5], enable_thinking=True
    )

    trained = decode([token for token in example.labels if token != IGNORE_INDEX])
    assert "FIXED" in trained
    assert "NOW_MAKE_IT_BLUE" not in trained
    assert "LEAKED_OBSERVATION" not in trained


def test_a_target_past_the_last_message_is_refused_by_name_not_by_traceback():
    """An index that addresses no message should say which turn, not raise IndexError."""
    with pytest.raises(ValueError, match="turn 8"):
        build_example(
            CollapsedToolTokenizer(), collapsed_conversation(), [8], enable_thinking=True
        )


def test_both_routes_place_the_same_turn_when_thinking_is_off():
    """With thinking off the prefixes are prefixes, and both routes must agree about message 5."""
    thinking_off = build_example(CollapsedToolTokenizer(), collapsed_conversation(), [5])
    on = build_example(
        CollapsedToolTokenizer(), collapsed_conversation(), [5], enable_thinking=True
    )

    off_text = decode([token for token in thinking_off.labels if token != IGNORE_INDEX])
    on_text = decode([token for token in on.labels if token != IGNORE_INDEX])
    assert "FIXED" in off_text
    assert "FIXED" in on_text


def test_the_turn_map_and_the_rendered_roles_cannot_drift_apart():
    """Two functions describe the same rendering; if either changes alone, this catches it."""
    messages = collapsed_conversation()

    assert rendered_turns(messages)[-1] + 1 == len(rendered_roles(messages))
    assert len(rendered_turns(messages)) == len(messages)


class MarkerTokenizer(StubTokenizer):
    """Renders the way Qwen does: one `<|im_start|>role\\n` marker per turn."""

    def apply_chat_template(self, messages, *, tokenize=False, add_generation_prompt=False,
                            enable_thinking=True):
        parts = []
        previous_was_tool = False
        for message in messages:
            role = message["role"]
            if role == "tool":
                if not previous_was_tool:
                    parts.append(f"<|im_start|>user\n<tool_response>{message['content']}")
                else:
                    parts.append(f"\n{message['content']}")
                previous_was_tool = True
                continue
            previous_was_tool = False
            parts.append(f"<|im_start|>{role}\n{message['content']}<|im_end|>\n")
        return "".join(parts)


def test_a_turn_does_not_swallow_the_next_turns_role_header():
    """The span must stop at the next marker, not at the next turn's content.

    Ending a turn where the next turn's content starts puts `<|im_start|>user\\n` inside the trained
    span, so the model is taught to write a header the template already writes for it. That is the
    one thing this function exists to avoid, and it only shows up on rows that render by marker
    rather than by prefix.
    """
    messages = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "make a clip"},
        {"role": "assistant", "content": "ANSWER"},
    ]
    text = MarkerTokenizer().apply_chat_template(messages)
    spans = _marker_offsets(text, messages)

    trained = text[spans[2][0] : spans[2][1]]
    assert trained == "ANSWER<|im_end|>\n"
    assert "<|im_start|>" not in trained


def test_no_span_contains_a_marker_except_the_first():
    messages = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "q"},
        {"role": "assistant", "content": "A"},
        {"role": "user", "content": "q2"},
        {"role": "assistant", "content": "A2"},
    ]
    text = MarkerTokenizer().apply_chat_template(messages)
    spans = _marker_offsets(text, messages)

    for index, (start, end) in enumerate(spans):
        assert "<|im_start|>" not in text[start:end], f"turn {index} swallowed a marker"
    assert [text[s:e] for s, e in spans][2].strip() == "A<|im_end|>"


class OffsettingTokenizer(StubTokenizer):
    """Reports token offsets, the way a fast tokenizer does, and counts its encodes."""

    def __init__(self):
        self.calls = 0

    def __call__(self, text, *, add_special_tokens=False, return_offsets_mapping=False):
        self.calls += 1
        offsets = [(index, index + 1) for index in range(len(text))]
        return {"input_ids": [ord(c) for c in text], "offset_mapping": offsets}


def test_spans_are_placed_with_one_pass_over_the_text():
    """Encoding a prefix per boundary is quadratic, and startup pays it for every row."""
    tokenizer = OffsettingTokenizer()
    messages = conversation()

    spans = _turn_spans(tokenizer, messages, [4], enable_thinking=False)

    assert tokenizer.calls == 1, f"encoded {tokenizer.calls} times, expected one pass"
    assert spans == _turn_spans(StubTokenizer(), messages, [4], enable_thinking=False)


def test_a_tokenizer_without_offsets_still_produces_the_same_spans():
    """The fallback must agree, or the optimisation silently changes the mask."""
    messages = conversation()

    with_offsets = _turn_spans(OffsettingTokenizer(), messages, [2, 4], enable_thinking=False)
    without = _turn_spans(StubTokenizer(), messages, [2, 4], enable_thinking=False)

    assert with_offsets == without


def test_a_dropped_row_says_why_so_the_fix_is_the_right_one():
    """``check_drops`` shows this key, so it must not claim "too long" for every drop."""
    rows = [{"case_id": "long", "messages": conversation(), "train_on": [4]}]

    examples, dropped = build_examples(StubTokenizer(), rows, max_length=4)

    assert examples == []
    assert dropped == {"longer than the context": 1, "nothing to train on": 0}


def test_a_negative_target_is_refused_instead_of_wrapping_to_the_last_turn():
    with pytest.raises(ValueError, match="turn -1"):
        build_example(StubTokenizer(), conversation(), [-1])


def _real_tokenizer_or_skip():
    """The Qwen3.5 tokenizer, from the HF cache; skipped loudly when it is not cached here."""
    snapshot = Path.home() / (
        ".cache/huggingface/hub/models--Qwen--Qwen3.5-4B/snapshots"
        "/851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"
    )
    if not snapshot.is_dir():
        pytest.skip(
            "the Qwen3.5-4B tokenizer is not in the local HF cache; this test needs the real "
            "tokenizer because the stub cannot exercise offset arithmetic"
        )
    transformers = pytest.importorskip("transformers", reason="training extra")
    return transformers.AutoTokenizer.from_pretrained(snapshot)


def test_parallel_tokenizing_produces_byte_identical_examples():
    """Threads only hide latency here; if they changed a mask, they would be a correctness bug.

    Checked against the real tokenizer on real corpus rows rather than a stub, because the thing
    being parallelised is exactly the offset arithmetic the stub cannot exercise.
    """
    tokenizer = _real_tokenizer_or_skip()
    path = Path("data/sft/corpus-v2-clean.jsonl")
    if not path.is_file():
        pytest.skip("corpus is not tracked in git; nothing real to compare against")

    rows = [json.loads(line) for line in path.read_text().splitlines()[:120] if line.strip()]

    serial, serial_dropped = build_examples(tokenizer, rows, max_length=32768, workers=1)
    parallel, parallel_dropped = build_examples(tokenizer, rows, max_length=32768, workers=8)

    assert serial_dropped == parallel_dropped
    assert [example.case_id for example in serial] == [example.case_id for example in parallel]
    for left, right in zip(serial, parallel, strict=True):
        assert left.input_ids == right.input_ids, left.case_id
        assert left.labels == right.labels, left.case_id
