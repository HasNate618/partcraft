"""Thin command-line entry point for the checkpointed curation loop."""

from __future__ import annotations

from partcraft.curation import main

if __name__ == "__main__":
    raise SystemExit(main())
