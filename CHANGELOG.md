# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
[Semantic Versioning](https://semver.org/).

## [2.1.0] - 2026-12-25

### Security

- Added centralized `SecretRedactingFilter` on the `qa` root logger and automatic secret
  registration from `Settings` (scrubs registered secrets and `password=`/`token=` patterns).
- Converted `testdata/login.xlsx` to symbolic keys (`valid_user`, `valid_pass`, `empty`, ...)
  resolved in memory at runtime — no plaintext passwords written to disk.
- Redacted hidden inputs, CSRF tokens, and query-string values before attaching HTML/URL
  artifacts on failure; defaulted `ATTACH_PAGE_SOURCE=0` in CI and removed `sys.executable`
  from Allure `environment.properties`.
- Enforced `https://` for `base_url` and `grid_url` unless `ALLOW_INSECURE_HTTP=1` is set.
- Restricted Chromium `--no-sandbox` / `--disable-dev-shm-usage` to Linux containers or
  explicit `CHROME_NO_SANDBOX=1`.
- Moved Ruff `S105`/`S106`/`S108` ignores to `tests/**` only.
- Generated SHA-256 hash-pinned `requirements.lock` and `requirements-dev.lock`, pinned all
  GitHub Actions to full commit SHAs (`v6`), and added `.github/dependabot.yml`.
- Made `.pre-commit-config.yaml` secret-file blocker cross-platform (Python) and expanded it
  to cover `.env.*`, `testdata/login.xlsx`, `testdata/config.local.json`, and key files.
- Upgraded passive security tests to parse raw `Set-Cookie` headers (no private `_rest`),
  verify post-login session rotation, verify logout session invalidation, test invalid CSRF
  rejection, and attach security header advisories.

### Changed

- Removed deprecated shims (`utilities/config_reader.py`, `setup` fixture alias,
  `DriverFactory.get_driver`).
- Removed all `time.sleep` calls from `pages/base_page.py`, disabled silent JavaScript click
  fallback by default, added macOS `Keys.COMMAND` select-all, and tightened search polling.
- Added `xpath_literal` quoting helper and exact-ID employee cleanup (`delete_employee_by_id`).
- Added Python `3.10`/`3.12`/`3.13` unit matrix, JUnit step summaries, artifact retention,
  and optional `docker-compose.yml` for self-hosted OrangeHRM testing.
- Replaced `print()` error handling in `ExcelReader` and `ScreenshotUtil` with `logging`.

### Fixed

- Fixed unreachable `pytest.skip` and silent exception swallowing in `tests/test_login.py`;
  negative login cases now assert exact expected error messages.
- Stopped retrying HTTP `500` in `OrangeHRMApiClient` so real backend errors fail loudly.
- Removed username interpolation from `ApiError` login failure messages.
- Fixed date chronology in earlier changelog entries (`2025` -> `2026`).

## [2.0.0] - 2026-12-16

### Added

- Typed, validated `Settings` model (`utilities/settings.py`) with file → env → CLI
  precedence and fail-fast validation.
- `utilities/waits.py` with reusable explicit-wait conditions.
- Driver factory with Selenium Manager first, `webdriver-manager` fallback and Selenium
  Grid support (`GRID_URL`).
- Safe-by-default suite: `destructive` marker gated by `RUN_DESTRUCTIVE=1` /
  `--run-destructive`, with guaranteed cleanup for created employees.
- `utilities/endpoints.py` route catalogue and retrying `OrangeHRMApiClient`.
- `utilities/data_factory.py` producing unique employee and credential data.
- Quality gates: `ruff`, `mypy`, `pytest-cov`, `bandit`, `pip-audit`, pre-commit hooks.

## [1.6.0] - 2026-12-10

### Added

- Unit, API, accessibility, performance and security suites; Allure 3 upgrade.
- Credentials moved to `.env`; CI secrets guard.

## [1.0.0] - 2026-12-03

### Added

- Initial Selenium + PyTest framework with POM, Excel DDT, screenshots, logging and
  GitHub Actions.
