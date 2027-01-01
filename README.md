# OrangeHRM Test Framework

Industry-grade UI, API and quality-attribute test framework for the
[OrangeHRM open-source demo](https://opensource-demo.orangehrmlive.com/), built with
**Python 3.10+**, **Selenium 4**, **PyTest** and **Allure**.

The suite is **read-only by default**: tests that create or delete data are gated behind an
explicit opt-in so the shared public demo is never mutated by accident.

---

## Highlights

| Area | Implementation |
|------|----------------|
| Design pattern | Page Object Model with an explicit-wait base page (no implicit waits) |
| Configuration | Immutable, validated `Settings` merged from JSON → local JSON → env → CLI |
| Browsers | Chrome, Edge, Firefox via Selenium Manager, or any Selenium Grid |
| Data | Excel-driven login matrix + collision-free `Faker`/UUID employee factory |
| Reporting | Allure results, sanitised environment metadata, failure screenshots + optional redacted page source |
| Safety | `destructive` marker skipped unless `RUN_DESTRUCTIVE=1`; cleanup in `finally` |
| Quality gates | `ruff`, `mypy`, `bandit`, `pip-audit`, unit coverage gate |
| CI | Separate lint / unit / e2e / integration jobs with artifact uploads |
| Docs | Architecture, test strategy, quality gates, contributing, security |

## Architecture

```
.
├── pages/                  # Page Objects (locators + intent-level actions)
│   ├── base_page.py        # Explicit waits, retries, opt-in JS click fallback, table helpers
│   ├── login_page.py
│   ├── dashboard_page.py
│   ├── pim_page.py
│   └── admin_page.py
├── utilities/              # Framework services (no test logic)
│   ├── settings.py         # Typed, validated configuration (single source of truth)
│   ├── driver_factory.py   # Selenium Manager / Grid driver lifecycle
│   ├── waits.py            # Reusable explicit-wait conditions
│   ├── api_client.py       # Retrying HTTP session with CSRF-aware login
│   ├── endpoints.py        # Route catalogue
│   ├── data_factory.py     # Unique employee / credential builders
│   ├── logger.py           # Namespaced rotating logs (xdist aware)
│   ├── screenshot.py       # Failure screenshots
│   └── excel_reader.py     # Data-driven test input
├── tests/
│   ├── test_login.py       # Smoke + Excel data-driven auth
│   ├── test_dashboard.py   # Navigation shell
│   ├── test_pim.py         # Employee search; add/delete is gated
│   ├── test_admin.py       # System user search
│   ├── unit/               # Offline framework tests (coverage gate)
│   ├── api/                # REST contract & schema tests
│   ├── accessibility/      # axe-core WCAG audits
│   ├── performance/        # Navigation timing + API latency SLAs
│   └── security/           # Headers, cookies, auth boundaries
├── conftest.py             # Fixtures, CLI options, safety gate, failure artifacts
├── testdata/               # config.json, generated login.xlsx
└── pyproject.toml          # pytest + coverage + ruff + mypy configuration
```

## Quick start

```bash
python -m venv .venv
source .venv/Scripts/activate        # Git Bash on Windows; use .venv\Scripts\activate on cmd
pip install --require-hashes -r requirements-dev.lock
cp .env.example .env                 # then set TEST_USERNAME / TEST_PASSWORD
python testdata/create_testdata.py   # optional: regenerate Excel login data
pytest -m "smoke or regression"
```

Single command on Windows (runs the suite and opens the Allure report):

```bat
run_framework.bat
```

## Configuration

Settings merge in this order (later wins):

1. `testdata/config.json` — committed defaults
2. `testdata/config.local.json` — developer overrides (gitignored)
3. Environment variables / `.env` — `BROWSER`, `HEADLESS`, `BASE_URL`, `GRID_URL`,
   `EXPLICIT_WAIT`, `PAGE_LOAD_TIMEOUT`, `API_TIMEOUT`, `TEST_USERNAME`,
   `TEST_PASSWORD`, `RUN_DESTRUCTIVE`, `LOG_LEVEL`, `ALLOW_INSECURE_HTTP`,
   `ATTACH_PAGE_SOURCE`, `CHROME_NO_SANDBOX`, `ARTIFACT_RETENTION_DAYS`
4. CLI flags — `--browser`, `--headless`, `--base-url`, `--run-destructive`

Invalid configuration fails fast with an actionable message (for example, a non-zero
`implicit_wait` is rejected because the framework uses explicit waits only, and cleartext
`http://` URLs are rejected unless `ALLOW_INSECURE_HTTP=1` is set).

### Optional local Docker target

For isolated destructive, load, or security testing without touching the shared public demo:

```bash
ORANGEHRM_DB_PASSWORD=<strong-password> docker compose up -d
ALLOW_INSECURE_HTTP=1 BASE_URL=http://127.0.0.1:8080 pytest -m "smoke or regression"
```

## Running tests

| Command | What it runs |
|---------|--------------|
| `pytest -m smoke` | Fast read-only confidence checks |
| `pytest -m regression` | Broader read-only functional coverage |
| `pytest -m datadriven` | Excel-driven login matrix |
| `pytest -m "api or security"` | REST + passive security checks |
| `pytest -m accessibility` | axe-core WCAG audits |
| `pytest -m performance` | Navigation timing and API latency |
| `pytest -m unit` | Offline unit tests (no browser, no credentials) |
| `pytest -n 4` | Parallel execution with xdist |
| `pytest --run-destructive` | Explicitly enables data-mutating tests |
| `pytest --headless --browser firefox` | Runtime overrides |

Generate the Allure report:

```bash
allure open reports/allure-results        # Allure 3 (results directory)
allure generate reports/allure-results -o reports/allure-report --clean
```

## Quality gates

```bash
ruff check .                 # lint
ruff format --check .        # formatting
mypy                         # static types (utilities, pages, conftest)
pytest -m unit --cov=utilities --cov-report=term-missing   # coverage gate (70%)
bandit -c pyproject.toml -r utilities pages conftest.py testdata -q  # security scan (all severities)
pip-audit --strict                                         # dependency vulnerabilities
```

Install the git hook so the fast gates run before every commit:

```bash
pre-commit install
pre-commit run --all-files
```

See [docs/QUALITY_GATES.md](docs/QUALITY_GATES.md) for thresholds and rationale.

## CI pipeline

`.github/workflows/pytest-automation.yml` runs:

| Job | Needs secrets | Purpose |
|-----|---------------|---------|
| `lint` | no | ruff, mypy, bandit, pip-audit |
| `unit` | no | Offline unit tests (Python 3.10 / 3.12 / 3.13) + coverage/JUnit artifacts |
| `preflight` | – | Detects whether test credentials are configured |
| `e2e` | yes | Smoke + regression in headless Chrome, Allure results |
| `integration` | yes | API, accessibility, performance, security |

Fork pull requests without secrets skip the integration jobs with a warning instead of
failing. Credentials are injected from repository secrets and never printed.

## Safety and secrets

- `.env` and generated `testdata/login.xlsx` are gitignored; pre-commit `block-secret-files` blocks secrets and local data files.
- `testdata/login.xlsx` stores symbolic keys only — real passwords are resolved in memory at runtime.
- A centralized `SecretRedactingFilter` masks registered secrets (`********`) across all log handlers.
- `ATTACH_PAGE_SOURCE` defaults to `0` in CI; when enabled, hidden inputs, CSRF tokens, and query-string values are redacted.
- `destructive` tests require `RUN_DESTRUCTIVE=1` **and** are written with cleanup blocks.
- The default target is a **shared public demo**: keep mutating runs rare and short-lived, or use `docker-compose.yml`.

## Documentation

- [Architecture and design decisions](docs/ARCHITECTURE.md)
- [Test strategy](docs/TEST_STRATEGY.md)
- [Quality gates](docs/QUALITY_GATES.md)
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Changelog](CHANGELOG.md)

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `Missing TEST_USERNAME or TEST_PASSWORD` | Copy `.env.example` to `.env` and fill both values |
| Driver download blocked | Set `GRID_URL` to a Selenium Grid, or install a matching driver manually |
| Demo is slow/timing out | Raise `EXPLICIT_WAIT` / `PAGE_LOAD_TIMEOUT`; re-run during off-peak hours |
| Destructive test skipped | Set `RUN_DESTRUCTIVE=1` or pass `--run-destructive` |
| Allure shows no environment | Ensure `reports/allure-results` is writable; metadata is written at session start |

## License

MIT — see [LICENSE](LICENSE).
