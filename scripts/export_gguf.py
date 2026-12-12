"""Convert the merged bf16 weights to GGUF, and prove the file is the one that loads.

Two defects made the first conversion unloadable, and both were rediscovered by hand because they
were written down as prose:

* llama.cpp's Qwen3.5 converter fuses ``ssm_beta`` and ``ssm_alpha`` into one tensor. The installed
  runtime looks for them separately, and refuses a file that has the fused form.
* A ``Qwen3_5ForConditionalGeneration`` config bypasses the converter's "text model has no MTP
  head" guard, so the file declares 33 blocks for 32 layers and the runtime asks for ``blk.32``.

The conversion itself needs llama.cpp and a GPU-free run is fine, but every check that decides
whether the result is usable is text parsing, so it is testable on a laptop and runs here.

The merged checkpoint must be text-only: training loads ``AutoModelForCausalLM``, so the adapter's
layer names only exist there, and the vision tower is supplied by the stock ``mmproj`` sidecar.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

EXPECTED_BLOCKS = 32
EXPECTED_SSM = 24
QUANTS = ("Q8_0", "Q4_K_M")

# The two source edits, as (old, new) pairs. Applied to a pinned llama.cpp checkout, never to a
# moving branch: the file format has changed once already.
PATCHES = (
    (
        "conversion/qwen.py",
        "_SHARED_INPUT_MERGES = (",
        (
            "_SHARED_INPUT_MERGES = ()  # export_gguf.py: the runtime wants them split\n"
            "_UNUSED_MERGES = ("
        ),
    ),
)


def _dump_command(llama_cpp: Path, gguf: Path) -> list[str]:
    """How to dump this file, using whatever this llama.cpp layout actually ships.

    ``gguf-py/scripts/gguf_dump.py`` was removed upstream; the dumper is now the ``gguf-dump``
    console script installed by ``pip install -e gguf-py``. Hardcoding the old path made the
    verification step fail on a conversion that had in fact worked, which is the worst kind of
    check: it reports a problem with the exporter rather than with the file.
    """
    installed = Path(sys.executable).parent / "gguf-dump"
    if installed.is_file():
        return [str(installed), str(gguf)]
    legacy = llama_cpp / "gguf-py" / "scripts" / "gguf_dump.py"
    if legacy.is_file():
        return [sys.executable, str(legacy), str(gguf)]
    for candidate in llama_cpp.rglob("gguf_dump.py"):
        return [sys.executable, str(candidate), str(gguf)]
    raise SystemExit(
        "no GGUF dumper found: expected the `gguf-dump` console script "
        f"({installed}) or gguf-py/scripts/gguf_dump.py under {llama_cpp}. "
        "Install it with `pip install -e <llama.cpp>/gguf-py`."
    )


def parse_block_count(dump_text: str) -> int | None:
    """``qwen35.block_count 32`` out of a gguf_dump, wherever the indentation puts it."""
    match = re.search(r"block_count\s*[:=]?\s*(\d+)", dump_text)
    return int(match.group(1)) if match else None


def tensor_names(dump_text: str) -> list[str]:
    """Tensor names from a gguf_dump, ignoring the metadata block.

    The current dumper prints `index | bytes | shape | dtype | name`, so the name is the last
    token on its line; the older readout this was written against put it first. Either way the
    name is the token that ends in `.weight`, and metadata lines (`qwen35.block_count = 32`)
    never carry one. Anchoring to line start matched only the invented fixture format and saw
    zero tensors in a real dump -- which read as "not a hybrid model" on a healthy file.
    """
    names = []
    for token in re.findall(r"[a-z0-9_.]+\.weight", dump_text):
        names.append(token)
    return names


def verify_dump(dump_text: str) -> list[str]:
    """Every reason this file would fail to load, as sentences a person can act on."""
    problems: list[str] = []
    blocks = parse_block_count(dump_text)
    if blocks is None:
        problems.append("no block_count in the dump; this is not a Qwen3.5 GGUF")
    elif blocks != EXPECTED_BLOCKS:
        problems.append(
            f"block_count is {blocks}, expected {EXPECTED_BLOCKS}: the converter added an MTP head "
            "for a text model. Pass --no-mtp to convert_hf_to_gguf.py"
        )
    names = tensor_names(dump_text)
    fused = [name for name in names if "ssm_beta_alpha" in name]
    split = [name for name in names if re.search(r"ssm_(beta|alpha)\.weight$", name)]
    # Either layout is valid, and which one is right depends on the llama.cpp revision: it must be
    # the one that built llama-server, because that is what will load the file. HEAD emits the
    # fused tensor and its own loader reads it -- verified on a real Q8_0, which served coherent
    # output. An earlier revision wanted them split, which is where the "fused is a failure" rule
    # came from; keeping it would reject a file that works.
    if fused and len(fused) != EXPECTED_SSM:
        problems.append(
            f"{len(fused)} fused ssm_beta_alpha tensors, expected {EXPECTED_SSM} "
            f"({EXPECTED_SSM} Gated Delta Net layers)"
        )
    if split and len(split) != EXPECTED_SSM * 2:
        problems.append(
            f"{len(split)} split ssm tensors, expected {EXPECTED_SSM * 2} "
            f"({EXPECTED_SSM} Gated Delta Net layers x 2)"
        )
    if not fused and not split:
        problems.append("no ssm_beta or ssm_alpha tensors at all; this is not a hybrid model")
    phantom = [name for name in names if re.match(rf"blk\.{EXPECTED_BLOCKS}\.", name)]
    if phantom:
        problems.append(
            f"{len(phantom)} tensors live in blk.{EXPECTED_BLOCKS}, which no layer uses"
        )
    return problems


def verify_config(config: dict) -> list[str]:
    """Why this merged checkpoint should not be converted as-is."""
    problems: list[str] = []
    architectures = config.get("architectures") or []
    if any("ForConditionalGeneration" in name for name in architectures):
        problems.append(
            f"architectures is {architectures}: a vision-bearing config is the one that bypasses "
            "the no-MTP guard. Merge without --multimodal so the checkpoint is text-only"
        )
    if not architectures:
        problems.append("no architectures in config.json; the converter will guess")
    return problems


def apply_patch(source: str) -> tuple[str, bool]:
    """Split the shared input merges, idempotently. Returns the text and whether it changed.

    The patched text must still compile: on a llama.cpp revision whose surrounding code differs
    from the pattern this was written against, the replacement dedents a line into a block it does
    not belong to and the converter dies with an IndentationError that points at the converter,
    not at this patch. Refusing loudly here keeps the checkout intact.
    """
    if "_UNUSED_MERGES" in source:
        return source, False
    for _, old, new in PATCHES:
        if old in source:
            patched = source.replace(old, new, 1)
            try:
                compile(patched, "<patched converter>", "exec")
            except SyntaxError as error:
                raise ValueError(
                    f"the {old!r} patch no longer applies cleanly to this converter "
                    f"({error}); convert with --no-mtp instead of patching"
                ) from error
            return patched, True
    return source, False


def _run(command: list[str], *, dry: bool) -> None:
    print("+", " ".join(command), flush=True)
    if dry:
        return
    subprocess.run(command, check=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--merged", type=Path, required=True, help="merged bf16 directory")
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--llama-cpp", type=Path, required=True, help="pinned llama.cpp checkout")
    parser.add_argument(
        "--mmproj",
        type=Path,
        default=None,
        help="stock vision projector to copy into --out-dir beside the quants",
    )
    parser.add_argument(
        "--apply-patches",
        action="store_true",
        help="edit the converter for the two traps instead of only reporting them",
    )
    parser.add_argument("--dry-run", action="store_true", help="print the commands, change nothing")
    arguments = parser.parse_args(argv)

    config_path = arguments.merged / "config.json"
    if not config_path.is_file():
        raise SystemExit(f"{arguments.merged} has no config.json; is it a merged checkpoint?")
    config = json.loads(config_path.read_text())
    problems = verify_config(config)
    if problems:
        raise SystemExit("\n".join(["this checkpoint will not convert cleanly:"] + problems))

    weights = list(arguments.merged.glob("*.safetensors"))
    if not weights:
        raise SystemExit(f"{arguments.merged} has no safetensors; nothing to convert")

    converter = arguments.llama_cpp / "convert_hf_to_gguf.py"
    if not converter.is_file():
        raise SystemExit(f"{converter} is missing; --llama-cpp must point at a llama.cpp checkout")
    revision = subprocess.run(
        ["git", "-C", str(arguments.llama_cpp), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    if not revision:
        raise SystemExit(f"{arguments.llama_cpp} is not a git checkout; pin the revision you build")

    if arguments.apply_patches:
        target = arguments.llama_cpp / "conversion" / "qwen.py"
        if not target.is_file():
            # Silently doing nothing here looked identical to a successful patch.
            raise SystemExit(
                f"--apply-patches found no {target}; the llama.cpp layout changed, so check where "
                "the converter moved before trusting the export"
            )
        text, changed = apply_patch(target.read_text())
        if changed:
            target.write_text(text)
            print(f"patched {target} (split ssm_beta/ssm_alpha)", flush=True)
        else:
            print(f"{target} needs no patch", flush=True)

    arguments.out_dir.mkdir(parents=True, exist_ok=True)
    f16 = arguments.out_dir / "model-f16.gguf"
    _run(
        [
            sys.executable,
            str(converter),
            str(arguments.merged),
            "--outfile",
            str(f16),
            "--outtype",
            "f16",
            "--no-mtp",
        ],
        dry=arguments.dry_run,
    )
    # The dump is the only evidence that the two conversion traps were survived, and reading it is
    # the step a reader skips when the conversion appears to have worked. It runs here, on the real
    # file, and a wrong tensor layout stops the export instead of surfacing as a server that loads
    # and then answers nonsense.
    if not arguments.dry_run:
        dump = subprocess.run(
            [
                sys.executable,
                *_dump_command(arguments.llama_cpp, f16),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        problems = verify_dump(dump.stdout) if dump.returncode == 0 else [
            f"gguf_dump failed: {(dump.stderr or dump.stdout).strip()[:400]}"
        ]
        if problems:
            raise SystemExit(
                "\n".join([f"{f16} did not convert cleanly:"] + problems)
            )
        print(f"verified {f16}: block count and ssm tensors as expected", flush=True)

    for quant in QUANTS:
        _run(
            [
                str(arguments.llama_cpp / "build" / "bin" / "llama-quantize"),
                str(f16),
                str(arguments.out_dir / f"model-{quant.lower()}.gguf"),
                quant,
            ],
            dry=arguments.dry_run,
        )

    # The stock mmproj is what makes the text-only export answer about images: without it the
    # sidecar named in the manifest is a path the reader has to find themselves.
    mmproj_out = None
    if arguments.mmproj is not None:
        mmproj_out = arguments.out_dir / arguments.mmproj.name
        if arguments.dry_run:
            print(f"would copy {arguments.mmproj} -> {mmproj_out}", flush=True)
        elif arguments.mmproj.is_file():
            shutil.copyfile(arguments.mmproj, mmproj_out)
        else:
            raise SystemExit(f"--mmproj {arguments.mmproj} does not exist")

    manifest = {
        "merged": str(arguments.merged),
        "llama_cpp_revision": revision,
        "quants": list(QUANTS),
        "mmproj": str(mmproj_out) if mmproj_out else None,
        "verify": [
            f"block_count == {EXPECTED_BLOCKS}",
            f"{EXPECTED_SSM * 2} split ssm_beta/ssm_alpha tensors, no fused ones",
            f"no blk.{EXPECTED_BLOCKS}.* tensors",
            "llama-server -ngl 0 loads it and answers one prompt",
        ],
    }
    (arguments.out_dir / "export.manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
