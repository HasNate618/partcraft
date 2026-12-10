"""Hold checkpointed activations in host memory so one card can train a longer sequence.

What stops a 64k run on a 16 GiB A16 is not the weights: the base is 2.5 GiB of NF4. It is not
attention either: 24 of Qwen3.5-4B's 32 layers are Gated Delta Net, so nothing there grows with the
square of the sequence. It is the checkpointed layer inputs. Gradient checkpointing keeps one
``[seq, hidden]`` tensor per layer, which is ``seq * 2560 * 2 * 32`` bytes -- 10.7 GiB at 65536 and
2.7 GiB at 16384. After each one is written it sits idle until the backward pass reaches that layer.

Moving those to the host and pulling each one back a layer at a time costs a pass over PCIe and
frees that 10.7 GiB. At 64k the step is compute-bound -- roughly 160 s on a power-capped A16 against
about a second of transfer -- so the trade costs almost nothing.

The arithmetic is unchanged. Nothing is recomputed, no kernel is swapped, no state crosses a rank:
only where a saved tensor lives changes. That is what makes it verifiable in a way context
parallelism is not -- turn it on, compare gradients, and require them to be identical.
"""

from __future__ import annotations

import contextlib
from dataclasses import dataclass

# Below this, a tensor is cheaper to leave where it is. The tensors that matter are tens of
# megabytes at 16k and hundreds at 64k; anything smaller is PCIe latency buying no memory back.
DEFAULT_MIN_BYTES = 1 << 20


def _torch():
    import torch  # noqa: PLC0415 - the decision logic must stay importable without it

    return torch


@dataclass
class OffloadStats:
    """What the offload actually did, so a run can report it rather than assume it worked."""

    moved: int = 0
    bytes_moved: int = 0
    pinned: bool = False

    def record(self, nbytes: int) -> None:
        self.moved += 1
        self.bytes_moved += nbytes

    @property
    def gib(self) -> float:
        return round(self.bytes_moved / 1024**3, 2)

    def as_dict(self) -> dict:
        return {"tensors": self.moved, "gib": self.gib, "pinned": self.pinned}

    def __str__(self) -> str:
        if not self.moved:
            return "offload moved nothing (already on the host, or all tensors were small)"
        return f"offload moved {self.gib} GiB in {self.moved} tensors, pinned={self.pinned}"


def should_offload(
    *, is_cuda: bool, nbytes: int, min_bytes: int = DEFAULT_MIN_BYTES
) -> bool:
    """Whether a saved tensor is worth a round trip to the host."""
    return bool(is_cuda) and nbytes >= min_bytes


@contextlib.contextmanager
def offload_activations(
    *,
    enabled: bool = True,
    pin_memory: bool = True,
    min_bytes: int = DEFAULT_MIN_BYTES,
):
    """Send forward-saved tensors to the host, and put them back where they are used.

    Wrap the forward pass only. The hooks fire when autograd saves a tensor and again when the
    backward pass asks for it, so leaving the context before ``backward()`` is required -- and is
    what ``ChunkedLossTrainer`` does.

    Yields the :class:`OffloadStats` for the pass, so a caller can print what it moved instead of
    trusting that it moved anything.
    """
    stats = OffloadStats(pinned=pin_memory)
    if not enabled:
        yield stats
        return

    torch = _torch()

    def pack(tensor):
        if not should_offload(
            is_cuda=tensor.is_cuda, nbytes=tensor.nbytes, min_bytes=min_bytes
        ):
            return None, tensor
        stats.record(tensor.nbytes)
        # detach(), because the copy is for the backward pass to read, not a node the graph should
        # grow: an attached .to("cpu") would leave a ToCopyBackward edge per layer behind.
        host = tensor.detach().to("cpu", non_blocking=pin_memory)
        if pin_memory:
            try:
                host = host.pin_memory()
            except Exception:  # noqa: BLE001 - pinning is an optimisation, never a requirement
                stats.pinned = False
        return tensor.device, host

    def unpack(packed):
        device, tensor = packed
        if device is None:
            return tensor
        return tensor.to(device, non_blocking=pin_memory)

    with torch.autograd.graph.saved_tensors_hooks(pack, unpack):
        yield stats


def offload_checkpoints(model, *, min_bytes: int = DEFAULT_MIN_BYTES) -> int:
    """Keep each checkpointed layer's input on the host instead of on the card.

    Gradient checkpointing stores the *input* to every layer and recomputes the rest, so those
    inputs are where the memory goes: 32 layers x length x 2560 x 2 bytes, which is 5.0 GiB at
    32768. They are stored by ``ctx.save_for_backward`` inside the checkpoint Function, and
    ``torch.autograd.graph.saved_tensors_hooks`` does not see those -- which is why
    ``offload_activations`` recovered 0.7 GiB of a 5 GiB problem and 32768 stayed out of reach.

    Rewiring the layer's own checkpoint function reaches them directly. transformers 5.x calls
    ``self._gradient_checkpointing_func(partial(forward, self, **kwargs), *args)``, and the only
    positional argument a decoder layer takes is ``hidden_states``, so that tensor is the whole
    offload. Everything else (position embeddings, masks) is small and shared.

    Returns how many layers were rewired, so a caller can tell a working offload from a silent
    no-op rather than trusting a flag.
    """
    torch = _torch()

    class OffloadedCheckpoint(torch.autograd.Function):
        """Recompute one layer in backward, from an input that was parked on the host."""

        @staticmethod
        def forward(ctx, run_fn, hidden_states, *rest):
            ctx.run_fn = run_fn
            ctx.rest = rest
            ctx.device = hidden_states.device
            ctx.parked = None
            nbytes = hidden_states.numel() * hidden_states.element_size()
            if should_offload(
                is_cuda=hidden_states.is_cuda, nbytes=nbytes, min_bytes=min_bytes
            ):
                parked = torch.empty(
                    hidden_states.shape, dtype=hidden_states.dtype, pin_memory=True
                )
                parked.copy_(hidden_states.detach(), non_blocking=False)
                ctx.parked = parked
            else:
                # Too small to be worth the round trip; keep the reference instead.
                ctx.parked = hidden_states.detach()
                ctx.stays_on_device = True
            ctx.cpu_rng = torch.get_rng_state()
            ctx.cuda_rng = (
                torch.cuda.get_rng_state(hidden_states.device)
                if hidden_states.is_cuda
                else None
            )
            with torch.no_grad():
                return run_fn(hidden_states, *rest)

        @staticmethod
        def backward(ctx, *grad_outputs):
            if getattr(ctx, "stays_on_device", False):
                hidden = ctx.parked.to(ctx.device).detach().requires_grad_(True)
            else:
                # The round trip: one layer's input comes back for its recompute, then goes away.
                hidden = ctx.parked.to(ctx.device, non_blocking=False).detach()
                hidden.requires_grad_(True)
            ctx.parked = None
            devices = [ctx.device.index or 0] if ctx.cuda_rng is not None else []
            with torch.random.fork_rng(devices=devices):
                torch.set_rng_state(ctx.cpu_rng)
                if ctx.cuda_rng is not None:
                    torch.cuda.set_rng_state(ctx.cuda_rng, ctx.device)
                with torch.enable_grad():
                    recomputed = ctx.run_fn(hidden, *ctx.rest)
            if not isinstance(recomputed, tuple):
                recomputed = (recomputed,)
            torch.autograd.backward(recomputed, grad_outputs)
            return (None, hidden.grad) + (None,) * len(ctx.rest)

    rewired = 0
    for module in model.modules():
        if getattr(module, "_gradient_checkpointing_func", None) is None:
            continue
        module._gradient_checkpointing_func = (
            lambda run_fn, *args: OffloadedCheckpoint.apply(run_fn, *args)
        )
        rewired += 1
    return rewired
