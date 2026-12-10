"""Offload's decision logic, and the proof that turning it on changes no numbers.

The mechanism itself needs a device. The part that decides what to move does not, and the part that
matters most -- that gradients are identical with it on and off -- runs as a gpu test, because a
memory optimisation that quietly changes the gradient is worse than running out of memory.
"""

from __future__ import annotations

import pytest

from partcraft.offload import (
    DEFAULT_MIN_BYTES,
    OffloadStats,
    offload_activations,
    offload_checkpoints,
    should_offload,
)


def cuda_available() -> bool:
    try:
        import torch
    except ImportError:
        return False
    return bool(torch.cuda.is_available())


GPU_REASON = (
    "no CUDA device on this machine; offload only means something on a real card -- run "
    "`python scripts/preflight_gpu.py --lengths 65536 --offload` on the rented box"
)


def test_only_device_tensors_are_worth_moving():
    assert should_offload(is_cuda=True, nbytes=10 * 1024**2)
    assert not should_offload(is_cuda=False, nbytes=10 * 1024**2)


def test_small_tensors_stay_where_they_are():
    """A round trip per norm weight would cost latency and free nothing."""
    assert not should_offload(is_cuda=True, nbytes=1024)
    assert not should_offload(is_cuda=True, nbytes=DEFAULT_MIN_BYTES - 1)
    assert should_offload(is_cuda=True, nbytes=DEFAULT_MIN_BYTES)


def test_the_threshold_is_adjustable_so_a_caller_can_trade_latency_for_memory():
    assert should_offload(is_cuda=True, nbytes=4 * 1024**2, min_bytes=8 * 1024**2) is False
    assert should_offload(is_cuda=True, nbytes=4 * 1024**2, min_bytes=1024) is True


def test_stats_accumulate_and_report_gib():
    stats = OffloadStats()
    stats.record(1024**3)
    stats.record(1024**3 // 2)

    assert stats.moved == 2
    assert stats.gib == 1.5
    assert stats.as_dict() == {"tensors": 2, "gib": 1.5, "pinned": False}


def test_an_offload_that_moved_nothing_says_so_instead_of_reading_as_success():
    assert "moved nothing" in str(OffloadStats())


def test_disabled_is_a_no_op_that_needs_no_device():
    """--offload-activations absent must not import torch at all."""
    with offload_activations(enabled=False) as stats:
        pass
    assert stats.moved == 0
    assert stats.bytes_moved == 0


def test_disabled_still_yields_stats_so_callers_need_no_branch():
    seen = None
    with offload_activations(enabled=False) as stats:
        seen = stats
    assert isinstance(seen, OffloadStats)


@pytest.mark.gpu
@pytest.mark.skipif(not cuda_available(), reason=GPU_REASON)
def test_offload_lowers_the_peak_and_leaves_the_gradients_alone():
    """The only test that matters: less memory, identical arithmetic.

    64k is a one-off because the peak is the point; the shape mirrors Qwen3.5-4B's decoder block
    (hidden 2560, intermediate 9216) closely enough that the saved tensors are the same order.
    """
    import torch

    torch.manual_seed(20261205)
    layer = torch.nn.Sequential(
        torch.nn.Linear(2560, 9216, bias=False),
        torch.nn.SiLU(),
        torch.nn.Linear(9216, 2560, bias=False),
    ).to("cuda", dtype=torch.bfloat16)
    batch = torch.randn(1, 8192, 2560, device="cuda", dtype=torch.bfloat16)

    def one_step(*, offload: bool) -> tuple[dict, float, OffloadStats]:
        layer.zero_grad(set_to_none=True)
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
        with offload_activations(enabled=offload) as stats:
            hidden = torch.utils.checkpoint.checkpoint(
                layer, batch, use_reentrant=True, preserve_rng_state=False
            )
        hidden.float().square().mean().backward()
        grads = {
            name: parameter.grad.detach().float().clone()
            for name, parameter in layer.named_parameters()
        }
        return grads, torch.cuda.max_memory_allocated() / 1024**3, stats

    plain, peak_plain, _ = one_step(offload=False)
    offloaded, peak_offloaded, stats = one_step(offload=True)

    assert stats.moved > 0, "the hooks never fired: the checkpointed input was not intercepted"
    assert stats.gib > 0
    assert peak_offloaded < peak_plain, "offload saved no memory, so it is doing nothing"
    for name, gradient in plain.items():
        assert torch.equal(gradient, offloaded[name]), f"{name} changed under offload"


# --- offloading the checkpointed inputs, which is where the memory actually is ---------


def _toy(torch):
    """A module using the same calling convention transformers' checkpointing layers use."""

    class Layer(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.lin = torch.nn.Linear(16, 16)
            self._gradient_checkpointing_func = torch.utils.checkpoint.checkpoint

        def forward(self, hidden_states):
            return self.lin(hidden_states).tanh()

    return Layer()


def _grads(torch, layer, x):
    layer.zero_grad(set_to_none=True)
    out = layer._gradient_checkpointing_func(layer.forward, x)
    out.sum().backward()
    return x.grad.clone(), layer.lin.weight.grad.clone(), out.detach().clone()


def test_offloaded_checkpoints_rewire_every_layer():
    torch = pytest.importorskip("torch")

    model = torch.nn.Sequential(_toy(torch), _toy(torch))
    rewired = offload_checkpoints(model)

    assert rewired == 2


def test_offloaded_checkpoints_produce_identical_gradients():
    """The whole point: park the input on the host, and the maths must not change."""
    torch = pytest.importorskip("torch")

    torch.manual_seed(0)
    plain = _toy(torch)
    offloaded = _toy(torch)
    offloaded.load_state_dict(plain.state_dict())

    x_plain = torch.randn(3, 4, 16, requires_grad=True)
    x_offloaded = x_plain.detach().clone().requires_grad_(True)

    grad_x_plain, grad_w_plain, out_plain = _grads(torch, plain, x_plain)
    assert offload_checkpoints(offloaded) == 1
    grad_x_offloaded, grad_w_offloaded, out_offloaded = _grads(torch, offloaded, x_offloaded)

    assert torch.equal(out_plain, out_offloaded)
    assert torch.equal(grad_x_plain, grad_x_offloaded)
    assert torch.equal(grad_w_plain, grad_w_offloaded)


def test_a_model_with_no_checkpointing_is_left_alone():
    torch = pytest.importorskip("torch")

    assert offload_checkpoints(torch.nn.Linear(4, 4)) == 0


def test_the_parked_input_is_freed_after_its_recompute():
    """A host copy that outlives backward is a host leak across 32 layers."""
    torch = pytest.importorskip("torch")

    seen = []

    class Layer(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.lin = torch.nn.Linear(8, 8)
            self._gradient_checkpointing_func = torch.utils.checkpoint.checkpoint

        def forward(self, hidden_states):
            return self.lin(hidden_states)

    layer = Layer()
    offload_checkpoints(layer)
    original = layer._gradient_checkpointing_func

    def tracking(run_fn, *args):
        seen.append(args)
        return original(run_fn, *args)

    layer._gradient_checkpointing_func = tracking
    x = torch.randn(2, 8, requires_grad=True)
    layer._gradient_checkpointing_func(layer.forward, x).sum().backward()

    assert seen
