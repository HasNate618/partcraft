"""The agent loop's protocol: refusals, the harness-held program, and what a row keeps.

No kernel, no network, no model. What is being tested is the bookkeeping that decides whether an
edit lands where the model meant it and whether the transcript is trainable, and both are silent
when they go wrong.
"""

from __future__ import annotations

import base64

import pytest

from partcraft.agent_loop import (
    BUILD,
    EDIT,
    ProgramState,
    ToolRefused,
    apply_edit,
    assistant_turn,
    census_text,
    failure_text,
    finished,
    parse_arguments,
    render_turn,
    resolve,
    strip_fence,
    tool_calls,
    tool_turn,
    train_on,
)

PROGRAM = "import cadquery as cq\nPOCKET = 9.2\nresult = cq.Workplane('XY').box(10, 10, POCKET)\n"

# A 1x1 PNG. render_turn encodes the bytes and never decodes them, so a real header is enough and
# the test does not need an imaging dependency.
PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def write_png(tmp_path, name: str = "render.png"):
    path = tmp_path / name
    path.write_bytes(PNG_BYTES)
    return path


def test_build_installs_the_program_the_harness_will_hold():
    state = ProgramState()

    program, note = resolve(state, BUILD, {"program": PROGRAM})

    assert program == PROGRAM.strip()
    assert state.program == program
    assert state.builds == 1
    assert "build" in note


def test_a_fenced_argument_is_accepted_because_output_style_leaks_into_tool_calls():
    fenced = "```python\nimport cadquery as cq\nresult = cq.Workplane('XY').box(1, 1, 1)\n```"

    program, _ = resolve(ProgramState(), BUILD, {"program": fenced})

    assert program.startswith("import cadquery as cq")
    assert "```" not in program


def test_an_edit_changes_one_passage_and_keeps_the_rest_byte_identical():
    state = ProgramState(program=PROGRAM)

    program, note = resolve(state, EDIT, {"old": "POCKET = 9.2", "new": "POCKET = 9.6"})

    assert program == PROGRAM.replace("9.2", "9.6")
    assert state.edits == 1
    assert state.builds == 1
    assert "edit" in note


def test_an_edit_that_matches_nothing_is_refused_rather_than_applied():
    """The model is editing a program it is not looking at. Guessing changes parts silently."""
    state = ProgramState(program=PROGRAM)

    with pytest.raises(ToolRefused, match="not in the current program"):
        resolve(state, EDIT, {"old": "POCKET = 9.9", "new": "POCKET = 9.6"})

    assert state.program == PROGRAM
    assert state.edits == 0


def test_an_ambiguous_edit_is_refused_instead_of_choosing_one_occurrence():
    state = ProgramState(program="A = 1\nB = 1\n")

    with pytest.raises(ToolRefused, match="appears 2 times"):
        resolve(state, EDIT, {"old": "= 1", "new": "= 2"})

    assert state.program == "A = 1\nB = 1\n"


def test_an_edit_before_a_build_is_refused_with_the_reason():
    with pytest.raises(ToolRefused, match="no program to edit yet"):
        resolve(ProgramState(), EDIT, {"old": "a", "new": "b"})


def test_an_empty_edit_needle_is_refused_because_it_would_prepend_the_replacement():
    with pytest.raises(ToolRefused, match="was empty"):
        apply_edit(PROGRAM, "", "x")


def test_an_unknown_tool_names_the_ones_that_exist():
    with pytest.raises(ToolRefused, match="build, edit"):
        resolve(ProgramState(), "run_python", {})


def test_arguments_arrive_as_a_json_string_and_may_arrive_as_an_object():
    assert parse_arguments('{"program": "x"}') == {"program": "x"}
    assert parse_arguments({"program": "x"}) == {"program": "x"}


def test_broken_arguments_are_reported_not_raised_at_the_caller():
    with pytest.raises(ToolRefused, match="not valid JSON"):
        parse_arguments("{program: x}")


def test_the_census_is_fixed_order_text_with_units_a_small_model_can_read():
    measurement = {
        "solid_count": 1, "valid": True, "watertight": True, "volume_mm3": 27000.0,
        "bbox_mm": {"x": 30.0, "y": 30.0, "z": 30.0},
    }
    gate = {
        "checks": {"one_solid": True, "fits_bed": True, "wall_printable": True, "sliced": True},
        "passes": True,
        "warnings": [],
        "wall_readings_mm": [2.1, 1.9],
    }

    text = census_text(measurement, gate)

    assert "bbox=30.0x30.0x30.0mm" in text
    assert "volume=27000.0mm3" in text
    # The verdict leads, so the model reads one line instead of scanning six PASSes.
    assert text.splitlines()[0].startswith("PASS")
    assert "wall_printable=PASS" in text


def test_a_failed_gate_names_the_failed_checks_rather_than_a_score():
    gate = {"checks": {"one_solid": True, "sliced": False}, "passes": False, "warnings": ["x"]}

    text = census_text({"solid_count": 1}, gate)

    assert text.splitlines()[0].startswith("FAIL")
    assert "sliced" in text.splitlines()[0]
    assert "warning: x" in text
    assert "score" not in text


def test_an_unmeasured_check_is_not_reported_as_a_failure():
    gate = {"checks": {"one_solid": True, "sliced": None}, "passes": True}

    assert "sliced=?" in census_text({"solid_count": 1}, gate)


def test_a_kernel_failure_carries_the_tail_of_its_traceback():
    text = failure_text({
        "stage": "execute", "code": "kernel_exception",
        "message": "StdFail_NotDone", "traceback": "line1\nline2\nline3",
    })

    assert "ok=False stage=execute code=kernel_exception" in text
    assert "StdFail_NotDone" in text
    assert "traceback:" in text and "line3" in text


def test_the_turn_keeps_the_tool_calls_and_the_reasoning():
    message = {
        "content": "", "reasoning_content": "pick 9.6 across flats",
        "tool_calls": [{"id": "c1", "type": "function",
                        "function": {"name": "build", "arguments": '{"program": "x"}'}}],
    }

    turn = assistant_turn(message)

    assert turn["reasoning_content"] == "pick 9.6 across flats"
    assert turn["tool_calls"][0]["function"]["name"] == "build"
    assert turn["tool_calls"][0]["id"] == "c1"


def test_a_tool_transcript_trains_every_assistant_turn_including_the_calls(tmp_path):
    """The calls are the behaviour; a row that trains only the last answer teaches one-shot only."""
    conversation = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "make a knob"},
        assistant_turn({"reasoning_content": "think", "content": "",
                        "tool_calls": [{"id": "c1", "function": {"name": "build",
                                                                "arguments": "{}"}}]}),
        tool_turn("c1", "ok=True"),
        render_turn(str(write_png(tmp_path))),
        assistant_turn({"content": "```python\nresult = ...\n```", "reasoning_content": "done"}),
        assistant_turn({"content": ""}),
    ]

    assert train_on(conversation) == [2, 5]


def test_the_model_finishes_by_answering_instead_of_calling():
    assert finished({"content": "```python\nresult = x\n```"}) is True
    assert finished({"content": "", "tool_calls": [{"id": "c"}]}) is False
    assert tool_calls({"tool_calls": [{"id": "c"}]}) == [{"id": "c"}]


def test_a_fence_with_no_closing_line_is_still_unwrapped():
    assert strip_fence("```python\nresult = x\n") == "result = x"


def test_the_render_turn_carries_the_png_bytes_and_no_path_to_them(tmp_path):
    """A path is worse than no picture: a text-only template prints it as though it were one.

    Verified defect: the student's context literally contained
    ``{'type': 'image_path', 'path': '/tmp/a.png'}``. The turn therefore carries the encoded bytes,
    and the machine-specific path has to be absent from every rendering of the conversation -- not
    merely from the image part, because the rendering that broke is the one that stringifies the
    whole content list.
    """
    png = write_png(tmp_path, "attempt-7.png")

    turn = render_turn(str(png))

    blocks = turn["content"]
    assert [block["type"] for block in blocks] == ["text", "image_url"]
    url = blocks[1]["image_url"]["url"]
    assert url.startswith("data:image/png;base64,")
    assert base64.b64decode(url.split(",", 1)[1]) == PNG_BYTES

    rendered = str(turn)
    assert "attempt-7.png" not in rendered
    assert "image_path" not in rendered
    assert str(tmp_path) not in rendered


def test_the_render_turn_is_a_function_of_the_bytes_it_was_given(tmp_path):
    """Same file, same turn: the harness holds the conversation, so a render must not vary."""
    png = write_png(tmp_path)

    assert render_turn(str(png)) == render_turn(str(png))


def test_the_census_wording_is_versioned_so_old_rows_stay_identifiable():
    """A transcript records what the model read; changing the wording cannot relabel it."""
    from partcraft.agent_loop import CENSUS_VERSION

    assert isinstance(CENSUS_VERSION, int) and CENSUS_VERSION >= 2
