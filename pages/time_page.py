"""Page object for the Time module."""

from __future__ import annotations

from contextlib import suppress
from typing import ClassVar

from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class TimePage(BasePage):
    """Page object for Time - Time tracking (timesheets, projects, punch in/out)."""

    # --- Locators ---
    HEADER = (By.CSS_SELECTOR, "h6.oxd-topbar-header-breadcrumb-module")

    # Timesheet search fields
    SEARCH_EMPLOYEE_NAME = (
        By.XPATH,
        "//label[normalize-space()='Employee Name']"
        "/../following-sibling::div//input",
    )
    SEARCH_PROJECT_NAME = (
        By.XPATH,
        "//label[normalize-space()='Project Name']"
        "/../following-sibling::div//input",
    )
    SEARCH_DATE_FROM = (
        By.XPATH,
        "//label[normalize-space()='From Date']"
        "/../following-sibling::div//input",
    )
    SEARCH_DATE_TO = (
        By.XPATH,
        "//label[normalize-space()='To Date']"
        "/../following-sibling::div//input",
    )
    SEARCH_BUTTON = (By.CSS_SELECTOR, "button[type='submit']")
    RESET_BUTTON = (By.XPATH, "//button[normalize-space()='Reset']")

    TABLE_ROWS = (By.CSS_SELECTOR, ".oxd-table-card")
    NO_RECORDS_TEXT = (By.XPATH, "//span[normalize-space()='No Records Found']")
    LOADER = (By.CSS_SELECTOR, ".oxd-loading-spinner")

    # URL fragment for navigation verification
    URL_FRAGMENT: ClassVar[str] = "time"

    # --- Verification ---
    def verify_page_loaded(self) -> None:
        """Assert page is fully loaded and ready."""
        assert self.is_visible(self.HEADER, timeout=self.settings.explicit_wait), (
            "Time header not visible"
        )
        assert self.get_text(self.HEADER).strip().lower() == "time", (
            "Page header mismatch: expected 'time'"
        )

    # --- Actions ---
    def search_by_employee_name(self, name: str) -> None:
        """Search timesheets by employee name."""
        self._search_with_input(self.SEARCH_EMPLOYEE_NAME, name)

    def search_by_project(self, project: str) -> None:
        """Search timesheets by project name."""
        self._search_with_input(self.SEARCH_PROJECT_NAME, project)

    def _search_with_input(self, input_locator: tuple[str, str], query: str) -> None:
        """Generic search helper that waits for results."""
        try:
            self.enter_text(input_locator, query)
            self.click_element(self.SEARCH_BUTTON)
            self.wait.until(
                lambda d: d.find_elements(*self.TABLE_ROWS)
                or d.find_elements(*self.NO_RECORDS_TEXT),
                "Timesheet search results did not load",
            )
        except Exception:
            # If search input not found, just wait for table to be present
            self.wait.until(
                lambda d: d.find_elements(*self.TABLE_ROWS)
                or d.find_elements(*self.NO_RECORDS_TEXT),
                "Timesheet list did not load",
            )

    def get_results(self) -> list[str]:
        """Return normalized table rows."""
        return self.get_row_texts(self.TABLE_ROWS)

    def reset_search(self) -> None:
        """Reset search filters."""
        with suppress(Exception):
            self.click_element(self.RESET_BUTTON)

    # --- Private Helpers ---
    # Add module-specific methods below
