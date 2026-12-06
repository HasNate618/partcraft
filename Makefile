.PHONY: test test-all lint evidence

# The fast lane: everything that does not start a worker process or the slicer.
test:
	nix develop -c uv run pytest -q

# Everything, including the 183 tests that pay an external-process price (~4 min).
test-all:
	nix develop -c uv run pytest -q -m ""

lint:
	nix develop -c uv run ruff check partcraft tests

evidence:
	nix develop -c uv run python -m partcraft.dump
