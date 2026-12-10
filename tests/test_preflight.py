"""The gate's CPU-decidable half, and proof that its device half refuses to guess.

Everything a card must answer is marked ``gpu`` and skips with the reason rather than passing
against a stub: a green parity check that never touched a kernel is the one outcome this gate
exists to prevent. The tests without the marker assert the device helpers *refuse* when there is no
device, which is the closest thing to that guarantee a machine without CUDA can check.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import scripts.preflight_gpu as preflight
from partcraft.training import IGNORE_INDEX, retention_table

GPU_REASON = (
    "no CUDA device on this machine, and this check only means something on the rented box; run "
    "`python scripts/preflight_gpu.py` there instead of passing it on a stub"
)


def cuda_available() -> bool:
    try:
        import torch
    except ImportError:
        return False
    return bool(torch.cuda.is_available())


requires_gpu = pytest.mark.skipif(not cuda_available(), reason=GPU_REASON)


class RecordingTokenizer:
    """After the real template: one token per character, and it remembers how it was called."""

    def __init__(self) -> None:
        self.calls: list[dict] = []

    def apply_chat_template(
        self, messages, *, tokenize=False, add_generation_prompt=False, **kwargs
    ) -> str:
        self.calls.append(dict(kwargs))
        markup = 8
        return "x" * (markup + sum(len(str(message["content"])) for message in messages))

    def encode(self, text, *, add_special_tokens=True):
        return [ord(character) for character in text]


def row(case_id: str, characters: int) -> dict:
    return {
        "case_id": case_id,
        "messages": [
            {"role": "system", "content": "s"},
            {"role": "user", "content": "u"},
            {"role": "assistant", "content": "a" * max(characters, 1)},
        ],
        "train_on": [2],
    }


# --- configuration ----------------------------------------------------------------


def test_lengths_parse_in_order_and_reject_nonsense():
    assert preflight.parse_lengths("16384,8192") == [16384, 8192]
    with pytest.raises(ValueError):
        preflight.parse_lengths(" , ")
    with pytest.raises(ValueError):
        preflight.parse_lengths("0")


def test_expect_sm_defaults_to_the_a16_part_and_an_empty_string_accepts_anything():
    assert preflight.parse_sm("8.6") == (8, 6)
    assert preflight.parse_sm("") is None


def test_the_parser_defaults_match_what_the_runbook_quotes():
    arguments = preflight.build_parser().parse_args(["--json", "out.json"])
    assert preflight.parse_sm(arguments.expect_sm) == preflight.A16_CAPABILITY
    assert arguments.steps == 20
    assert arguments.safe_length == 16384
    assert arguments.fla_fallback == "fail"
    assert preflight.parse_lengths(arguments.lengths) == [8192, 16384, 24576, 32768, 65536]


# --- the fla version, which is the difference between learning and noise -------------


@pytest.mark.parametrize("version", ["0.5.2", "0.5.1", "0.4.9"])
def test_every_fla_below_the_fixed_line_is_refused(version):
    status, detail = preflight.fla_verdict(version)
    assert status == "fail"
    assert "0.6.0" in detail


def test_the_known_buggy_release_is_named_and_not_just_version_compared():
    status, detail = preflight.fla_verdict("0.5.2")
    assert status == "fail"
    assert "gradient" in detail


@pytest.mark.parametrize("version", ["0.6.0", "0.6.1", "0.7.0"])
def test_the_fixed_line_is_accepted(version):
    assert preflight.fla_verdict(version)[0] == "ok"


def test_an_absent_fla_is_a_failure_rather_than_a_downgrade():
    """Proceeding on the 2.9x-slower reference path has to be an explicit choice."""
    status, detail = preflight.fla_verdict(None)
    assert status == "fail"
    assert "slower" in detail


# --- what the measured rate projects to ---------------------------------------------


def test_projected_hours_turns_a_rate_into_rented_time():
    assert preflight.projected_hours(9_280_000, 220) == pytest.approx(11.72, abs=0.01)
    assert preflight.projected_hours(9_280_000, 0) is None
    assert preflight.projected_hours(0, 220) is None


def test_two_cards_halve_the_projection_and_nothing_else():
    one = preflight.project(mean_tokens=1856, tokens_per_second=220, cards=1)
    two = preflight.project(mean_tokens=1856, tokens_per_second=220, cards=2)
    assert one["tokens"] == two["tokens"] == 9_280_000
    assert two["hours"] == pytest.approx(one["hours"] / 2, abs=0.01)


# --- the exit code, which is the whole point ----------------------------------------


def check(name: str, status: str) -> dict[str, str]:
    return {"name": name, "status": status, "detail": f"{name} is {status}"}


def run(length: int, status: str = "ok") -> dict:
    return {"max_length": length, "status": status, "tokens_per_second": 100.0, "peak_gib": 7.0}


def test_a_wrong_card_stops_the_run_before_it_starts():
    code, summary = preflight.decide(
        [check("sm", "fail")], [run(16384)], fallback="fail", safe_length=16384
    )
    assert code == preflight.EXIT_UNUSABLE
    assert "sm" in summary


def test_a_broken_kernel_stops_even_when_a_smoke_run_would_have_fitted():
    code, _ = preflight.decide(
        [check("fla grad parity", "fail")], [run(16384)], fallback="fail", safe_length=16384
    )
    assert code == preflight.EXIT_UNUSABLE


def test_the_fallback_turns_a_broken_kernel_into_a_known_price_rather_than_a_stop():
    code, summary = preflight.decide(
        [check("fla grad parity", "fail")],
        [run(16384)],
        fallback="reference",
        safe_length=16384,
    )
    assert code == preflight.EXIT_DEGRADED
    assert "uninstall" in summary


def test_a_smoke_run_below_the_safe_length_is_not_a_pass():
    code, summary = preflight.decide(
        [check("sm", "ok")], [run(8192)], fallback="fail", safe_length=16384
    )
    assert code == preflight.EXIT_UNUSABLE
    assert "8192" in summary


def test_no_completed_run_is_a_failure_rather_than_an_empty_success():
    code, _ = preflight.decide(
        [check("sm", "ok")], [run(16384, "oom")], fallback="fail", safe_length=16384
    )
    assert code == preflight.EXIT_UNUSABLE


def test_a_clean_gate_returns_zero():
    code, summary = preflight.decide(
        [check("sm", "ok"), check("fla op parity", "ok")],
        [run(8192), run(16384), run(24576, "oom")],
        fallback="fail",
        safe_length=16384,
    )
    assert code == preflight.EXIT_OK
    assert "16384" in summary


# --- retention, the decision a CPU can still make -----------------------------------


def test_retention_drops_a_row_whole_and_counts_what_it_cost():
    rows = [row("short", 100), row("long", 5000)]
    table = retention_table(RecordingTokenizer(), rows, [1024, 8192], enable_thinking=True)

    small, large = table
    assert small["dropped"] == 1
    assert small["kept"] == 1
    assert small["retained_fraction"] == 0.5
    assert large["dropped"] == 0
    assert large["retained_fraction"] == 1.0


def test_retention_reports_the_longest_row_that_survived_not_the_longest_row():
    rows = [row("short", 100), row("long", 5000)]
    table = retention_table(RecordingTokenizer(), rows, [1024], enable_thinking=True)
    assert table[0]["longest"] < 200, "the dropped row must not set the length"


def test_retention_does_not_re_tokenise_for_each_budget():
    """Cost has to scale with the corpus, not with how many budgets you ask about."""
    one = RecordingTokenizer()
    retention_table(one, [row("a", 40), row("b", 300)], [1024])
    many = RecordingTokenizer()
    retention_table(many, [row("a", 40), row("b", 300)], [1024, 2048, 4096])
    assert len(many.calls) == len(one.calls)


def test_retention_asks_for_thinking_by_default():
    """The bug that started this: the template silently rendered without a think block."""
    tokenizer = RecordingTokenizer()
    retention_table(tokenizer, [row("a", 40)], [1024])
    assert tokenizer.calls[0].get("enable_thinking") is True


def test_a_retention_row_carries_exactly_the_keys_the_runbook_quotes():
    table = retention_table(RecordingTokenizer(), [row("a", 40)], [1024])
    assert set(table[0]) == {
        "max_length",
        "rows",
        "kept",
        "dropped",
        "tokens",
        "longest",
        "retained_fraction",
    }


def test_an_empty_corpus_divides_by_nothing_without_raising():
    assert retention_table(RecordingTokenizer(), [], [1024])[0]["retained_fraction"] == 0.0


# --- the table an operator reads at 3 a.m. ------------------------------------------


def test_the_human_table_carries_the_verdicts_and_the_hours():
    report = {
        "projections": [preflight.project(mean_tokens=1856, tokens_per_second=220, cards=1)],
        "retention": retention_table(RecordingTokenizer(), [row("a", 40)], [1024]),
    }
    text = preflight.render_table(
        [check("sm", "ok")], [run(16384)], report
    )
    assert "sm" in text
    assert "16384" in text
    assert "11.7 h" in text
    assert "1024" in text


def test_the_table_survives_a_run_with_no_benchmarks_at_all():
    text = preflight.render_table([check("torch", "fail")], [], {})
    assert "torch" in text


# --- the device helpers refuse instead of inventing numbers -------------------------


class NoDeviceCuda:
    @staticmethod
    def is_available() -> bool:
        return False


class NoDeviceTorch:
    cuda = NoDeviceCuda()
    __version__ = "0.0.0+stub"
    version = type("Version", (), {"cuda": None})()


def test_require_cuda_refuses_when_there_is_no_device(monkeypatch):
    monkeypatch.setattr(preflight, "_torch", lambda: NoDeviceTorch())
    with pytest.raises(RuntimeError, match="no CUDA device"):
        preflight.require_cuda()


def test_the_environment_check_reports_the_absence_rather_than_passing(monkeypatch):
    monkeypatch.setattr(preflight, "_torch", lambda: NoDeviceTorch())
    checks = {entry["name"]: entry["status"] for entry in preflight.check_environment()}
    assert checks["cuda"] == "fail"
    assert "sm" not in checks, "a missing device must not produce a card verdict"


# --- the half that only the rented box can answer ----------------------------------


@pytest.mark.gpu
@requires_gpu
def test_the_card_is_the_part_the_memory_budget_was_computed_against():
    checks = {entry["name"]: entry for entry in preflight.check_environment()}
    assert checks["cuda"]["status"] == "ok"
    assert checks["sm"]["status"] == "ok", checks["sm"]["detail"]
    assert checks["bf16"]["status"] == "ok"


@pytest.mark.gpu
@requires_gpu
def test_the_gdn_kernel_agrees_with_the_pytorch_reference_at_op_level():
    result = preflight.check_gdn_ops(tf32=False)
    assert result["grad_cosine"], "the op check produced no gradients"
    worst = min(result["grad_cosine"].values())
    assert worst >= preflight.PARITY_FLOOR, result["grad_cosine"]
    assert min(result["repeat_cosine"].values()) >= preflight.REPEAT_FLOOR


@pytest.mark.gpu
@requires_gpu
def test_twenty_qlora_steps_fit_at_the_safe_length():
    result = preflight.smoke_run(
        base="Qwen/Qwen3.5-4B",
        rows_path=Path("data/sft/corpus-vault.jsonl"),
        max_length=16384,
        steps=20,
        loss_chunk=256,
        rank=0,
        device_index=0,
    )
    assert result["status"] == "ok", result.get("note")
    assert result["peak_gib"] > 0
    assert result["tokens_per_second"] > 0


def test_the_mask_used_by_the_smoke_run_is_the_trained_one():
    """Padding must never carry loss, or the smoke run measures a loss training never pays."""
    assert IGNORE_INDEX == -100


# --- the retry that turns a failed length into a measured ceiling --------------------


def test_the_plain_run_is_the_control_and_is_never_retried_away():
    """Offload is slower; it only earns its place when the sequence did not fit at all."""
    assert preflight.needs_offload_retry({"status": "ok"}, offload=False, retry=True) is False


def test_an_out_of_memory_length_is_retried_with_offload():
    assert preflight.needs_offload_retry({"status": "oom"}, offload=False, retry=True) is True


def test_a_run_that_already_used_offload_is_not_retried_again():
    assert preflight.needs_offload_retry({"status": "oom"}, offload=True, retry=True) is False


def test_the_retry_can_be_switched_off_for_a_clean_control_sweep():
    assert preflight.needs_offload_retry({"status": "oom"}, offload=False, retry=False) is False


def test_an_offloaded_run_reports_what_it_moved():
    """A smoke row that claims offload but reports zero moved means the hooks never fired."""
    run = {"max_length": 65536, "status": "ok", "offload": True, "offloaded_gib": 10.7,
           "tokens_per_second": 40.0, "peak_gib": 8.3}
    text = preflight.render_table([check("sm", "ok")], [run], {})
    assert "offload" in text
    assert "65536" in text


@pytest.mark.gpu
@requires_gpu
def test_sixty_four_k_fits_once_the_activations_live_on_the_host():
    """The claim the offload exists for, measured on the card instead of argued on paper."""
    result = preflight.smoke_run(
        base="Qwen/Qwen3.5-4B",
        rows_path=Path("data/sft/corpus-vault.jsonl"),
        max_length=65536,
        steps=2,
        loss_chunk=256,
        rank=0,
        device_index=0,
        offload=True,
    )
    assert result["status"] == "ok", result.get("note")
    assert result["offloaded_gib"] > 1.0, "the hooks moved nothing, so this number proves nothing"
    assert result["peak_gib"] < 16.0


def test_gdn_bindings_finds_the_decorated_torch_name():
    """transformers 5.x decorates its own torch_ function; skipping torch_ found nothing at all."""
    from scripts.preflight_gpu import gdn_bindings

    def torch_chunk_gated_delta_rule(*args, **kwargs):
        return None

    def torch_recurrent_gated_delta_rule(*args, **kwargs):
        return None

    module = type("m", (), {})()
    module.torch_chunk_gated_delta_rule = torch_chunk_gated_delta_rule
    module.torch_recurrent_gated_delta_rule = torch_recurrent_gated_delta_rule
    module.something_else = lambda: None

    assert sorted(gdn_bindings(module)) == [
        "torch_chunk_gated_delta_rule",
        "torch_recurrent_gated_delta_rule",
    ]


def test_gdn_bindings_ignores_unrelated_names():
    from scripts.preflight_gpu import gdn_bindings

    module = type("m", (), {})()
    module.attention = lambda: None
    module.gated_delta_rule_flag = 1  # not callable

    assert gdn_bindings(module) == []
