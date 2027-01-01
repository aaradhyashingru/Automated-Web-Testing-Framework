# Troubleshooting & Flaky Test Debugging Runbook

Decision-tree style guide for diagnosing and fixing common test failures in the OrangeHRM framework.

---

## Quick Decision Tree

```
TEST FAILS
    │
    ├─► Is it a **timeout / element not found**?
    │       │
    │       ├─► Demo site slow? → Increase EXPLICIT_WAIT / PAGE_LOAD_TIMEOUT
    │       ├─► Element genuinely missing? → Check locator / page structure
    │       └─► Stale element? → Use wait_stable(min_stable_reads=3)
    │
    ├─► Is it **ElementClickInterceptedException**?
    │       │
    │       ├─► Overlay/modal blocking? → Wait for overlay to disappear
    │       ├─► Animation in progress? → Add small explicit wait
    │       └─► Genuine bug? → Use allow_js_fallback=True (document why)
    │
    ├─► Is it **CSRF / auth failure**?
    │       │
    │       ├─► Session expired? → Check login flow / cookie handling
    │       ├─► Token extraction failed? → Verify login page HTML structure
    │       └─► Running destructive without cleanup? → Check RUN_DESTRUCTIVE
    │
    ├─► Is it **driver/session crash**?
    │       │
    │       ├─► OOM / container limits? → Set CHROME_NO_SANDBOX=1, --disable-dev-shm-usage
    │       ├─► Version mismatch? → Selenium Manager handles; check webdriver-manager fallback
    │       └─► Grid connection lost? → Verify GRID_URL, network policies
    │
    └─► Is it **flaky (passes on retry)**?
            │
            ├─► Network timing? → Add retries / increase timeouts
            ├─► Race condition? → Use wait_stable / wait_for_text
            └─► Demo site instability? → Quarantine test, run nightly
```

---

## Common Issues & Fixes

### 1. Demo Site Timeout / Slow Response

**Symptoms:**
- `TimeoutException: Element not visible`
- `TimeoutException: Element not clickable`
- Tests pass locally but fail in CI

**Root Cause:** Shared public demo has variable latency (1-30s).

**Fixes:**
```bash
# Increase timeouts via env
EXPLICIT_WAIT=30
PAGE_LOAD_TIMEOUT=60
API_TIMEOUT=30

# Or in testdata/config.json
{
    "explicit_wait": 30,
    "page_load_timeout": 60,
    "api_timeout": 30
}
```

**When to use:** Off-peak hours, known demo slowness, CI environments.

---

### 2. ElementClickInterceptedException

**Symptoms:**
- `ElementClickInterceptedException: element click intercepted`
- Click works on retry

**Root Cause:** OrangeHRM has loading overlays, toasts, or animations that temporarily cover elements.

**Decision Tree:**
```
Click intercepted?
    │
    ├─► Is there a visible overlay/toast?
    │       │
    │       ├─► YES → Wait for overlay to disappear first
    │       │         wait_invisible(overlay_locator)
    │       │
    │       └─► NO → Is element animating?
    │               │
    │               ├─► YES → wait_for_text / wait_stable before click
    │               │
    │               └─► NO → Genuine bug? Use allow_js_fallback=True
    │                       # Document: "Overlay bug ORANGEHRM-1234"
```

**Code Pattern:**
```python
# Wait for overlay first
self.wait.until(EC.invisibility_of_element_located(OVERLAY_LOCATOR))

# Then click with retries
self.click_element(BUTTON, retries=3)

# Last resort (document why)
self.click_element(BUTTON, allow_js_fallback=True)
```

---

### 3. StaleElementReferenceException in Tables

**Symptoms:**
- `StaleElementReferenceException` when reading table rows
- Happens after search/filter/pagination

**Root Cause:** Table DOM is replaced after async operations.

**Fix: Use `wait_stable` with higher `min_stable_reads`**
```python
# Default: 2 reads (may match transiently)
rows = self.wait_stable(driver, TABLE_ROWS, timeout=15)

# Better for async tables: 3+ reads
rows = self.wait_stable(
    driver,
    TABLE_ROWS,
    timeout=15,
    min_stable_reads=3,  # Requires 3 consecutive identical reads
)

# Or use search_and_wait_for_results (built-in stability)
self.search_and_wait_for_results(
    input_locator=SEARCH_INPUT,
    button_locator=SEARCH_BUTTON,
    query="EMP001",
    table_locator=TABLE_ROWS,
    empty_locator=NO_RECORDS,
    loader_locator=LOADER,
)
```

---

### 4. CSRF Token Extraction Failure

**Symptoms:**
- `ApiError: Failed to extract CSRF token from OrangeHRM login page`
- API tests fail at login

**Root Cause:** Login page HTML structure changed; token attribute format differs.

**Debug Steps:**
```python
# 1. Capture actual login page HTML
login_page = api_client.get_login_page()
print(login_page.text)  # Check for :token="..." pattern

# 2. Current regex expects:
#    <input type="hidden" name="_token" :token="abc123&quot;">
#    or similar Vue.js attribute

# 3. If format changed, update extract_csrf_token() in api_client.py
def extract_csrf_token(self, html: str) -> str:
    # Try multiple patterns
    patterns = [
        r':token="([^"]+)"',
        r'name="_token" value="([^"]+)"',
        r'csrf-token["\']:\s*["\']([^"\']+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, html)
        if match:
            return match.group(1).replace("&quot;", "").strip('"')
    raise ApiError("Failed to extract CSRF token")
```

---

### 5. Driver Session Dies / WebDriverException

**Symptoms:**
- `WebDriverException: Session not created`
- `WebDriverException: disconnected: unable to connect to renderer`
- Chrome crashes in headless CI

**Common Causes & Fixes:**

| Cause | Fix |
|-------|-----|
| Container OOM | `CHROME_NO_SANDBOX=1` + `--disable-dev-shm-usage` (auto-set in Docker) |
| Driver version mismatch | Selenium Manager handles; ensure `webdriver-manager` fallback works |
| GPU acceleration issues | Headless mode: `--disable-gpu` (already set) |
| Shared memory too small | `--disable-dev-shm-usage` or mount larger `/dev/shm` |
| Selenium Grid timeout | Increase `GRID_URL` timeout, check network policies |

**Debug:**
```bash
# Run with verbose logging
LOG_LEVEL=DEBUG pytest -m smoke

# Check driver version compatibility
python -c "from selenium import webdriver; print(webdriver.__version__)"
```

---

### 6. Destructive Test Cleanup Failure

**Symptoms:**
- Test passes but employee/user remains in system
- `cleanup_warning` attached to Allure but test passes

**Root Cause:** `verify_cleanup` not used or cleanup swallows exception.

**Fix: Use `verify_cleanup` context manager**
```python
from utilities.cleanup import verify_cleanup

with verify_cleanup(
    lambda: pim_page.delete_employee_by_id(emp_id),
    identifier=emp_id,
    description=f"Delete test employee {emp_id}",
):
    # Test logic here
    pim_page.add_employee(...)
    # If test fails OR cleanup fails → exception raised
```

**Legacy pattern (don't use):**
```python
# BAD - swallows cleanup failure
try:
    pim_page.delete_employee_by_id(emp_id)
except Exception as exc:
    allure.attach(str(exc), name="cleanup_warning")  # Test still passes!
```

---

### 7. Flaky Test Detection & Quarantine

**When to Quarantine:**
- Test fails 1+ times in 10 runs on stable code
- Failure is non-deterministic (timing, race condition)
- Root cause is external (demo site, network)

**Process:**
1. **Label**: Add `@pytest.mark.flaky` to test
2. **Document**: Create GitHub issue with failure logs
3. **Quarantine**: Move to separate test file `tests/flaky/`
4. **Fix or Remove**: Target fix within 2 sprints

**CI Integration (Future):**
```yaml
# .github/workflows/flaky.yml
- name: Run quarantined flaky tests
  run: pytest tests/flaky --reruns 3 --reruns-delay 5
```

---

### 8. Configuration Issues

| Error | Cause | Fix |
|-------|-------|-----|
| `Missing TEST_USERNAME or TEST_PASSWORD` | `.env` not configured | `cp .env.example .env` and fill credentials |
| `implicit_wait must be 0` | config.json has implicit_wait > 0 | Set `"implicit_wait": 0` |
| `insecure http://` | BASE_URL is http without ALLOW_INSECURE_HTTP | Use https or `ALLOW_INSECURE_HTTP=1` |
| `Browser 'safari' not supported` | Invalid BROWSER value | Use chrome, edge, or firefox |

---

## Environment-Specific Tuning

### Local Development
```bash
# .env
HEADLESS=false
EXPLICIT_WAIT=15
ATTACH_PAGE_SOURCE=1
LOG_LEVEL=DEBUG
```

### CI (GitHub Actions)
```yaml
env:
  HEADLESS: "true"
  EXPLICIT_WAIT: "30"
  PAGE_LOAD_TIMEOUT: "60"
  ATTACH_PAGE_SOURCE: "0"
  CHROME_NO_SANDBOX: "1"
  LOG_LEVEL: "INFO"
```

### Docker Compose (Local OrangeHRM)
```bash
# .env
BASE_URL=http://localhost:8080
ALLOW_INSECURE_HTTP=1
RUN_DESTRUCTIVE=1
EXPLICIT_WAIT=20
```

---

## Debugging Commands

```bash
# Run single test with maximum verbosity
pytest tests/test_login.py::TestLogin::test_valid_login_smoke -vvs --log-cli-level=DEBUG

# Capture screenshot on failure (auto-enabled)
# Check: screenshots/test_name_YYYYMMDD_HHMMSS.png

# Run with Allure report
pytest --alluredir=reports/allure-results
allure open reports/allure-results

# Run only smoke tests (fast)
pytest -m smoke

# Run with xdist parallel (4 workers)
pytest -n 4 -m "smoke or regression"

# Run destructive tests (requires flag)
pytest --run-destructive -m destructive

# Debug specific test with pdb
pytest tests/test_pim.py::TestPIM::test_add_search_delete_employee --run-destructive --pdb

# Check settings being used
pytest --collect-only -v | grep "test_" | head -20
```

---

## Log Analysis

**Key Loggers:**
- `qa.DriverFactory` — Browser startup/config
- `qa.BasePage` — Element interactions
- `qa.LoginPage` / `qa.DashboardPage` — Page-specific
- `qa.CleanupVerifier` — Cleanup verification
- `qa.HealthCheck` — Pre-flight checks

**Search Patterns:**
```bash
# Find all errors
grep "ERROR" logs/automation_*.log

# Find click retries
grep "Click retry" logs/automation_*.log

# Find health check
grep "Health check" logs/automation_*.log

# Find cleanup issues
grep "Cleanup" logs/automation_*.log
```

---

## Escalation Path

1. **Check this runbook** for known pattern
2. **Search logs** for error pattern
3. **Run locally** with `HEADLESS=false` `LOG_LEVEL=DEBUG`
4. **Create minimal repro** - isolate to single test
5. **File GitHub issue** with:
   - Test name & marker
   - Full error traceback
   - Relevant log excerpt
   - Environment (local/CI, OS, Python version)
   - Demo site status (if known)
6. **Tag `@framework-maintainer`** for review

---

## Related Documents

- [Architecture](ARCHITECTURE.md) — Framework design decisions
- [Page Object Guide](CONTRIBUTING_PAGES.md) — Adding new page objects
- [Test Strategy](TEST_STRATEGY.md) — Testing approach

---

*Last updated: 2027-01-01*