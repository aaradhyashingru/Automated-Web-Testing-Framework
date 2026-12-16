# SPEC.md — Framework Hardening Specification

> **Status**: `FINALIZED`
>
> Planning Lock released. Implementation follows `.gsd/ROADMAP.md`; every wave ends
> with empirical verification and an atomic commit.

## Vision

Turn the existing Selenium + PyTest OrangeHRM suite into a maintainable, typed,
deterministic, CI-grade test framework: one settings model, one wait strategy, no
implicit-wait races, no unguarded writes to a shared public demo, and quality gates
(lint, types, coverage, security scans) enforced locally and in CI.

## Goals

1. **Single source of configuration** — typed, validated `Settings` object built from
   `testdata/config.json`, optional `config.local.json`, environment variables and CLI
   flags; no module calls `ConfigReader` ad hoc during test execution.
2. **Deterministic browser layer** — explicit-wait-only page objects, Selenium Manager
   driver resolution (Grid/remote optional), sane timeouts, retries only where provably
   needed.
3. **Environment safety** — tests that mutate data (employee add/delete, admin users) are
   skipped unless `RUN_DESTRUCTIVE=1`; created data is cleaned up even on failure.
4. **Verifiable quality gates** — `ruff`, `mypy`, `bandit`, `pip-audit`, offline unit tests
   with coverage threshold, all runnable locally and in GitHub Actions.
5. **Reviewable process** — GSD artifacts (SPEC, ROADMAP, STATE), conventional commits,
   documented architecture, test strategy, and CI pipeline.

## Non-Goals (Out of Scope)

- Hosting a local OrangeHRM instance (Docker Compose SUT) — explicitly deferred; the
  suite continues to target the public demo, read-only by default.
- Replacing PyTest, Allure, or the Page Object Model.
- Adding page objects for modules not covered today (Leave, Time, Recruitment, ...).
- Cloud device farms (BrowserStack/SauceLabs) credentials and contracts.

## Constraints

- Keep **Allure 3** result format (`reports/allure-results`).
- Keep **OrangeHRM open-source demo** as the default SUT; no availability guarantee.
- Credentials come from `.env` / CI secrets only — never committed, never logged.
- Python 3.10+ compatible (CI baseline), developed on 3.13.
- Must remain runnable with a single command on Windows (`run_framework.bat`).
- GSD shell discipline: one command per invocation, no `&&` / `||` chaining.

## Success Criteria

- [ ] `ruff check .` and `ruff format --check .` pass with zero findings.
- [ ] `mypy utilities pages conftest.py` passes with zero errors.
- [ ] `pytest -m unit --cov=utilities --cov=pages` passes and meets the coverage gate.
- [ ] `pytest --collect-only` succeeds for every suite with markers strictly validated.
- [ ] A read-only smoke test (`login → dashboard → logout`) passes headless against the demo.
- [ ] Destructive tests are skipped by default and only run with `RUN_DESTRUCTIVE=1`.
- [ ] CI has separate lint, unit and e2e jobs plus an Allure artifact; no secrets in logs.
- [ ] README, test strategy, contributing, security and changelog documents exist and match
      the code.

## Technical Requirements

| Requirement | Priority | Notes |
|-------------|----------|-------|
| Typed `Settings` with validation and CLI overrides | Must-have | `utilities/settings.py` |
| Explicit-wait-only `BasePage` | Must-have | `implicit_wait = 0` |
| Driver factory with Selenium Manager + Grid support | Must-have | `utilities/driver_factory.py` |
| Destructive test gate + cleanup fixtures | Must-have | `RUN_DESTRUCTIVE=1` |
| Lint/type/coverage gates in `pyproject.toml` | Must-have | ruff, mypy, pytest-cov |
| CI split into lint / unit / e2e | Must-have | `.github/workflows/` |
| Allure environment + categories metadata | Should-have | `reports/allure-results` |
| API client retries and endpoint catalog | Should-have | `utilities/endpoints.py` |
| Pre-commit hooks | Nice-to-have | `.pre-commit-config.yaml` |
| Container runner for the suite | Nice-to-have | `Dockerfile` (no SUT) |

---

*Last updated: 2026-12-16*
