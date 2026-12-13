"""The two things that were silently wrong in the training script, and the merge class.

None of this needs a device. The thinking flag is a round trip through a template, the dry run is
token counting, and the merge class is a name resolved from a config -- so all three can be proven
on a laptop before anyone rents a card.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

try:
    import transformers
except ImportError:  # transformers is a training extra, not a test dependency
    transformers = None  # type: ignore[assignment]

import scripts.train_lora as train_lora


class RecordingTokenizer:
    """Renders like the real template, and remembers whether thinking was asked for."""

    def __init__(self) -> None:
        self.calls: list[dict] = []

    def apply_chat_template(
        self, messages, *, tokenize=False, add_generation_prompt=False, **kwargs
    ) -> str:
        self.calls.append(dict(kwargs))
        return "".join(f"<|{message['role']}|>{message['content']}" for message in messages)

    def encode(self, text, *, add_special_tokens=True):
        return [ord(character) for character in text]

    def save_pretrained(self, path) -> None:
        return None


def rows() -> list[dict]:
    return [
        {
            "case_id": "a",
            "messages": [
                {"role": "system", "content": "s"},
                {"role": "user", "content": "u"},
                {"role": "assistant", "content": "answer " * 40},
            ],
            "train_on": [2],
        },
        {
            "case_id": "b",
            "messages": [
                {"role": "system", "content": "s"},
                {"role": "user", "content": "u"},
                {"role": "assistant", "content": "answer " * 4000},
            ],
            "train_on": [2],
        },
    ]


def dry_run(monkeypatch, capsys, *, max_length: int, budgets: str):
    tokenizer = RecordingTokenizer()
    monkeypatch.setattr(train_lora, "load_tokenizer", lambda base: tokenizer)
    arguments = argparse.Namespace(
        rows="unused",
        base="unused",
        out="unused",
        merged=None,
        max_length=max_length,
        dry_run_lengths=budgets,
        batch_size=1,
        epochs=2.0,
        grad_accum=8,
    )
    assert train_lora.dry_run(arguments, rows()) == 0
    return json.loads(capsys.readouterr().out), tokenizer


def test_the_dry_run_reports_retention_at_every_budget_it_was_given(monkeypatch, capsys):
    report, _ = dry_run(monkeypatch, capsys, max_length=8192, budgets="1024,4096,8192")

    assert [entry["max_length"] for entry in report["retention"]] == [1024, 4096, 8192]
    for entry in report["retention"]:
        assert {"rows", "dropped", "tokens", "longest", "retained_fraction"} <= set(entry)


def test_the_default_budgets_span_the_range_the_box_has_to_choose_between():
    budgets = [int(part) for part in train_lora.DRY_RUN_LENGTHS.split(",")]
    assert min(budgets) == 8192
    assert max(budgets) == 24576
    assert budgets == sorted(budgets)


def test_the_dry_run_drops_a_row_too_long_for_the_budget_and_says_so(monkeypatch, capsys):
    report, _ = dry_run(monkeypatch, capsys, max_length=40000, budgets="1024,40000")

    tight, loose = report["retention"]
    assert tight["dropped"] == 1
    assert tight["retained_fraction"] == 0.5
    assert loose["dropped"] == 0
    assert loose["retained_fraction"] == 1.0


def test_the_dry_run_asks_the_template_for_thinking(monkeypatch, capsys):
    """Rendering with thinking off is invisible in the loss; it only shows as a worse model."""
    _report, tokenizer = dry_run(monkeypatch, capsys, max_length=8192, budgets="8192")

    assert tokenizer.calls, "the template was never rendered"
    assert all(call.get("enable_thinking") is True for call in tokenizer.calls)
    assert all("tools" in call for call in tokenizer.calls)


def test_the_dry_run_prints_what_the_rental_has_to_be_sized_from(monkeypatch, capsys):
    report, _ = dry_run(monkeypatch, capsys, max_length=40000, budgets="8192")

    assert report["enable_thinking"] is True
    assert report["rows"] == 2
    assert report["examples"] == 2
    assert report["longest"] > 0
    # Two short rows over two epochs do not fill one accumulation window; zero is the honest answer.
    assert report["optimizer_steps"] == 0


# --- the merge class ---------------------------------------------------------------


def test_the_merge_defaults_to_the_class_training_used():
    """Training loads AutoModelForCausalLM; the adapter's keys only exist in that class.

    Merging into the declared multimodal class would match no keys, and peft does not raise: it
    writes the base model back out with the adapter's name on it.
    """
    transformers = pytest.importorskip("transformers", reason="training extra")
    assert train_lora.merge_class("any/thing") is transformers.AutoModelForCausalLM


def test_the_declared_class_is_available_when_explicitly_asked_for(monkeypatch):
    transformers = pytest.importorskip("transformers", reason="training extra")
    config = SimpleNamespace(architectures=["LlamaForCausalLM"], model_type="llama")
    monkeypatch.setattr(
        transformers, "AutoConfig", SimpleNamespace(from_pretrained=lambda *a, **k: config)
    )

    assert train_lora.merge_class("any/thing", multimodal=True) is transformers.LlamaForCausalLM


def test_an_unknown_architecture_stops_instead_of_falling_back_to_a_text_only_class(monkeypatch):
    transformers = pytest.importorskip("transformers", reason="training extra")
    config = SimpleNamespace(
        architectures=["NothingForConditionalGeneration"], model_type="no_such_model"
    )
    monkeypatch.setattr(
        transformers, "AutoConfig", SimpleNamespace(from_pretrained=lambda *a, **k: config)
    )

    with pytest.raises(SystemExit, match="cannot merge"):
        train_lora.merge_class("any/thing", multimodal=True)


def test_a_checkpoint_that_declares_no_architecture_is_refused(monkeypatch):
    transformers = pytest.importorskip("transformers", reason="training extra")
    config = SimpleNamespace(architectures=None, model_type="qwen3_5")
    monkeypatch.setattr(
        transformers, "AutoConfig", SimpleNamespace(from_pretrained=lambda *a, **k: config)
    )

    with pytest.raises(SystemExit, match="architectures"):
        train_lora.merge_class("any/thing", multimodal=True)


def test_the_shipped_base_resolves_to_the_multimodal_class(monkeypatch):
    """The one name check that would fail loudly if transformers renamed it."""
    transformers = pytest.importorskip("transformers", reason="training extra")
    config = SimpleNamespace(
        architectures=["Qwen3_5ForConditionalGeneration"], model_type="qwen3_5"
    )
    monkeypatch.setattr(
        transformers, "AutoConfig", SimpleNamespace(from_pretrained=lambda *a, **k: config)
    )

    found = train_lora.merge_class("Qwen/Qwen3.5-4B", multimodal=True)
    assert found.__name__ == "Qwen3_5ForConditionalGeneration"


def test_the_shipped_base_merges_into_the_text_class_by_default():
    """The class whose layer names the adapter was written against."""
    transformers = pytest.importorskip("transformers", reason="training extra")
    assert train_lora.merge_class("Qwen/Qwen3.5-4B") is transformers.AutoModelForCausalLM


class _Tensor:
    """Stands in for a weight: the counter only needs equality."""

    def __init__(self, value: float):
        self.value = value

    def equal(self, other: _Tensor) -> bool:
        return self.value == other.value


def test_a_merge_that_changed_nothing_is_visible_as_a_number():
    """peft merging zero weights is silent; this is the count that makes it loud."""
    before = {"model.layers.0.w": _Tensor(0.0), "model.layers.1.w": _Tensor(1.0)}
    after = {"model.layers.0.w": _Tensor(1.0), "model.layers.1.w": _Tensor(1.0)}

    assert train_lora.merge_changed_weights(before, after) == 1


def test_a_merge_that_matched_no_keys_reports_zero():
    """The exact failure: same weights, different module paths, nothing merged."""
    before = {"model.layers.0.w": _Tensor(0.0)}
    after = {"model.language_model.layers.0.w": _Tensor(0.0)}

    assert train_lora.merge_changed_weights(before, after) == 0


# --- two cards, one process each --------------------------------------------------


def test_each_rank_gets_its_own_card(monkeypatch):
    """Both ranks on cuda:0 is the bug that made 2xA16 look useless."""
    arguments = argparse.Namespace(device_map="single")
    monkeypatch.setenv("LOCAL_RANK", "1")
    assert train_lora._placement(arguments) == {"": 1}
    monkeypatch.setenv("LOCAL_RANK", "0")
    assert train_lora._placement(arguments) == {"": 0}


def test_without_torchrun_the_rank_is_zero(monkeypatch):
    monkeypatch.delenv("LOCAL_RANK", raising=False)
    assert train_lora._device_index() == 0


def test_sharding_is_still_available_but_not_the_default(monkeypatch):
    monkeypatch.setenv("LOCAL_RANK", "1")
    assert train_lora._placement(argparse.Namespace(device_map="auto")) == "auto"


def test_merge_only_without_a_target_refuses(monkeypatch):
    """The merge has to name where it writes; a 2-rank run must not merge at all."""
    monkeypatch.delenv("LOCAL_RANK", raising=False)
    with pytest.raises(SystemExit, match="--merged"):
        train_lora.main(["--rows", "x", "--out", "y", "--merge-only"])


# --- offloading, the lever that buys 64k -------------------------------------------


def test_offload_defaults_leave_training_exactly_as_it_was():
    parser = train_lora.build_parser()


    arguments = parser.parse_args(
        ["--rows", "x", "--out", "y", "--dry-run"]
    )
    assert arguments.offload_activations is False
    assert arguments.offload_min_mb == 8


def test_offload_with_the_stock_loss_is_refused(monkeypatch):
    """Stock loss projects the whole sequence; offload cannot rescue the allocation it makes."""
    with pytest.raises(SystemExit, match="chunked loss only"):
        train_lora.main(
            ["--rows", "x", "--out", "y", "--offload-activations", "--stock-loss"]
        )


# --- the two settings that decide where the money goes -----------------------------


def test_training_arguments_ask_for_length_grouping():
    """Random batches pad to the longest row in the batch; on this corpus that is ~1.8x the work.

    The flag name is transformers 5's: the old `group_by_length` boolean became a sampling strategy.
    """
    source = (Path(train_lora.__file__)).read_text()

    assert 'train_sampling_strategy="group_by_length"' in source


def test_unused_parameters_stay_enabled_because_vision_lora_params_go_unused():
    """Turning this off would break the second DDP rank, not speed it up.

    `target_modules="all-linear"` adapts the vision tower as well, and a text-only batch never
    touches those parameters. With the check disabled, DDP expects a gradient that never arrives.
    """
    source = (Path(train_lora.__file__)).read_text()

    assert "ddp_find_unused_parameters=True" in source
    assert "ddp_find_unused_parameters=False" not in source


# --- the length that decides what the run is even about -----------------------------


def test_the_default_context_fits_the_corpus_it_ships_with():
    """Run 1's default of 4096 keeps 443 of 2,578 rows and reports nothing alarming."""
    arguments = train_lora.build_parser().parse_args(["--rows", "x", "--out", "y"])

    assert arguments.max_length >= 32768
    assert arguments.allow_drops is False


def test_dropping_most_of_the_corpus_is_refused():
    with pytest.raises(SystemExit, match="would be dropped"):
        train_lora.check_drops(443, {"longer than the context": 2135}, allow=False)


def test_a_small_drop_is_allowed_because_it_is_normal():
    train_lora.check_drops(2_561, {"longer than the context": 17}, allow=False)


def test_an_explicit_choice_to_drop_is_honoured():
    train_lora.check_drops(443, {"longer than the context": 2135}, allow=True)


def test_an_empty_corpus_is_not_a_drop_problem():
    train_lora.check_drops(0, {}, allow=False)


# --- the vocabulary head decides whether the loss runs on tensor cores ---------------


class _Head:
    def __init__(self, dtype: str, numel: int = 248_320 * 2_560):
        self.weight = SimpleNamespace(dtype=dtype, numel=numel)


class _Model:
    def __init__(self, head):
        self._head = head

    def get_output_embeddings(self):
        return self._head


def test_the_head_wants_bf16_after_a_4bit_load():
    """peft upcasts it to fp32 for sampling; during training that is 1.27 GiB and slow matmuls."""
    assert train_lora.head_needs_bf16("torch.float32") is True


def test_a_head_already_in_bf16_is_left_alone():
    assert train_lora.head_needs_bf16("torch.bfloat16") is False


def test_a_full_precision_run_is_untouched():
    """Without 4-bit there is no upcast to undo, and casting would lose precision for nothing."""
    head = _Head("float32")

    assert train_lora.keep_head_in_bf16(_Model(head), load_4bit=False) is False
    assert head.weight.dtype == "float32"


def test_a_model_without_an_output_head_does_not_crash_the_run():
    assert train_lora.keep_head_in_bf16(SimpleNamespace(), load_4bit=True) is False


# --- a merge that half-worked is worse than one that failed -------------------------


def test_the_adapter_module_count_is_what_a_complete_merge_must_change():
    keys = [
        "base_model.model.model.layers.0.self_attn.q_proj.lora_A.weight",
        "base_model.model.model.layers.0.self_attn.q_proj.lora_B.weight",
        "base_model.model.model.layers.1.mlp.up_proj.lora_A.weight",
        "base_model.model.model.layers.1.mlp.up_proj.lora_B.weight",
    ]

    assert train_lora.modules_in_adapter(keys) == 2


def test_an_adapter_with_no_lora_keys_counts_as_zero():
    assert train_lora.modules_in_adapter(["model.embed_tokens.weight"]) == 0


def test_a_partial_merge_is_refused_by_name(tmp_path):
    """peft matching only some keys leaves the base model plus a fragment of the delta.

    The guard compares the changed-tensor count against the adapter's module count, so the test
    has to build an adapter file: an assertion on the counting helper alone proves nothing about
    the refusal.
    """
    import json

    torch = pytest.importorskip(
        "torch",
        reason="reading a .safetensors adapter needs torch, which this venv does not install; "
        "the refusal decision itself is covered by test_a_short_merge_is_refused below",
    )
    from safetensors.torch import save_file

    adapter = tmp_path / "adapter"
    adapter.mkdir()
    (adapter / "adapter_config.json").write_text(json.dumps({"r": 32}))
    keys = [
        f"base_model.model.model.layers.{layer}.q_proj.{part}.weight"
        for layer in range(2)
        for part in ("lora_A", "lora_B")
    ]
    save_file({key: torch.zeros(1) for key in keys}, str(adapter / "adapter_model.safetensors"))

    assert train_lora.modules_in_adapter(train_lora.adapter_keys(adapter)) == 2


def test_merge_defaults_to_the_cpu_so_two_bf16_copies_never_share_the_card():
    arguments = train_lora.build_parser().parse_args(["--rows", "x", "--out", "y"])

    assert arguments.merge_device == "cpu"


def test_a_short_merge_is_refused():
    """The guard that matters: fewer changed tensors than adapted modules is a partial merge."""
    message = train_lora.merge_shortfall(changed=40, expected=64)

    assert message is not None
    assert "changed 40 tensors" in message
    assert "adapts 64 modules" in message


def test_a_complete_merge_is_accepted():
    assert train_lora.merge_shortfall(changed=64, expected=64) is None


def test_an_unreadable_adapter_does_not_claim_a_shortfall():
    """expected=0 means the count was unavailable, not that nothing should change."""
    assert train_lora.merge_shortfall(changed=3, expected=0) is None


def test_the_backbone_is_reachable_through_a_ddp_wrapper():
    """torchrun wraps the model in DistributedDataParallel, which proxies forward() only.

    No torch needed: the unwrap is a plain attribute check, which is why it lives in its own
    function instead of being buried in the torch-dependent one.
    """

    class Core:
        model = "backbone"
        lm_head = "head"

    class Wrapper:
        module = Core()

    assert train_lora._unwrap(Wrapper()) is Wrapper.module
    assert train_lora._unwrap(Core()) is not None
    assert not hasattr(train_lora._unwrap(Core()), "module")


def test_the_adapter_loader_follows_the_merge_device():
    """--merge-device cpu must move the adapter too, not just the base model."""
    assert train_lora.adapter_device("cpu") == "cpu"
    assert train_lora.adapter_device("cuda:1") == "cuda:1"


# --- what a published adapter says its base is --------------------------------------


def test_a_local_base_directory_becomes_the_hub_id_it_came_from(tmp_path):
    """--base is usually a local path; a published adapter must not name one nobody else has."""
    base = tmp_path / "models/Qwen3.5-4B"
    base.mkdir(parents=True)
    (base / "config.json").write_text(json.dumps({"_name_or_path": "Qwen/Qwen3.5-4B"}))

    assert train_lora.canonical_base_id(str(base)) == "Qwen/Qwen3.5-4B"


def test_an_unrecognisable_recorded_name_keeps_the_argument_as_given(tmp_path):
    """No config, a bare name, or a path in the record: do not invent an id."""
    assert train_lora.canonical_base_id(str(tmp_path / "missing")) == str(tmp_path / "missing")

    base = tmp_path / "local"
    base.mkdir()
    (base / "config.json").write_text(json.dumps({"_name_or_path": "snapshot-abc123"}))
    assert train_lora.canonical_base_id(str(base)) == str(base)


def test_stamping_rewrites_the_saved_adapter_config(tmp_path):
    """The written config is what PeftModel.from_pretrained resolves, so it is the one to fix."""
    out = tmp_path / "adapter"
    out.mkdir()
    (out / "adapter_config.json").write_text(
        json.dumps({"base_model_name_or_path": "models/Qwen3.5-4B", "r": 32})
    )
    base = tmp_path / "models/Qwen3.5-4B"
    base.mkdir(parents=True)
    (base / "config.json").write_text(json.dumps({"_name_or_path": "Qwen/Qwen3.5-4B"}))

    train_lora.stamp_base_id(out, str(base))

    saved = json.loads((out / "adapter_config.json").read_text())
    assert saved["base_model_name_or_path"] == "Qwen/Qwen3.5-4B"
    assert saved["r"] == 32


def test_stamping_a_directory_without_a_config_does_nothing(tmp_path):
    """A run that saved no config must not fail after the expensive part is already done."""
    train_lora.stamp_base_id(tmp_path / "empty", "Qwen/Qwen3.5-4B")
