# ADR-001: No Implicit Waits — Explicit Waits Only

## Status
Accepted

## Context
Selenium provides two wait mechanisms:
- **Implicit waits**: Global timeout applied to all `find_element` calls
- **Explicit waits**: Per-element `WebDriverWait` with specific conditions

Historically, many frameworks used implicit waits as a "set and forget" approach. However, implicit waits cause several problems:
1. **Flaky double-wait behavior**: Implicit + explicit waits compound unpredictably
2. **Hidden coupling**: Test timing depends on global state
3. **Debugging difficulty**: Failures occur at arbitrary `find_element` calls
4. **No intent revelation**: Can't distinguish "element not in DOM" from "element not visible"

The OrangeHRM demo site has variable latency (1-30s), making fixed implicit waits either too short (flaky) or too long (slow).

## Decision
**Ban implicit waits entirely.** The framework enforces:
- `implicit_wait = 0` in all Settings (validated at startup)
- All synchronization via explicit `WebDriverWait` with specific conditions
- Reusable wait helpers in `utilities/waits.py`
- BasePage methods use explicit waits internally

```python
# settings.py validation
if self.implicit_wait != 0:
    raise ConfigurationError(
        "implicit_wait must be 0: the framework uses explicit waits only..."
    )
```

## Consequences

### Positive
- **Deterministic timing**: Every wait has explicit timeout and condition
- **Intent-revealing**: `wait_visible()`, `wait_clickable()`, `wait_for_text()` show *what* we're waiting for
- **Composable**: Wait conditions can be combined, extended, parameterized
- **Debuggable**: Failure points directly to the specific condition that timed out
- **No hidden coupling**: Tests don't affect each other's timing

### Negative
- **More verbose**: Must specify wait condition at each interaction point
- **Learning curve**: Contributors must learn explicit wait patterns

### Neutral
- BasePage encapsulates common patterns so page objects stay clean

## Alternatives Considered

| Option | Verdict |
|--------|---------|
| Implicit wait = 10s globally | Rejected: causes flaky double-waits |
| Implicit wait = 0, explicit optional | Rejected: leads to inconsistent usage |
| Hybrid: implicit for finds, explicit for clicks | Rejected: still has coupling issues |

## References
- [Selenium Waits Documentation](https://www.selenium.dev/documentation/webdriver/waits/)
- `utilities/waits.py` — Reusable explicit wait conditions
- `pages/base_page.py` — BasePage using explicit waits
- `utilities/settings.py:96-100` — Validation enforcement