# ADR-008: Pre-Flight Health Check at Session Start

## Status
Accepted

## Context
Tests run against a **shared public demo** that experiences:
- Periodic downtime (maintenance, overload)
- Variable latency (1-30s response times)
- Regional outages

Running full test suite against a down target wastes:
- CI minutes (15-30 min per run)
- Developer time (false failures)
- Resources (browser sessions, API calls)

Previous behavior: Tests start immediately, fail at first `driver.get()` with cryptic timeout.

## Decision
**Run lightweight health check at pytest session start; fail fast if target unreachable.**

### Implementation

```python
# utilities/health_check.py
def check_target_health(
    settings: Settings,
    timeout: int = None,
    retries: int = 3,
    backoff_factor: float = 0.5,
) -> dict[str, Any]:
    """Verify target responds with HTTP 200 on login page."""
    check_url = urljoin(settings.base_url, "/web/index.php/auth/login")
    # Retry with exponential backoff
    # Return {"status": "healthy", "response_time_ms": ..., "attempt": ...}
    # Raise HealthCheckError on failure
```

```python
# conftest.py
def pytest_sessionstart(session):
    try:
        check_target_health(get_settings())
    except HealthCheckError as exc:
        if os.environ.get("CI"):
            raise  # Fail fast in CI
        logger.warning("Health check failed (continuing locally): %s", exc)
```

### Configuration
- `HEALTH_CHECK_RETRIES` (default: 3)
- `HEALTH_CHECK_TIMEOUT` (uses `API_TIMEOUT` by default)
- Auto-disabled if settings unavailable

## Consequences

### Positive
- **Fail fast**: CI stops in ~10s instead of 15+ min
- **Actionable error**: "Health check FAILED after 3 attempts: https://demo/..."
- **Local friendly**: Warns but continues locally (developer can investigate)
- **Configurable**: Retries, timeout, backoff via env
- **Metrics**: Logs response time for trend detection

### Negative
- **Extra request**: One HTTP call per session (negligible)
- **False negatives**: Brief blip could fail session (mitigated: retries + backoff)

### Neutral
- Only checks login page (lightweight); deeper checks in tests

## Alternatives Considered

| Option | Verdict |
|--------|---------|
| Per-test health check | Rejected: too much overhead |
| Selenium-based check (driver.get) | Rejected: slow, requires browser |
| Ping/ICMP check | Rejected: doesn't verify app health |
| No health check | Rejected: wastes CI on demo outages |

## References
- `utilities/health_check.py` — `check_target_health`, `HealthCheckError`
- `conftest.py` — `pytest_sessionstart` hook
- `.env.example` — `HEALTH_CHECK_RETRIES` env var (documented)