"""Page object for the PIM (employee management) module."""

from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement

from pages.base_page import BasePage
from utilities.waits import wait_invisible


class PimPage(BasePage):
    ADD_EMPLOYEE_TAB = (By.CSS_SELECTOR, "a.oxd-topbar-body-nav-tab-item[href*='addEmployee']")
    ADD_EMPLOYEE_FALLBACK = (By.XPATH, "//a[normalize-space()='Add Employee']")
    EMPLOYEE_LIST_TAB = (By.XPATH, "//a[normalize-space()='Employee List']")
    FIRST_NAME_INPUT = (By.NAME, "firstName")
    MIDDLE_NAME_INPUT = (By.NAME, "middleName")
    LAST_NAME_INPUT = (By.NAME, "lastName")
    EMPLOYEE_ID_INPUT = (By.XPATH, "//label[normalize-space()='Employee Id']/../following-sibling::div/input")
    SAVE_BUTTON = (By.CSS_SELECTOR, "button[type='submit']")
    SEARCH_BUTTON = (By.CSS_SELECTOR, "button[type='submit']")
    TOAST_MESSAGE = (By.CSS_SELECTOR, ".oxd-toast-content")
    PERSONAL_DETAILS_HEADER = (By.CSS_SELECTOR, "h6.orangehrm-main-title")
    EMPLOYEE_INFO_HEADER = (By.CSS_SELECTOR, "div.oxd-table-filter-header-title h5")
    SEARCH_NAME_INPUT = (By.XPATH, "//label[normalize-space()='Employee Name']/../following-sibling::div//input")
    TABLE_ROWS = (By.CSS_SELECTOR, ".oxd-table-card")
    TABLE_CELLS = (By.CSS_SELECTOR, ".oxd-table-cell")
    NO_RECORDS_TEXT = (By.XPATH, "//span[normalize-space()='No Records Found']")
    FORM_LOADER = (By.CSS_SELECTOR, ".oxd-form-loader")
    TABLE_LOADER = (By.CSS_SELECTOR, ".oxd-loading-spinner")
    DELETE_ICON = (By.CSS_SELECTOR, "i.bi-trash")
    CONFIRM_DELETE_BUTTON = (By.CSS_SELECTOR, "button.oxd-button--label-danger")

    def wait_for_loader(self) -> None:
        assert wait_invisible(self.driver, self.FORM_LOADER, self.settings.explicit_wait), (
            "Form loader never disappeared"
        )

    def go_to_add_employee(self) -> None:
        locator = self.ADD_EMPLOYEE_TAB if self.exists(self.ADD_EMPLOYEE_TAB) else self.ADD_EMPLOYEE_FALLBACK
        self.click_element(locator)
        self.wait_for_loader()

    def go_to_employee_list(self) -> None:
        self.click_element(self.EMPLOYEE_LIST_TAB)
        assert self.is_visible(self.EMPLOYEE_INFO_HEADER, timeout=self.settings.explicit_wait), (
            "Employee Information header not visible"
        )
        self.wait.until(
            lambda d: d.find_elements(*self.TABLE_ROWS) or d.find_elements(*self.NO_RECORDS_TEXT),
            "Employee list did not finish loading",
        )

    def add_employee(
        self, first_name: str, last_name: str, middle_name: str = "", employee_id: str | None = None
    ) -> None:
        self.go_to_add_employee()
        self.enter_text(self.FIRST_NAME_INPUT, first_name)
        if middle_name:
            self.enter_text(self.MIDDLE_NAME_INPUT, middle_name)
        self.enter_text(self.LAST_NAME_INPUT, last_name)
        if employee_id:
            # Override the shared demo's auto-generated id, which collides across sessions.
            self.enter_text(self.EMPLOYEE_ID_INPUT, employee_id)
        self.click_element(self.SAVE_BUTTON)
        wait = self.settings.explicit_wait
        assert self.is_visible(self.TOAST_MESSAGE, timeout=wait), "Save confirmation toast not visible"
        assert self.is_visible(self.PERSONAL_DETAILS_HEADER, timeout=wait), "Personal Details page did not load"

    def search_employee_by_id(self, employee_id: str) -> None:
        self.go_to_employee_list()
        self.search_and_wait_for_results(
            self.EMPLOYEE_ID_INPUT,
            self.SEARCH_BUTTON,
            employee_id,
            self.TABLE_ROWS,
            self.NO_RECORDS_TEXT,
            loader_locator=self.TABLE_LOADER,
        )

    def search_employee_by_name(self, name: str) -> None:
        self.go_to_employee_list()
        self.search_and_wait_for_results(
            self.SEARCH_NAME_INPUT,
            self.SEARCH_BUTTON,
            name,
            self.TABLE_ROWS,
            self.NO_RECORDS_TEXT,
            loader_locator=self.TABLE_LOADER,
        )

    def get_employee_rows(self) -> list[str]:
        return self.get_row_texts(self.TABLE_ROWS)

    def _delete_row(self, row: WebElement) -> None:
        trash = row.find_element(*self.DELETE_ICON)
        self._scroll_into_view(trash)
        trash.click()
        self.click_element(self.CONFIRM_DELETE_BUTTON)
        assert self.is_visible(self.TOAST_MESSAGE, timeout=self.settings.explicit_wait), (
            "Delete confirmation toast not visible"
        )

    def delete_first_employee(self) -> None:
        rows = self.find_all(self.TABLE_ROWS)
        assert rows, "No employee row found to delete"
        self._delete_row(rows[0])

    def delete_employee_by_id(self, employee_id: str) -> bool:
        """Delete the employee whose Id cell exactly matches ``employee_id``."""
        self.search_employee_by_id(employee_id)
        for row in self.find_all(self.TABLE_ROWS):
            cells = [cell.text.strip() for cell in row.find_elements(*self.TABLE_CELLS)]
            if employee_id in cells:
                self._delete_row(row)
                return True
        return False
