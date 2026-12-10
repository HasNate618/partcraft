"""The GGUF checks that decide whether a 4.5 GB file loads, without needing llama.cpp.

Every one of these is text parsing over what the converter wrote, which is why they can run on a
laptop: the expensive part is the conversion, and the part that decides whether it worked is not.
"""

from __future__ import annotations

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


def test_the_fused_ssm_layout_is_caught():
    problems = verify_dump(dump(blocks=32, fused=24, split=0))

    assert any("ssm_beta_alpha" in problem for problem in problems)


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
