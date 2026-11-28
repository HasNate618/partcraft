"""Regenerate evidence tables from persisted run receipts."""

from pathlib import Path

from partcraft.receipt import dump_evidence


def main() -> None:
    paths = dump_evidence(Path("results"))
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
