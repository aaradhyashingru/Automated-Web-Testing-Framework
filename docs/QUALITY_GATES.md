# Quality Gates

All gates are configured in `pyproject.toml` and run locally and in CI.

## Gate matrix

| Gate | Command | Threshold | Failure meaning |
|------|---------|-----------|-----------------|
| Lint | `ruff check .` | 0 findings | Style, bug-risk or security lint violation |
| Format | `ruff format --check .` | 0 diffs | Unformatted code |
| Types | `mypy` | 0 errors | Type contract broken in `utilities/`, `pages/`, `conftest.py` |
| Unit tests | `pytest -m unit` | 100 % pass | Framework service regression |
| Coverage | `pytest -m unit --cov=utilities` | ≥ 60 % branch | Untested framework logic |
| Static security | `bandit -r utilities pages conftest.py testdata -ll -q` | 0 medium+ | Risky API usage in framework code |
| Dependencies | `pip-audit --strict` | 0 known CVEs | Vulnerable locked dependency |
| Markers | `pytest --strict-markers` | 0 unknown | Typo in a marker name |

## Why these thresholds

- **Coverage 60 % on `utilities/` only.** Page objects are exercised by browser tests;
  counting them in unit coverage would reward untested scaffolding. 60 % branch coverage on
  the service layer is the floor, not the target.
- **`mypy` on framework code, not tests.** Tests are dynamic by nature; the services they
  call must be typed.
- **`bandit` medium+.** Low-severity findings in test code are noise (e.g. `assert`).
- **`pip-audit --strict`** fails on any advisory affecting an installed package. If a CVE has
  no fix yet, pin and document an exception in this file.

## Pre-commit

```bash
pre-commit install
pre-commit run --all-files
```

Hooks: ruff (fix), ruff-format, YAML/TOML validation, merge-conflict and large-file checks,
trailing whitespace/EOF normalisation, private-key detection, and a local hook that refuses
to commit `.env`.

## CI enforcement

`lint` and `unit` jobs run on every push and pull request and require no secrets. `e2e` and
`integration` jobs run only when `TEST_USERNAME`/`TEST_PASSWORD` are configured; otherwise
they are skipped with a warning so forks are not blocked.

## Exceptions

Record any accepted exception here with an owner and an expiry date:

| Gate | Exception | Owner | Expiry |
|------|-----------|-------|--------|
| — | none | — | — |
