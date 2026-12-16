---
milestone: framework-hardening
version: 2.0.0
updated: 2026-12-16
---

# Roadmap

> **Current Phase:** 5 — Verification & close-out
> **Status:** executing

## Must-Haves (from SPEC)

- [ ] Typed `Settings` is the only configuration entry point
- [ ] Explicit-wait-only page layer with Selenium Manager / Grid drivers
- [ ] Destructive tests gated by `RUN_DESTRUCTIVE=1` with cleanup
- [ ] `ruff`, `mypy`, `bandit`, `pip-audit`, coverage gate green
- [ ] CI split into lint / unit / e2e with Allure artifact
- [ ] Documentation set complete and accurate

---

## Phases

### Phase 1: Foundation & Configuration
**Status:** ✅ Complete
**Objective:** One typed settings model, one logging setup, one pytest config.
**Requirements:** REQ-01

**Plans:**
- [x] Plan 1.1: `utilities/settings.py` with validation, env + local overrides
- [x] Plan 1.2: `ConfigReader` compatibility shim (deprecated, no duplicate parsing)
- [x] Plan 1.3: Structured logger with level control and rotation
- [x] Plan 1.4: Consolidated `pyproject.toml` (pytest, coverage, ruff, mypy)

---

### Phase 2: Browser & Page Layer
**Status:** ✅ Complete
**Objective:** Deterministic driver lifecycle and explicit-wait page objects.
**Depends on:** Phase 1

**Plans:**
- [x] Plan 2.1: Driver factory with Selenium Manager, Grid/remote and option builders
- [x] Plan 2.2: `utilities/waits.py` (polling conditions, no implicit waits)
- [x] Plan 2.3: `BasePage` rewrite: retries, JS click fallback, masked logging
- [x] Plan 2.4: Page objects updated to new settings/wait API

---

### Phase 3: Test Architecture & Safety
**Status:** ✅ Complete
**Objective:** Safe-by-default suite, reusable data factories, resilient API client.
**Depends on:** Phase 2

**Plans:**
- [x] Plan 3.1: Conftest session settings, CLI overrides, Allure environment, failure artifacts
- [x] Plan 3.2: `destructive` marker gated by `RUN_DESTRUCTIVE=1`
- [x] Plan 3.3: Employee data factory + guaranteed cleanup
- [x] Plan 3.4: Endpoint catalog and retrying API client
- [x] Plan 3.5: Offline unit tests for settings, factory, waits, endpoints

---

### Phase 4: Quality Gates, CI & Docs
**Status:** ✅ Complete
**Objective:** Enforceable gates and reviewer-grade documentation.
**Depends on:** Phase 3

**Plans:**
- [x] Plan 4.1: `ruff` / `mypy` / `pytest-cov` / `bandit` configuration and clean run
- [x] Plan 4.2: Pre-commit hooks and developer task runner
- [x] Plan 4.3: GitHub Actions: lint, unit, e2e matrix, Allure artifact
- [x] Plan 4.4: README, test strategy, contributing, security, changelog, env template

---

### Phase 5: Verification & Close-out
**Status:** ✅ Complete
**Objective:** Prove every success criterion empirically and record state.
**Depends on:** Phase 4

**Plans:**
- [x] Plan 5.1: Lint, types, unit+coverage, collection, headless smoke evidence
- [x] Plan 5.2: State snapshot + atomic conventional commits

### Verification evidence (2026-12-16)

| Gate | Command | Result |
|------|---------|--------|
| Lint | `ruff check .` | All checks passed |
| Format | `ruff format --check .` | 118 files already formatted |
| Types | `mypy` | Success: no issues in 18 files |
| Unit + coverage | `pytest -m unit --cov=utilities` | 40 passed, 78.29% (gate 60%) |
| Collection | `pytest --collect-only` | 64 tests collected |
| Static security | `bandit -r utilities pages conftest.py testdata -ll -q` | clean |
| Dependencies | `pip-audit --strict` | No known vulnerabilities |
| Smoke + regression | `pytest -m "smoke or regression" --headless` | 10 passed, 1 skipped (destructive gate) |
| API + security | `pytest -m "api or security"` | 9 passed |
| Performance | `pytest -m performance --headless` | 2 passed |
| Accessibility | `pytest -m accessibility --headless` | 2 passed |
| Destructive path | `pytest ...::test_add_search_delete_employee --run-destructive --headless` | 1 passed (created + deleted employee) |
