PY ?= .venv/bin/python

.PHONY: install test lint typecheck demo score templates console

install:
	python3 -m venv .venv
	.venv/bin/pip install -e ".[dev]"

test:
	$(PY) -m pytest -q

lint:
	.venv/bin/ruff check .

typecheck:
	.venv/bin/mypy src/fde_kit

demo:
	$(PY) -m fde_kit.cli run engagements/example-audit --export markdown

score:
	$(PY) -m fde_kit.cli eval engagements/example-audit

templates:
	$(PY) -m fde_kit.cli templates

console:
	$(PY) -m fde_kit.cli console engagements/example-audit --runs runs
