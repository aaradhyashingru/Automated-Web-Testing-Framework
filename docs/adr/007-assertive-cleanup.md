# ADR-007: Assertive Cleanup Verification

## Status
Accepted

## Context
Destructive tests create test data (employees, users) that must be cleaned up. Previous pattern:

```python
# OLD: Silent cleanup failure
try:
    pim_page.add_employee(...)
finally:
    try:
        pim_page.delete_employee_by_id(emp_id)
    except Exception as exc:
        allure.attach(str(exc), name="cleanup_warning")  # Test still PASSES
```

Problems:
- **False confidence**: Test passes even if cleanup fails
- **Data pollution**: Orphaned test data accumulates in shared demo
- **No enforcement**: Easy to forget cleanup or swallow exceptions
- **Debugging difficulty**: Cleanup issues hidden in Allure attachments

## Decision
**Cleanup failures must raise exceptions (not just attach to Allure).**

### Implementation

```python
# utilities/cleanup.py
@contextmanager
def verify_cleanup(
    cleanup_fn: Callable[[], None],
    identifier: str,
    *,
    description: str = "",
    attach_on_failure: bool = True,
) -> None:
    try:
        yield
    finally:
        try:
            result = cleanup_fn()
            if result is False:
                raise CleanupError(f"Cleanup returned False for {identifier}")
        except Exception as exc:
            if attach_on_failure:
                allure.attach(...)
            raise CleanupError(f"Cleanup FAILED for {identifier}: {exc}") from exc
```

### Usage

```python
# Test with assertive cleanup
with verify_cleanup(
    lambda: pim_page.delete_employee_by_id(emp_id),
    identifier=emp_id,
    description=f"Delete test employee {emp_id}",
):
    pim_page.add_employee(first_name, last_name, employee_id=emp_id)
    pim_page.search_employee_by_id(emp_id)
    # If test fails OR cleanup fails → exception raised
```

## Consequences

### Positive
- **Fail fast**: Cleanup failures surface immediately
- **No silent pollution**: Orphaned data caught in CI
- **Explicit contract**: `verify_cleanup` documents cleanup requirement
- **Allure integration**: Still attaches details on failure
- **Reusable**: Works for any cleanup callable

### Negative
- **Breaking change**: Existing tests need migration
- **Stricter**: Flaky cleanup now fails tests (may need `min_stable_reads`)

### Neutral
- Legacy `try/finally` pattern still works but discouraged

## Alternatives Considered

| Option | Verdict |
|--------|---------|
| Keep silent cleanup + Allure warning | Rejected: false passes |
| Separate cleanup verification test | Rejected: runs after, doesn't prevent pollution |
| Pytest fixture with `yield` cleanup | Rejected: doesn't handle test body exceptions well |
| Auto-cleanup via database triggers | Rejected: not available on public demo |

## References
- `utilities/cleanup.py` — `verify_cleanup`, `CleanupError`, `assert_cleanup`
- `tests/test_pim.py` — Migrated destructive test
- `docs/TROUBLESHOOTING.md#6-destructive-test-cleanup-failure` — Troubleshooting