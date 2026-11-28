"""Run the checked-in phase-0 fixture gate and persist its evidence."""

from __future__ import annotations

from pathlib import Path

from partcraft.pipeline import run_program
from partcraft.receipt import dump_evidence, load_receipt


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    fixtures = root / "tests" / "fixtures" / "good"
    results = root / "results"
    existing = {}
    for receipt_path in sorted((results / "runs").glob("*/receipt.json")):
        receipt = load_receipt(results, receipt_path.parent.name)
        if receipt.get("metadata", {}).get("arm") == "phase0-fixture":
            existing[receipt["prompt"]] = receipt["run_id"]
    for fixture in sorted(fixtures.glob("*.py")):
        prompt = f"phase-0 fixture: {fixture.stem}"
        outcome = run_program(
            fixture.read_text(),
            prompt=prompt,
            results_dir=results,
            metadata={"arm": "phase0-fixture", "family": fixture.stem.split("_")[0]},
            run_id=existing.get(prompt),
            model_output=False,
        )
        verdict = outcome["print_verdict"]
        print(
            f"{fixture.stem}: exec={outcome['execution'].ok} "
            f"print_ready={verdict['print_ready'] if verdict else None}"
        )
    for path in dump_evidence(results):
        print(path)


if __name__ == "__main__":
    main()
