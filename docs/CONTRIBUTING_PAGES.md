# Page Object Contribution Guide

This guide defines the conventions, patterns, and requirements for adding new Page Objects to the OrangeHRM test framework.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [File & Class Naming](#file--class-naming)
3. [Locator Conventions](#locator-conventions)
4. [BasePage Method Usage](#basepage-method-usage)
5. [Page Object Template](#page-object-template)
6. [Registration & Fixtures](#registration--fixtures)
7. [Code Review Checklist](#code-review-checklist)
8. [Testing New Page Objects](#testing-new-page-objects)

---

## Architecture Overview

```
pages/
├── base_page.py          # BasePage - all page objects inherit from this
├── login_page.py         # LoginPage - authentication
├── dashboard_page.py     # DashboardPage - navigation shell
├── pim_page.py           # PimPage - employee management
├── admin_page.py         # AdminPage - system users
├── <new_module>_page.py  # NEW: Your page object here
└── __init__.py           # Exports all page classes
```

**Design Principles:**
- **Single Responsibility**: One page object per logical UI module
- **Intent-Revealing Methods**: Methods describe *what* not *how* (e.g., `search_employee_by_id()` not `click_search_then_type_id()`)
- **No Test Logic**: Page objects contain only UI interactions; assertions belong in tests
- **Explicit Waits Only**: Never use implicit waits or `time.sleep()`

---

## File & Class Naming

| Module | File | Class | Export |
|--------|------|-------|--------|
| Leave | `leave_page.py` | `LeavePage` | `from pages.leave_page import LeavePage` |
| Time | `time_page.py` | `TimePage` | `from pages.time_page import TimePage` |
| Recruitment | `recruitment_page.py` | `RecruitmentPage` | `from pages.recruitment_page import RecruitmentPage` |

**Rules:**
- File: `{module}_page.py` (snake_case, lowercase)
- Class: `{Module}Page` (PascalCase)
- Export in `pages/__init__.py`

---

## Locator Conventions

### Locator Format
```python
from selenium.webdriver.common.by import By

# Tuple: (By.STRATEGY, "selector")
ELEMENT_NAME = (By.CSS_SELECTOR, ".oxd-input")
BUTTON_SAVE = (By.CSS_SELECTOR, "button[type='submit']")
LINK_BY_TEXT = (By.XPATH, "//a[normalize-space()='Link Text']")
```

### Naming Pattern
```python
# {PAGE}_{ACTION}_{ELEMENT_TYPE}
EMPLOYEE_LIST_TABLE = (By.CSS_SELECTOR, ".oxd-table-card")
ADD_EMPLOYEE_BUTTON = (By.CSS_SELECTOR, "button:has-text('Add')")
FIRST_NAME_INPUT = (By.NAME, "firstName")
SEARCH_NAME_INPUT = (By.XPATH, "//label[normalize-space()='Employee Name']/../following-sibling::div//input")
TOAST_MESSAGE = (By.CSS_SELECTOR, ".oxd-toast-content")
```

### XPath Guidelines
- Use `normalize-space()` for text matching
- Quote safely with `waits.xpath_literal()` (handles apostrophes)
- Prefer CSS selectors for performance; XPath only when needed

```python
# Good
(By.XPATH, f"//span[normalize-space()={xpath_literal(module_name)}]")

# Avoid
(By.XPATH, f"//span[text()='{module_name}']")  # Breaks on apostrophes
```

---

## BasePage Method Usage

### Core Methods (Use These)

| Method | Purpose | Example |
|--------|---------|---------|
| `find(locator)` | Wait for visible, return WebElement | `self.find(self.USERNAME_INPUT)` |
| `find_all(locator)` | Return all matching elements | `self.find_all(self.TABLE_ROWS)` |
| `click_element(locator, retries=2, allow_js_fallback=False)` | Resilient click with retries | `self.click_element(self.SAVE_BUTTON)` |
| `enter_text(locator, text, mask=False, clear=True)` | Type text (masks passwords in logs) | `self.enter_text(self.PASSWORD_INPUT, pwd, mask=True)` |
| `get_text(locator)` | Get visible text | `self.get_text(self.ERROR_ALERT)` |
| `is_visible(locator, timeout=2)` | Boolean visibility check | `if self.is_visible(self.TOAST): ...` |
| `wait_for_any_visible(locators)` | Wait for first of multiple | `self.wait_for_any_visible([self.TABLE, self.EMPTY])` |

### Table Helpers

```python
# Get normalized row texts (handles multi-line cells)
rows = self.get_row_texts(self.TABLE_ROWS)
# Returns: ["John | Doe | EMP001", "Jane | Smith | EMP002"]

# Search with deterministic wait for results
self.search_and_wait_for_results(
    input_locator=self.SEARCH_INPUT,
    button_locator=self.SEARCH_BUTTON,
    query="EMP001",
    table_locator=self.TABLE_ROWS,
    empty_locator=self.NO_RECORDS,
    loader_locator=self.LOADER,  # optional
)
```

### JS Fallback (Opt-In Only)
```python
# Only when genuine overlay bug blocks click
self.click_element(self.TRICKY_BUTTON, allow_js_fallback=True)
```

---

## Page Object Template

Create `pages/{module}_page.py`:

```python
"""Page object for the {Module} module."""

from __future__ import annotations

from typing import ClassVar

from selenium.webdriver.common.by import By

from pages.base_page import BasePage
from utilities.waits import xpath_literal


class {Module}Page(BasePage):
    """Page object for {Module} - brief description."""

    # --- Locators ---
    HEADER = (By.CSS_SELECTOR, "h6.oxd-topbar-header-breadcrumb-module")
    PRIMARY_ACTION_BUTTON = (By.CSS_SELECTOR, "button[type='submit']")
    SEARCH_INPUT = (By.XPATH, "//label[normalize-space()='Search']/../following-sibling::div//input")
    TABLE_ROWS = (By.CSS_SELECTOR, ".oxd-table-card")
    NO_RECORDS_TEXT = (By.XPATH, "//span[normalize-space()='No Records Found']")
    LOADER = (By.CSS_SELECTOR, ".oxd-loading-spinner")

    # URL fragment for navigation verification
    URL_FRAGMENT: ClassVar[str] = "{module}"

    # --- Verification ---
    def verify_page_loaded(self) -> None:
        """Assert page is fully loaded and ready."""
        assert self.is_visible(self.HEADER, timeout=self.settings.explicit_wait), (
            "{Module} header not visible"
        )
        assert self.get_text(self.HEADER).strip().lower() == "{module}", (
            f"Page header mismatch: expected '{module}'"
        )

    # --- Actions ---
    def primary_action(self, param: str) -> None:
        """Perform primary action with param."""
        self.enter_text(self.SEARCH_INPUT, param)
        self.click_element(self.PRIMARY_ACTION_BUTTON)
        self.wait.until(
            lambda d: self.URL_FRAGMENT in d.current_url.lower(),
            f"Navigation to {self.URL_FRAGMENT} failed"
        )

    def search(self, query: str) -> None:
        """Search and wait for results to stabilize."""
        self.search_and_wait_for_results(
            self.SEARCH_INPUT,
            self.PRIMARY_ACTION_BUTTON,  # or dedicated SEARCH_BUTTON
            query,
            self.TABLE_ROWS,
            self.NO_RECORDS_TEXT,
            loader_locator=self.LOADER,
        )

    def get_results(self) -> list[str]:
        """Return normalized table rows."""
        return self.get_row_texts(self.TABLE_ROWS)

    def delete_by_id(self, record_id: str) -> bool:
        """Delete record by exact ID match."""
        self.search(record_id)
        for row in self.find_all(self.TABLE_ROWS):
            cells = [cell.text.strip() for cell in row.find_elements(*self.TABLE_CELLS)]
            if record_id in cells:
                self._delete_row(row)
                return True
        return False

    # --- Private Helpers ---
    def _delete_row(self, row) -> None:
        """Internal: click delete icon and confirm."""
        trash = row.find_element(*self.DELETE_ICON)
        self._scroll_into_view(trash)
        trash.click()
        self.click_element(self.CONFIRM_DELETE_BUTTON)
        assert self.is_visible(self.TOAST_MESSAGE, timeout=self.settings.explicit_wait), (
            "Delete confirmation toast not visible"
        )
```

---

## Registration & Fixtures

### 1. Export in `pages/__init__.py`

```python
# pages/__init__.py
from pages.{module}_page import {Module}Page

__all__ = [
    "BasePage",
    "LoginPage",
    "DashboardPage",
    "PimPage",
    "AdminPage",
    "{Module}Page",  # Add here
]
```

### 2. Add Navigation (if module is in sidebar)

In `pages/dashboard_page.py`:

```python
MODULE_URL_FRAGMENTS: ClassVar[dict[str, str]] = {
    ...
    "{module}": "{module}",  # Add entry
}
```

### 3. Create Test Fixtures (Optional)

In `conftest.py` if you need authenticated access:

```python
@pytest.fixture
def {module}_page(auth_driver) -> {Module}Page:
    DashboardPage(auth_driver).navigate_to("{Module}")
    return {Module}Page(auth_driver)
```

---

## Code Review Checklist

Before submitting PR, verify:

- [ ] **File naming**: `{module}_page.py` in `pages/`
- [ ] **Class naming**: `{Module}Page` inherits `BasePage`
- [ ] **Exported** in `pages/__init__.py`
- [ ] **Locators** follow naming convention, use `normalize-space()` for text
- [ ] **No implicit waits** or `time.sleep()` anywhere
- [ ] **Methods are intent-revealing**: `search_employee()` not `click_search_type_name()`
- [ ] **No assertions in page object** (except `verify_page_loaded()`)
- [ ] **Passwords masked**: `enter_text(..., mask=True)` for credentials
- [ ] **JS fallback opt-in only**: `allow_js_fallback=True` with comment why
- [ ] **Table helpers used**: `get_row_texts()`, `search_and_wait_for_results()`
- [ ] **XPath literal safety**: `xpath_literal()` for dynamic text
- [ ] **Type hints** on all public methods
- [ ] **Docstrings** on class and public methods
- [ ] **Unit test** for new page object in `tests/unit/test_driver_and_pages.py`

---

## Testing New Page Objects

### 1. Unit Test (Offline)

Add to `tests/unit/test_driver_and_pages.py`:

```python
class TestPageObjects:
    def test_{module}_page_navigate_quotes_apostrophe(self, monkeypatch):
        driver = MagicMock()
        driver.current_url = "https://example.com/web/index.php/o'brien/index"
        clicked = []
        page = {Module}Page(driver)
        monkeypatch.setattr(page, "click_element", lambda loc: clicked.append(loc))
        page.navigate_to("O'Brien")
        assert clicked == [("xpath", '//span[normalize-space()="O\'Brien"]')]
```

### 2. Integration Test (Requires Demo)

Create `tests/test_{module}.py`:

```python
"""Tests for {Module} module."""

from __future__ import annotations

import allure
import pytest

from pages.dashboard_page import DashboardPage
from pages.{module}_page import {Module}Page


@allure.feature("{Module}")
class Test{Module}:
    @pytest.mark.regression
    @allure.story("Navigate to {Module}")
    def test_navigate_to_{module}(self, auth_driver) -> None:
        DashboardPage(auth_driver).navigate_to("{Module}")
        page = {Module}Page(auth_driver)
        page.verify_page_loaded()

    @pytest.mark.regression
    @allure.story("Search in {Module}")
    def test_search_{module}(self, auth_driver) -> None:
        DashboardPage(auth_driver).navigate_to("{Module}")
        page = {Module}Page(auth_driver)
        page.search("test")
        results = page.get_results()
        assert isinstance(results, list)
```

---

## Quick Reference: Common Patterns

| Need | Pattern |
|------|---------|
| Click with retries | `self.click_element(locator, retries=3)` |
| Type password | `self.enter_text(locator, pwd, mask=True)` |
| Wait for table | `self.wait.until(lambda d: d.find_elements(*TABLE_ROWS))` |
| Search + wait | `self.search_and_wait_for_results(...)` |
| Get row data | `self.get_row_texts(TABLE_ROWS)` |
| Navigate + verify URL | `self.click_element(LINK); self.wait.until(lambda d: FRAGMENT in d.current_url)` |
| Handle stale rows | Wrap in retry loop catching `StaleElementReferenceException` |

---

## Related Documents

- [Architecture](ARCHITECTURE.md)
- [Test Strategy](TEST_STRATEGY.md)
- [Troubleshooting](TROUBLESHOOTING.md)

---

*Last updated: 2027-01-01*