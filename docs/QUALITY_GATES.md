# Quality Gates

All gates are configured in `pyproject.toml` and run locally and in CI.

## Gate matrix

| Gate | Command | Threshold | Failure meaning |
|------|---------|-----------|-----------------|
| Lint | `ruff check .` | 0 findings | Style, bug-risk or security lint violation (including `S105`/`S106`/`S108` outside `tests/**`) |
| Format | `ruff format --check .` | 0 diffs | Unformatted code |
| Types | `mypy` | 0 errors | Type contract broken in `utilities/`, `pages/`, `conftest.py` |
| Unit tests | `pytest -m unit` | 100 % pass | Framework service regression |
| Coverage | `pytest -m unit --cov=utilities` | ≥ 70 % branch | Untested framework logic |
| Static security | `bandit -c pyproject.toml -r utilities pages conftest.py testdata -q` | 0 findings | Risky API usage in framework code (all severities) |
| Dependencies | `pip-audit --strict` | 0 known CVEs | Vulnerable locked dependency |
| Lockfiles | `pip install --require-hashes -r requirements-dev.lock` | SHA-256 verified | Tampered or unpinned dependency |
| Markers | `pytest --strict-markers` | 0 unknown | Typo in a marker name |

## Why these thresholds

- **Coverage 70 % on `utilities/` only.** Page objects are exercised by browser tests;
  counting them in unit coverage would reward untested scaffolding. 70 % branch coverage on
  the service layer is the floor, not the target.
- **`mypy` on framework code, not tests.** Tests are dynamic by nature; the services they
  call must be typed.
- **`bandit` all severities on framework code.** Test-specific noise is excluded by scope
  (`utilities pages conftest.py testdata`), so low-severity findings in framework code are caught.
- **`pip-audit --strict`** fails on any advisory affecting an installed package. If a CVE has
  no fix yet, pin and document an exception in this file.

## Pre-commit

```bash
pre-commit install
pre-commit run --all-files
```

Hooks: ruff (fix), ruff-format, YAML/TOML validation, merge-conflict and large-file checks,
trailing whitespace/EOF normalisation, private-key detection, and a cross-platform Python
`block-secret-files` hook that refuses to commit `.env`, `.env.*` (except `.env.example`),
`testdata/login.xlsx`, `testdata/config.local.json`, and key/certificate files.

## CI enforcement

`lint` and `unit` (Python 3.10, 3.12, 3.13 matrix) jobs run on every push and pull request
using hash-pinned lockfiles (`requirements*.lock`) and SHA-pinned GitHub Actions, and require
no secrets. `e2e` and `integration` jobs run with `ATTACH_PAGE_SOURCE=0` and
`CHROME_NO_SANDBOX=1` only when `TEST_USERNAME`/`TEST_PASSWORD` are configured; otherwise
they are skipped with a warning so forks are not blocked. All jobs publish JUnit summaries
to the workflow step summary and retain uploaded artifacts for 14 days.

## Exceptions

Record any accepted exception here with an owner and an expiry date:

| Gate | Exception | Owner | Expiry |
|------|-----------|-------|--------|
| — | none | — | — |
