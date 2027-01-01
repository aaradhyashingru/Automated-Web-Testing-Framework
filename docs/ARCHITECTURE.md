# Architecture

## Layering

```
tests/  ──────────────►  pages/  ──────────────►  utilities/
(test intent)            (UI intent)               (framework services)
```

Rules enforced by review:

1. **Tests never contain locators.** They assert behaviour through page objects.
2. **Page objects never read configuration files.** They consume `get_settings()`.
3. **Utilities never import pages or tests.** Dependencies point one way only.
4. **No implicit waits.** `Settings` rejects non-zero `implicit_wait`; every wait is
   intent-revealing and bounded.

## Configuration model

`utilities/settings.py` defines a frozen dataclass with `__post_init__` validation
and enforces `https://` unless `ALLOW_INSECURE_HTTP=1` is set.
Loading is explicit and deterministic:

```
config.json → config.local.json → environment/.env → CLI overrides
```

## Browser lifecycle

`DriverFactory`:

- resolves drivers through **Selenium Manager** (no manual binary management);
- falls back to `webdriver-manager` if Selenium Manager cannot start a session;
- supports **Selenium Grid** via `grid_url` / `GRID_URL`;
- disables implicit waits and sets page/script timeouts;
- is exposed both as `create(settings)` and as a `session(settings)` context manager.

`conftest.py` owns the per-test `driver` fixture: create → navigate → yield → quit, so a
failed assertion can never leak a browser process.

## Synchronisation strategy

`pages/base_page.py` provides:

- `find`, `is_visible`, `wait_for_any_visible` — bounded explicit waits delegating to `utilities/waits.py`;
- `click_element` — clickability wait, scroll, retry (JS click disabled by default);
- `enter_text` — cross-platform select-all + clear + type with password masking;
- `search_and_wait_for_results` — waits for loaders to clear and results to match the query or empty state.

`utilities/waits.py` hosts reusable polling conditions (`wait_count`, `wait_invisible`,
`wait_stable`, ...) for future page objects.

## Test data

- **Login matrix** — Excel workbook generated from environment credentials
  (`testdata/create_testdata.py`), consumed by `ExcelReader`.
- **Employees** — `build_employee()` combines Faker names with a UUID suffix so parallel
  workers never collide. Created records are deleted in a `finally` block.

## Safety model

| Risk | Control |
|------|---------|
| Mutating a shared public demo | `destructive` marker + `RUN_DESTRUCTIVE` gate |
| Leaving test records behind | Cleanup in `finally`, `delete_employee_by_name` |
| Secret leakage | `.env` gitignored, pre-commit hook, masked logs, `.env.example` only |
| Flaky synchronisation | Explicit waits only, result-set polling, no `sleep` in page code |
| Browser process leaks | `try/finally` driver quit in the fixture |

## Reporting

- `allure-pytest` writes results to `reports/allure-results`.
- `conftest.py` writes `environment.properties` and `categories.json` at session start.
- On failure it attaches a screenshot, page source and current URL.
- Logs are namespaced (`qa.<Class>`), rotating, and worker-aware (`PYTEST_XDIST_WORKER`).

## Deliberate non-goals

- Hosting a local OrangeHRM instance (Docker Compose) — deferred so the suite stays
  runnable without heavy infrastructure.
- Cloud device farms (BrowserStack/SauceLabs) — integration point is `grid_url`.
- Page objects for modules not yet covered (Leave, Time, Recruitment).
