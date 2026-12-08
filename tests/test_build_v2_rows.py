"""The dataset builder's decisions, and the pairing rule that matters most.

A row is a prompt, a trace, and the program that trace describes. The expensive mistakes are
silent: pairing a trace with a program from a different generation, or admitting a row whose part
never cleared the gate. Both are checked here without a slicer.
"""

from __future__ import annotations

import json

import pytest

from scripts.build_v2_rows import load_prompts, measurement_digest, rows_from_traces, trace_dirs


def _prompt_file(tmp_path, rows) -> object:
    path = tmp_path / "prompts.jsonl"
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n")
    return path


def _trace_dir(root, name, *, trace: str | None, program: str | None):
    directory = root / name
    directory.mkdir(parents=True)
    if trace is not None:
        (directory / "analysed.md").write_text(trace)
    if program is not None:
        (directory / "program.py").write_text(program)
    return directory


def test_trace_dirs_are_found_by_the_files_they_contain(tmp_path):
    _trace_dir(tmp_path, "model-01-hanger", trace="plan", program="x = 1")
    (tmp_path / "not-a-trace").mkdir()
    assert [path.name for path in trace_dirs(tmp_path)] == ["model-01-hanger"]


def test_a_trace_that_is_really_a_plan_is_not_a_training_row(tmp_path):
    """Under the 200-word floor the text is a specification, not reasoning."""
    (tmp_path / "p").mkdir()
    prompts = load_prompts(_prompt_file(tmp_path / "p", []))
    root = tmp_path / "traces"
    _trace_dir(root, "model-01-hanger", trace="a short plan", program="result = None")

    rows, skipped = rows_from_traces(root, prompts, min_trace_words=200)

    assert rows == []
    # No case id in the prompt bank, so it is refused before the length even matters.
    assert skipped["unknown_case"] == 1


def test_a_short_trace_is_skipped_before_its_program_is_ever_run(tmp_path):
    prompt_path = _prompt_file(tmp_path, [{"case_id": "01-hanger", "prompt": "a hanger"}])
    prompts = load_prompts(prompt_path)
    root = tmp_path / "traces"
    _trace_dir(root, "model-01-hanger", trace="too short", program="this is not python")

    rows, skipped = rows_from_traces(root, prompts, min_trace_words=200)

    assert rows == []
    assert skipped["trace_too_short"] == 1
    assert "program_does_not_run" not in skipped


def test_a_program_that_does_not_run_never_reaches_a_row(tmp_path):
    prompt_path = _prompt_file(tmp_path, [{"case_id": "01-hanger", "prompt": "a hanger"}])
    prompts = load_prompts(prompt_path)
    root = tmp_path / "traces"
    long_trace = " ".join(["word"] * 400)
    _trace_dir(root, "model-01-hanger", trace=long_trace, program="result = (unclosed")

    rows, skipped = rows_from_traces(root, prompts, min_trace_words=200)

    assert rows == []
    assert skipped["program_does_not_run"] == 1


def test_the_row_digest_is_the_one_the_renderer_stamps():
    """A row has to be tieable to the card and the measurement JSON it came from."""
    measurement = {"bbox_mm": {"x": 65.0}, "solid_count": 1}
    assert measurement_digest(measurement) == measurement_digest(dict(measurement))
    assert measurement_digest(measurement) != measurement_digest({"solid_count": 1})
    assert measurement_digest(None) is None


def test_load_prompts_keys_by_case_id(tmp_path):
    path = _prompt_file(
        tmp_path, [{"case_id": "01-hanger", "prompt": "a hanger", "prompt_style": "casual"}]
    )
    prompts = load_prompts(path)
    assert prompts["01-hanger"]["prompt"] == "a hanger"
    assert prompts["01-hanger"]["prompt_style"] == "casual"


@pytest.mark.slow
def test_a_gate_passing_trace_and_program_become_a_row(tmp_path):
    """End to end, including the slicer: the part and the trace from one generation."""
    prompt_path = _prompt_file(tmp_path, [{"case_id": "01-box", "prompt": "a 20 mm cube"}])
    prompts = load_prompts(prompt_path)
    root = tmp_path / "traces"
    program = "import cadquery as cq\nresult = cq.Workplane('XY').box(20, 20, 20)\n"
    _trace_dir(root, "model-01-box", trace=" ".join(["word"] * 300), program=program)

    rows, skipped = rows_from_traces(root, prompts, min_trace_words=200)

    assert skipped == {}
    assert len(rows) == 1
    row = rows[0]
    assert row["case_id"] == "01-box"
    assert row["prompt"] == "a 20 mm cube"
    assert row["teacher_model"] == "model"
    assert row["gate"]["passes"] is True
    # The digest comes from the attempt's own measurement, not from the manifest summary.
    assert row["measurement_sha256"]
    assert row["trace_words"] == 300
    assert row["measurement_sha256"]
    assert row["bbox_mm"]["x"] == pytest.approx(20.0, abs=0.01)


def _run_with_conversation(tmp_path, *, passes_gate=True, train_on=(2,), reasoning="word " * 300):
    run = tmp_path / "run"
    case = run / "01-hanger"
    case.mkdir(parents=True)
    (case / "case.json").write_text(json.dumps({"case": {"attempts": [
        {"index": 1, "measurement": {"bbox_mm": {"x": 80.0}, "solid_count": 1}},
    ]}}))
    (run / "manifest.jsonl").write_text(json.dumps({
        "case_id": "01-hanger", "prompt": "a hanger", "teacher_model": "fake/model",
        "passes_gate": passes_gate,
        "gate": {"checks": {"one_solid": True}, "passes": passes_gate, "warnings": []},
        "best": {"bbox_mm": {"x": 80.0}}, "sent_prompt_sha256": "abc", "best_index": 1,
    }) + "\n")
    messages = [
        {"role": "system", "content": "S"},
        {"role": "user", "content": "a hanger"},
        {"role": "assistant", "content": "```python\nA\n```", "reasoning_content": reasoning},
    ]
    (case / "conversation.json").write_text(json.dumps({
        "case_id": "01-hanger", "prompt": "a hanger", "messages": messages,
        "train_on": list(train_on), "row_shape": "transcript",
        "conversation_tokens_estimate": 4200, "conversation": None,
        "system_prompt_sha256": "def",
    }))
    return run


def test_a_transcript_row_is_the_conversation_that_passed_the_gate(tmp_path):
    from scripts.build_v2_rows import rows_from_transcripts

    run = _run_with_conversation(tmp_path)

    rows, skipped = rows_from_transcripts(run, min_trace_words=100)

    assert skipped == {}
    row = rows[0]
    assert row["row_shape"] == "transcript"
    assert row["train_on"] == [2]
    assert row["assistant_turns"] == 1
    assert row["messages"][2]["reasoning_content"].startswith("word")
    # Provenance: which prompt was really sent, and which system prompt it was sent with.
    assert row["sent_prompt_sha256"] == "abc"
    assert row["system_prompt_sha256"] == "def"
    assert row["gate"]["passes"] is True
    # The digest comes from the attempt's own measurement, not from the manifest summary.
    assert row["measurement_sha256"]


def test_a_transcript_whose_part_failed_the_gate_is_not_a_row(tmp_path):
    from scripts.build_v2_rows import rows_from_transcripts

    run = _run_with_conversation(tmp_path, passes_gate=False)

    rows, skipped = rows_from_transcripts(run, min_trace_words=100)

    assert rows == []
    assert skipped["gate_failed"] == 1


def test_a_transcript_with_nothing_trained_is_not_a_row(tmp_path):
    """A conversation that never produced a program teaches nothing worth reading."""
    from scripts.build_v2_rows import rows_from_transcripts

    run = _run_with_conversation(tmp_path, train_on=())

    rows, skipped = rows_from_transcripts(run, min_trace_words=100)

    assert rows == []
    assert skipped["no_trained_turn"] == 1


def test_a_tool_transcript_keeps_its_calls_and_its_final_program(tmp_path):
    """The row is the loop: the calls are the behaviour being taught, not decoration."""
    from scripts.build_v2_rows import rows_from_transcripts

    run = _run_with_conversation(tmp_path)
    path = run / "01-hanger" / "conversation.json"
    record = json.loads(path.read_text())
    record.update(row_shape="tool_transcript", tool_calls=2,
                  final_program="import cadquery as cq\nresult = None\n")
    path.write_text(json.dumps(record))

    rows, _ = rows_from_transcripts(run, min_trace_words=100)

    assert rows[0]["row_shape"] == "tool_transcript"
    assert rows[0]["tool_calls"] == 2
    assert rows[0]["final_program"].startswith("import cadquery")


def test_a_transcript_whose_only_thinking_is_a_plan_is_refused(tmp_path):
    from scripts.build_v2_rows import rows_from_transcripts

    run = _run_with_conversation(tmp_path, reasoning="short plan " * 5)

    rows, skipped = rows_from_transcripts(run, min_trace_words=200)

    assert rows == []
    assert skipped["trace_too_short"] == 1
