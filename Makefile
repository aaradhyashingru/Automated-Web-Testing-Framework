# Developer tasks. Run `make help` for the list.
# Activate the virtual environment first, or override: make unit PYTHON=.venv/Scripts/python.exe
PYTHON ?= python

.PHONY: help install install-dev format lint type unit e2e integration all clean report

help:
	@echo "install      - create/refresh the runtime virtual environment"
	@echo "install-dev  - install runtime + lint/type/test tooling"
	@echo "format       - apply ruff formatting"
	@echo "lint         - ruff check + ruff format --check"
	@echo "type         - mypy"
	@echo "unit         - offline unit tests with coverage gate"
	@echo "e2e          - read-only smoke + regression suites (destructive tests skipped)"
	@echo "integration  - api + accessibility + performance + security suites"
	@echo "all          - lint, type, unit, e2e, integration"
	@echo "report       - generate the Allure HTML report"
	@echo "clean        - remove caches, logs and reports"

install:
	$(PYTHON) -m pip install -r requirements.txt

install-dev:
	$(PYTHON) -m pip install -r requirements-dev.txt

format:
	$(PYTHON) -m ruff format .

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .

type:
	$(PYTHON) -m mypy

unit:
	$(PYTHON) -m pytest -m unit --cov=utilities --cov-report=term-missing

e2e:
	$(PYTHON) -m pytest -m "smoke or regression"

integration:
	$(PYTHON) -m pytest -m "api or accessibility or performance or security"

all: lint type unit e2e integration

report:
	allure generate reports/allure-results -o reports/allure-report --clean

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov reports logs screenshots
