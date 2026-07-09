.PHONY: setup lint format test run build clean docker-build docker-run

VENV ?= .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip

setup:  ## create venv and install the package with dev extras
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e ".[dev]"
	$(VENV)/bin/pre-commit install || true

lint:  ## ruff + black --check + mypy
	$(VENV)/bin/ruff check src tests
	$(VENV)/bin/black --check src tests
	$(VENV)/bin/mypy

format:  ## auto-fix with ruff + black
	$(VENV)/bin/ruff check --fix src tests
	$(VENV)/bin/black src tests

test:  ## run the test suite
	$(PY) -m pytest

run:  ## full pipeline: enrich -> analyze -> charts -> report + dashboard
	$(PY) -m transcript_intelligence run --force

build:  ## build the enriched parquet tables only
	$(PY) -m transcript_intelligence build --force

clean:  ## remove generated outputs and caches
	rm -rf data/processed reports/charts reports/report.md reports/dashboard.html
	rm -rf .pytest_cache .ruff_cache .mypy_cache

docker-build:
	docker build -t transcript-intelligence .

docker-run:
	docker compose run --rm pipeline
