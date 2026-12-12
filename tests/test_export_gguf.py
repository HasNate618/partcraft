"""The GGUF checks that decide whether a 4.5 GB file loads, without needing llama.cpp.

Every one of these is text parsing over what the converter wrote, which is why they can run on a
laptop: the expensive part is the conversion, and the part that decides whether it worked is not.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from scripts.export_gguf import (
    apply_patch,
    parse_block_count,
    tensor_names,
    verify_config,
    verify_dump,
)

GOOD_DUMP = """
qwen35.block_count              32
qwen35.embedding_length         2560
blk.0.ssm_beta.weight           q8_0
blk.0.ssm_alpha.weight          q8_0
blk.0.attn_q.weight             q8_0
blk.31.ssm_beta.weight          q8_0
blk.31.ssm_alpha.weight         q8_0
"""


def dump(*, blocks: int, fused: int = 0, split: int = 48, phantom: int = 0) -> str:
    """A dump shaped like the real one: 24 hybrid layers, each with two ssm tensors."""
    lines = [f"qwen35.block_count              {blocks}"]
    lines += [f"blk.{index}.ssm_beta_alpha.weight   q8_0" for index in range(fused)]
    for index in range(split // 2):
        lines.append(f"blk.{index}.ssm_beta.weight         q8_0")
        lines.append(f"blk.{index}.ssm_alpha.weight        q8_0")
    lines += [f"blk.{blocks}.attn_norm.weight       f32" for _ in range(phantom)]
    return "\n".join(lines)


def test_a_healthy_file_has_nothing_to_report():
    assert verify_dump(dump(blocks=32)) == []


def test_a_phantom_block_is_caught_by_name():
    """33 blocks for 32 layers is the config trap, and the runtime asks for blk.32."""
    problems = verify_dump(dump(blocks=33))

    assert any("block_count is 33" in problem for problem in problems)


def test_the_fused_ssm_layout_is_accepted_when_complete():
    """HEAD emits fused ssm_beta_alpha and its own loader reads it -- verified on a real Q8_0."""
    assert verify_dump(dump(blocks=32, fused=24, split=0)) == []


def test_a_wrong_fused_count_is_caught():
    """The count is the check now, not the layout: 24 Gated Delta Net layers, not 23."""
    problems = verify_dump(dump(blocks=32, fused=23, split=0))

    assert any("23 fused ssm_beta_alpha" in problem for problem in problems)


def test_a_wrong_split_count_is_caught():
    """24 Gated Delta Net layers means 48 split tensors, not 47."""
    problems = verify_dump(dump(blocks=32, split=46))

    assert any("expected 48" in problem for problem in problems)


def test_a_model_with_no_ssm_tensors_at_all_is_caught():
    problems = verify_dump(dump(blocks=32, split=0))

    assert any("not a hybrid model" in problem for problem in problems)


def test_block_count_is_read_whatever_the_spacing():
    assert parse_block_count("qwen35.block_count: 32") == 32
    assert parse_block_count("block_count = 32") == 32
    assert parse_block_count("nothing here") is None


def test_tensor_names_ignore_the_metadata_block():
    names = tensor_names(GOOD_DUMP)

    assert "blk.0.ssm_beta.weight" in names
    assert all(name.endswith(".weight") for name in names)


def test_a_multimodal_config_is_refused_before_converting():
    """The vision-bearing config is the one that bypasses the no-MTP guard."""
    problems = verify_config({"architectures": ["Qwen3_5ForConditionalGeneration"]})

    assert any("no-MTP guard" in problem for problem in problems)


def test_a_text_only_config_passes():
    assert verify_config({"architectures": ["Qwen3_5ForCausalLM"]}) == []


def test_a_config_with_no_architecture_is_refused():
    assert any("architectures" in problem for problem in verify_config({}))


def test_the_converter_patch_is_applied_once():
    source = "_SHARED_INPUT_MERGES = (\n    (r'x', ('a', 'b')),\n)\n"

    patched, changed = apply_patch(source)
    assert changed is True
    assert "_UNUSED_MERGES" in patched

    again, changed_again = apply_patch(patched)
    assert changed_again is False
    assert again == patched


# --- the dump check has to run, or it is a comment ---------------------------------


def _checkout(tmp_path, dump_text):
    """A llama.cpp checkout whose converter writes a file and whose dump prints ``dump_text``."""
    root = tmp_path / "llama.cpp"
    (root / "conversion").mkdir(parents=True)
    (root / "gguf-py" / "scripts").mkdir(parents=True)
    (root / "build" / "bin").mkdir(parents=True)
    (root / "convert_hf_to_gguf.py").write_text(
        "import sys, pathlib\n"
        "pathlib.Path(sys.argv[sys.argv.index('--outfile') + 1]).write_text('gguf')\n"
    )
    (root / "gguf-py" / "scripts" / "gguf_dump.py").write_text(
        "import sys\nprint(sys.argv[1] and " + repr(dump_text) + ")\n"
    )
    (root / "build" / "bin" / "llama-quantize").write_text("#!/bin/sh\nexit 0\n")
    # main() refuses a checkout with no pinned revision, so the fixture has to be a real repo.
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.email=test@example.com",
            "-c",
            "user.name=test",
            "-C",
            str(root),
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "fixture",
        ],
        check=True,
    )
    return root


def _merged(tmp_path, config):
    import json

    merged = tmp_path / "merged"
    merged.mkdir()
    (merged / "config.json").write_text(json.dumps(config))
    (merged / "model.safetensors").write_text("")
    return merged


def test_a_bad_dump_stops_the_export(tmp_path):
    """Reading the dump is the step a reader skips when the conversion looks like it worked."""
    import pytest

    from scripts.export_gguf import main

    merged = _merged(
        tmp_path,
        {
            "architectures": ["Qwen3_5ForCausalLM"],
            "num_hidden_layers": 32,
            "text_config": {"num_hidden_layers": 32},
        },
    )
    root = _checkout(tmp_path, "block_count = 33\nblk.32.attn_q.weight\n")

    with pytest.raises(SystemExit, match="did not convert cleanly"):
        main(
            [
                "--merged",
                str(merged),
                "--out-dir",
                str(tmp_path / "out"),
                "--llama-cpp",
                str(root),
            ]
        )


def test_apply_patches_refuses_a_checkout_with_no_converter(tmp_path):
    """Silently doing nothing looked exactly like a successful patch."""
    import pytest

    from scripts.export_gguf import main

    merged = _merged(
        tmp_path,
        {
            "architectures": ["Qwen3_5ForCausalLM"],
            "num_hidden_layers": 32,
            "text_config": {"num_hidden_layers": 32},
        },
    )
    root = _checkout(tmp_path, "block_count = 32\n")
    (root / "conversion" / "qwen.py").unlink(missing_ok=True)

    with pytest.raises(SystemExit, match="apply-patches found no"):
        main(
            [
                "--merged",
                str(merged),
                "--out-dir",
                str(tmp_path / "out"),
                "--llama-cpp",
                str(root),
                "--apply-patches",
            ]
        )


def test_the_dumper_prefers_the_installed_console_script(tmp_path, monkeypatch):
    """gguf-py/scripts/gguf_dump.py was removed upstream; hardcoding it fails a good file."""
    from scripts import export_gguf

    bindir = tmp_path / "bin"
    bindir.mkdir()
    dumper = bindir / "gguf-dump"
    dumper.write_text("#!/bin/sh\n")
    monkeypatch.setattr(export_gguf.sys, "executable", str(bindir / "python"))

    command = export_gguf._dump_command(tmp_path / "llama.cpp", tmp_path / "m.gguf")

    assert command[0] == str(dumper)
    assert command[-1] == str(tmp_path / "m.gguf")


def test_the_dumper_falls_back_to_the_legacy_script(tmp_path, monkeypatch):
    from scripts import export_gguf

    bindir = tmp_path / "bin"
    bindir.mkdir()
    monkeypatch.setattr(export_gguf.sys, "executable", str(bindir / "python"))
    legacy = tmp_path / "llama.cpp" / "gguf-py" / "scripts" / "gguf_dump.py"
    legacy.parent.mkdir(parents=True)
    legacy.write_text("")

    command = export_gguf._dump_command(tmp_path / "llama.cpp", tmp_path / "m.gguf")

    assert Path(command[0]).name in {"python", "python3", "python3.12"}


def test_no_dumper_is_a_clear_error(tmp_path, monkeypatch):
    import pytest

    from scripts import export_gguf

    bindir = tmp_path / "bin"
    bindir.mkdir()
    monkeypatch.setattr(export_gguf.sys, "executable", str(bindir / "python"))

    with pytest.raises(SystemExit, match="no GGUF dumper found"):
        export_gguf._dump_command(tmp_path / "llama.cpp", tmp_path / "m.gguf")


# --- the real gguf_dump format -------------------------------------------------------
#
# The fixtures above use the readout format this module was first written against
# (`name  dtype`). The dumper now prints `index | bytes | shape | dtype | name`, which
# the line-anchored regex read as zero tensors -- a healthy file reported as "not a
# hybrid model". These lines are copied from a real dump of an epoch-2 f16.


def _real_dump(*, blocks: int = 32, fused: int = 24) -> str:
    lines = [
        f"      8: UINT32     |        1 | qwen35.block_count = {blocks}",
        "      2:       2560 |  2560,     1,     1,     1 | F32     | blk.0.attn_norm.weight",
    ]
    for index in range(fused):
        lines.append(
            f"{index + 3:7d}:     163840 |  2560,    64,     1,     1 | F16     "
            f"| blk.{index}.ssm_beta_alpha.weight"
        )
    return "\n".join(lines)


def test_tensor_names_are_read_from_the_real_dump_format():
    names = tensor_names(_real_dump())

    assert "blk.0.ssm_beta_alpha.weight" in names
    assert "blk.0.attn_norm.weight" in names
    assert all(name.endswith(".weight") for name in names)


def test_a_healthy_real_dump_has_nothing_to_report():
    assert verify_dump(_real_dump()) == []


def test_a_real_dump_with_the_wrong_fused_count_is_caught():
    problems = verify_dump(_real_dump(fused=23))

    assert any("23 fused ssm_beta_alpha" in problem for problem in problems)


def test_apply_patch_refuses_a_result_that_no_longer_compiles():
    """On a converter whose context differs from the pattern, the replacement dedents a line
    into a block it does not belong to. Writing that file moves the failure into the converter
    with a misleading traceback; refusing here keeps the checkout intact."""
    source = (
        "class Converter:\n"
        "    _SHARED_INPUT_MERGES = (\n"
        "        (r'x', ('a', 'b')),\n"
        "    )\n"
        "    def build(self):\n"
        "        pass\n"
    )

    try:
        apply_patch(source)
    except ValueError as error:
        assert "--no-mtp" in str(error)
    else:
        raise AssertionError("apply_patch accepted text that does not compile")
