# ADR-003: Explicit Destructive Test Gate

## Status
Accepted

## Context
The test target is a **shared public OrangeHRM demo**. Mutating tests (create/delete employees, users, leave requests) risk:
- Polluting the shared environment for other testers
- Deleting data created by other users
- Leaving orphaned test data when cleanup fails
- Accidental runs in CI without explicit intent

Traditional approaches:
- Run all tests, cleanup at end → fails if test crashes mid-way
- Separate test suite for destructive → easy to run accidentally
- Database transactions → not available on public demo

## Decision
**Gate all mutating tests behind explicit opt-in.**

### Implementation

1. **Marker**: `@pytest.mark.destructive` on mutating tests
2. **Gate**: `conftest.py` skips destructive tests unless enabled
3. **Enforcement**: Two ways to enable:
   - Environment variable: `RUN_DESTRUCTIVE=1`
   - CLI flag: `pytest --run-destructive`
4. **Cleanup**: Mandatory `finally` block or `verify_cleanup` context manager

```python
# conftest.py
def pytest_collection_modifyitems(config, items):
    if destructive_enabled(config):
        return
    skip = pytest.mark.skip(reason="destructive test: set RUN_DESTRUCTIVE=1...")
    for item in items:
        if "destructive" in item.keywords:
            item.add_marker(skip)
```

```python
# Test pattern
@pytest.mark.destructive
def test_add_employee(self, auth_driver):
    with verify_cleanup(lambda: pim_page.delete_employee_by_id(emp_id), emp_id):
        pim_page.add_employee(...)
```

## Consequences

### Positive
- **Safe by default**: `pytest` runs read-only suite safely on shared demo
- **Explicit intent**: `RUN_DESTRUCTIVE=1` or `--run-destructive` signals deliberate mutation
- **CI control**: CI can enable for dedicated runs; PRs run read-only
- **Cleanup enforcement**: `verify_cleanup` raises on failure (not just Allure warning)

### Negative
- **Extra step**: Developers must remember flag for destructive tests
- **CI complexity**: Separate job needed for destructive tests

### Neutral
- Read-only tests (`smoke`, `regression`, `api`, `a11y`, `perf`, `security`) run by default

## Alternatives Considered

| Option | Verdict |
|--------|---------|
| Separate test directory (`tests/destructive/`) | Rejected: easy to run accidentally, no enforcement |
| Database transaction rollback | Rejected: not available on public demo |
| Auto-cleanup via pytest fixture | Rejected: doesn't handle test crashes mid-way |
| Always run destructive, rely on unique IDs | Rejected: still pollutes shared demo |

## References
- `conftest.py:174-180` — Gate implementation
- `utilities/cleanup.py` — `verify_cleanup` context manager
- `tests/test_pim.py` — Usage example
- `.github/workflows/pytest-automation.yml` — CI separation