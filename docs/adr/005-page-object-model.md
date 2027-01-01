# ADR-005: Page Object Model with Intent-Revealing Methods

## Status
Accepted

## Context
UI test frameworks typically evolve through stages:
1. **Scripted**: Direct Selenium calls in tests
2. **Helper functions**: Reusable snippets
3. **Page Objects**: Encapsulate page-specific logic
4. **Intent-revealing Page Objects**: Methods describe *business actions*, not UI mechanics

Problems with lower stages:
- **Scripted**: Brittle, duplicated locators, hard to maintain
- **Helpers**: Still leak UI details into tests
- **Basic POM**: Methods like `click_save_button()` still reveal UI structure

The OrangeHRM demo has complex, dynamic UI (loading overlays, async tables, Vue.js components) requiring robust interaction patterns.

## Decision
**Page Objects expose intent-revealing business actions, not UI mechanics.**

### Principles

| Anti-Pattern | Intent-Revealing |
|--------------|------------------|
| `click_save_button()` | `save_employee()` |
| `type_in_first_name_field("John")` | `enter_first_name("John")` |
| `wait_for_table_to_load()` | `search_employee_by_id("EMP001")` |
| `get_table_cell_text(0, 2)` | `get_employee_rows()` → returns normalized data |

### BasePage Provides
- **Resilient interactions**: `click_element(retries=2)`, `enter_text(mask=True)`
- **Explicit waits**: `wait_visible`, `wait_clickable`, `wait_for_text`
- **Table helpers**: `get_row_texts()`, `search_and_wait_for_results()`
- **JS fallback**: Opt-in `allow_js_fallback=True` for genuine overlay bugs

### Page Object Contract
```python
class PimPage(BasePage):
    # Locators as class constants
    ADD_EMPLOYEE_TAB = (By.CSS_SELECTOR, "a[href*='addEmployee']")
    FIRST_NAME_INPUT = (By.NAME, "firstName")
    SAVE_BUTTON = (By.CSS_SELECTOR, "button[type='submit']")

    # Intent-revealing methods
    def add_employee(self, first_name, last_name, employee_id=None):
        self.go_to_add_employee()
        self.enter_text(self.FIRST_NAME_INPUT, first_name)
        self.enter_text(self.LAST_NAME_INPUT, last_name)
        if employee_id:
            self.enter_text(self.EMPLOYEE_ID_INPUT, employee_id)
        self.click_element(self.SAVE_BUTTON)
        # Verify success
        assert self.is_visible(self.TOAST_MESSAGE, timeout=wait)

    # No assertions except verify_page_loaded()
    # Returns data, doesn't assert
    def get_employee_rows(self) -> list[str]:
        return self.get_row_texts(self.TABLE_ROWS)
```

## Consequences

### Positive
- **Tests read like specifications**: `pim_page.add_employee("John", "Doe")`
- **Maintainable**: Locator changes only in Page Object
- **Reusable**: Same action used across multiple tests
- **Abstracts UI complexity**: Overlays, retries, waits hidden
- **Type hints**: IDE support for method discovery

### Negative
- **More upfront work**: Page Objects require design before tests
- **Abstraction leakage risk**: Over-abstracting hides debugging info

### Neutral
- Assertions stay in tests (single responsibility)

## Alternatives Considered

| Option | Verdict |
|--------|---------|
| Screenplay Pattern | Rejected: over-engineered for this scope |
| Robot Framework keywords | Rejected: adds dependency, less Pythonic |
| Direct Selenium in tests | Rejected: brittle, unmaintainable |
| Action classes (Selenium) | Rejected: still low-level, no business intent |

## References
- `pages/base_page.py` — Foundation with explicit waits, retries, table helpers
- `pages/pim_page.py` — Example implementation
- `docs/CONTRIBUTING_PAGES.md` — Contribution guide with template
- `tests/test_pim.py` — Tests using intent-revealing methods