# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/).

## [2.0.0] - 2026-12-16

### Added

- Typed, validated `Settings` model (`utilities/settings.py`) with file → env → CLI
  precedence and fail-fast validation.
- `utilities/waits.py` with reusable explicit-wait conditions.
- Driver factory with Selenium Manager first, `webdriver-manager` fallback and Selenium
  Grid support (`GRID_URL`).
- Safe-by-default suite: `destructive` marker gated by `RUN_DESTRUCTIVE=1` /
  `--run-destructive`, with guaranteed cleanup for created employees.
- `utilities/endpoints.py` route catalogue and retrying `OrangeHRMApiClient`
  (connection/read retries, CSRF-aware login, context manager).
- `utilities/data_factory.py` producing unique employee and credential data.
- Pytest CLI options: `--browser`, `--headless`, `--base-url`, `--run-destructive`.
- Allure environment metadata, categories, and failure attachments (screenshot, page
  source, current URL).
- Quality gates: `ruff`, `mypy`, `pytest-cov`, `bandit`, `pip-audit`, pre-commit hooks.
- CI split into lint, unit, preflight, e2e and integration jobs with artifact uploads and
  secret-aware skipping.
- Documentation: architecture, test strategy, quality gates, contributing, security policy.

### Changed

- Configuration is parsed in exactly one place; `ConfigReader` is now a thin facade.
- Page objects use explicit waits only; implicit waits are forced to `0` and rejected if
  configured otherwise.
- Logging is namespaced (`qa.*`), rotating, xdist-aware and level-configurable.
- `requirements.txt` split into runtime and `requirements-dev.txt`; versions bounded.
- `pytest.ini` folded into `pyproject.toml` with strict markers and coverage config.
- `run_framework.bat` retained as the one-command Windows entry point.

### Fixed

- Login verification no longer races the dashboard render (bounded explicit wait).
- Search helpers wait for the result set to reflect the query instead of asserting early.
- Failure screenshots are attached to Allure and named safely on Windows.
- Hard-coded dates in API/performance tests replaced with the current date.

### Removed

- Deprecated `tests/unit/test_framework_unit.py` (superseded by focused unit modules).
- Unused `pytest-html` runtime dependency.

## [1.6.0] - 2025-12-16

### Added

- Unit, API, accessibility, performance and security suites; Allure 3 upgrade.
- Credentials moved to `.env`; CI secrets guard.

## [1.0.0] - 2025-12-03

### Added

- Initial Selenium + PyTest framework with POM, Excel DDT, screenshots, logging and
  GitHub Actions.
