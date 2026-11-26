.PHONY: test lint evidence

test:
	nix develop -c uv run pytest -q

lint:
	nix develop -c uv run ruff check harness tests

evidence:
	nix develop -c uv run python -m harness.dump
