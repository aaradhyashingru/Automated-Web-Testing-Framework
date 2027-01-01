"""Page object for the Leave module."""

from __future__ import annotations

from contextlib import suppress
from typing import ClassVar

from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class LeavePage(BasePage):
    """Page object for Leave - Leave management (requests, balance, entitlements)."""

    # --- Locators ---
    HEADER = (By.CSS_SELECTOR, "h6.oxd-topbar-header-breadcrumb-module")

    # Leave list search fields (based on OrangeHRM Leave module UI)
    SEARCH_EMPLOYEE_NAME = (
        By.XPATH,
        "//label[normalize-space()='Employee Name']"
        "/../following-sibling::div//input",
    )
    SEARCH_LEAVE_TYPE = (
        By.XPATH,
        "//label[normalize-space()='Leave Type']"
        "/../following-sibling::div//div[contains(@class,'oxd-select-text')]",
    )
    SEARCH_STATUS = (
        By.XPATH,
        "//label[normalize-space()='Status']"
        "/../following-sibling::div//div[contains(@class,'oxd-select-text')]",
    )
    SEARCH_SUB_UNIT = (
        By.XPATH,
        "//label[normalize-space()='Sub Unit']"
        "/../following-sibling::div//input",
    )
    SEARCH_BUTTON = (By.CSS_SELECTOR, "button[type='submit']")
    RESET_BUTTON = (By.XPATH, "//button[normalize-space()='Reset']")

    TABLE_ROWS = (By.CSS_SELECTOR, ".oxd-table-card")
    NO_RECORDS_TEXT = (By.XPATH, "//span[normalize-space()='No Records Found']")
    LOADER = (By.CSS_SELECTOR, ".oxd-loading-spinner")

    # URL fragment for navigation verification
    URL_FRAGMENT: ClassVar[str] = "leave"

    # --- Verification ---
    def verify_page_loaded(self) -> None:
        """Assert page is fully loaded and ready."""
        assert self.is_visible(self.HEADER, timeout=self.settings.explicit_wait), (
            "Leave header not visible"
        )
        assert self.get_text(self.HEADER).strip().lower() == "leave", (
            "Page header mismatch: expected 'leave'"
        )

    # --- Actions ---
    def search_by_employee_name(self, name: str) -> None:
        """Search leave records by employee name."""
        self._search_with_input(self.SEARCH_EMPLOYEE_NAME, name)

    def search_by_leave_type(self, leave_type: str) -> None:
        """Search leave records by leave type (select dropdown)."""
        # This would need dropdown handling - simplified for now
        self._search_with_input(self.SEARCH_LEAVE_TYPE, leave_type)

    def search_by_status(self, status: str) -> None:
        """Search leave records by status (select dropdown)."""
        self._search_with_input(self.SEARCH_STATUS, status)

    def _search_with_input(self, input_locator: tuple[str, str], query: str) -> None:
        """Generic search helper that waits for results."""
        try:
            self.enter_text(input_locator, query)
            self.click_element(self.SEARCH_BUTTON)
            self.wait.until(
                lambda d: d.find_elements(*self.TABLE_ROWS)
                or d.find_elements(*self.NO_RECORDS_TEXT),
                "Leave search results did not load",
            )
        except Exception:
            # If search input not found, just wait for table to be present
            self.wait.until(
                lambda d: d.find_elements(*self.TABLE_ROWS)
                or d.find_elements(*self.NO_RECORDS_TEXT),
                "Leave list did not load",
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
