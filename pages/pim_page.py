"""Page object for the PIM (employee management) module."""

from __future__ import annotations

from contextlib import suppress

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

    # --- Additional locators for employee lifecycle ---
    # Edit/View icons in table - more flexible locators
    EDIT_ICON = (By.XPATH, ".//i[contains(@class, 'bi-pencil')]")
    VIEW_ICON = (By.XPATH, ".//i[contains(@class, 'bi-eye')]")

    # Tab navigation in employee detail page - more flexible
    JOB_TAB = (By.XPATH, "//a[contains(normalize-space(), 'Job')]")
    SALARY_TAB = (By.XPATH, "//a[contains(normalize-space(), 'Salary')]")
    QUALIFICATIONS_TAB = (By.XPATH, "//a[contains(normalize-space(), 'Qualifications')]")
    MEMBERSHIPS_TAB = (By.XPATH, "//a[contains(normalize-space(), 'Memberships')]")

    # Termination
    TERMINATE_BUTTON = (
        By.XPATH,
        "//button[contains(normalize-space(), 'Terminate Employment')]",
    )
    TERMINATION_DATE_INPUT = (
        By.XPATH,
        "//label[contains(normalize-space(), 'Termination Date')]"
        "/../following-sibling::div//input",
    )
    CONFIRM_TERMINATE_BUTTON = (By.CSS_SELECTOR, "button.oxd-button--label-danger")

    # Job details fields
    JOB_TITLE_DROPDOWN = (
        By.XPATH,
        "//label[contains(normalize-space(), 'Job Title')]"
        "/../following-sibling::div//div[contains(@class,'oxd-select-text')]",
    )
    EMPLOYMENT_STATUS_DROPDOWN = (
        By.XPATH,
        "//label[contains(normalize-space(), 'Employment Status')]"
        "/../following-sibling::div//div[contains(@class,'oxd-select-text')]",
    )
    JOINED_DATE_INPUT = (
        By.XPATH,
        "//label[contains(normalize-space(), 'Joined Date')]"
        "/../following-sibling::div//input",
    )

    # Salary components
    SALARY_COMPONENT_TABLE = (By.CSS_SELECTOR, ".oxd-table-card")
    SALARY_COMPONENT_ROWS = (By.CSS_SELECTOR, ".oxd-table-row")

    # Employee name in table row (for clicking to view)
    EMPLOYEE_NAME_IN_ROW = (By.XPATH, ".//div[2]//a")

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
        self.find_all(self.TABLE_ROWS)
        for row in self.find_all(self.TABLE_ROWS):
            cells = [cell.text.strip() for cell in row.find_elements(*self.TABLE_CELLS)]
            if employee_id in cells:
                self._delete_row(row)
                return True
        return False

    # --- Employee Lifecycle Methods ---

    def edit_employee(
        self,
        employee_id: str,
        first_name: str | None = None,
        last_name: str | None = None,
        middle_name: str | None = None,
        employee_id_new: str | None = None,
    ) -> None:
        """Edit an existing employee by ID. Only provided fields are updated."""
        self.search_employee_by_id(employee_id)
        # Click edit icon for the matching row
        for row in self.find_all(self.TABLE_ROWS):
            cells = [cell.text.strip() for cell in row.find_elements(*self.TABLE_CELLS)]
            if employee_id in cells:
                edit_icon = row.find_element(*self.EDIT_ICON)
                self._scroll_into_view(edit_icon)
                edit_icon.click()
                break
        else:
            raise ValueError(f"Employee with ID {employee_id} not found")

        self.wait_for_loader()

        if first_name is not None:
            self.enter_text(self.FIRST_NAME_INPUT, first_name)
        if middle_name is not None:
            self.enter_text(self.MIDDLE_NAME_INPUT, middle_name)
        if last_name is not None:
            self.enter_text(self.LAST_NAME_INPUT, last_name)
        if employee_id_new is not None:
            self.enter_text(self.EMPLOYEE_ID_INPUT, employee_id_new)

        self.click_element(self.SAVE_BUTTON)
        wait = self.settings.explicit_wait
        assert self.is_visible(self.TOAST_MESSAGE, timeout=wait), "Save confirmation toast not visible"
        assert self.is_visible(self.PERSONAL_DETAILS_HEADER, timeout=wait), "Personal Details page did not load"

    def view_employee_details(self, employee_id: str) -> dict[str, str]:
        """View employee details by navigating to their profile page."""
        self.search_employee_by_id(employee_id)
        # Click view icon or name link for the matching row
        for row in self.find_all(self.TABLE_ROWS):
            cells = [cell.text.strip() for cell in row.find_elements(*self.TABLE_CELLS)]
            if employee_id in cells:
                # Try view icon first, fallback to name link
                try:
                    view_icon = row.find_element(*self.VIEW_ICON)
                    self._scroll_into_view(view_icon)
                    view_icon.click()
                except Exception:
                    # Fallback: click the name link (usually in 2nd column)
                    name_link = row.find_element(By.XPATH, ".//div[2]/div/a")
                    self._scroll_into_view(name_link)
                    name_link.click()
                break
        else:
            raise ValueError(f"Employee with ID {employee_id} not found")

        self.wait_for_loader()

        # Extract details from personal details page
        details = {}
        try:
            details["first_name"] = self.get_attribute(self.FIRST_NAME_INPUT, "value") or ""
        except Exception:
            details["first_name"] = ""
        try:
            details["middle_name"] = self.get_attribute(self.MIDDLE_NAME_INPUT, "value") or ""
        except Exception:
            details["middle_name"] = ""
        try:
            details["last_name"] = self.get_attribute(self.LAST_NAME_INPUT, "value") or ""
        except Exception:
            details["last_name"] = ""
        try:
            details["employee_id"] = self.get_attribute(self.EMPLOYEE_ID_INPUT, "value") or ""
        except Exception:
            details["employee_id"] = ""

        return details

    def terminate_employment(self, employee_id: str, termination_date: str | None = None) -> None:
        """Terminate employee employment. Destructive operation."""
        self.search_employee_by_id(employee_id)
        # Navigate to Job tab
        self.click_element(self.JOB_TAB)
        self.wait_for_loader()

        # Click terminate button
        self.click_element(self.TERMINATE_BUTTON)
        self.wait_for_loader()

        # Enter termination date (default to today if not provided)
        if termination_date is None:
            from datetime import date
            termination_date = date.today().isoformat()
        self.enter_text(self.TERMINATION_DATE_INPUT, termination_date)

        # Confirm termination
        self.click_element(self.CONFIRM_TERMINATE_BUTTON)

        wait = self.settings.explicit_wait
        assert self.is_visible(self.TOAST_MESSAGE, timeout=wait), "Termination confirmation toast not visible"

    def job_details(self, employee_id: str) -> dict[str, str]:
        """Get job details: job title, employment status, joined date, etc."""
        self.search_employee_by_id(employee_id)
        self.click_element(self.JOB_TAB)
        self.wait_for_loader()

        details = {}
        # Job Title (dropdown - read selected value)
        try:
            job_title_element = self.driver.find_element(*self.JOB_TITLE_DROPDOWN)
            details["job_title"] = job_title_element.text.strip()
        except Exception:
            details["job_title"] = ""

        # Employment Status (dropdown)
        try:
            status_element = self.driver.find_element(*self.EMPLOYMENT_STATUS_DROPDOWN)
            details["employment_status"] = status_element.text.strip()
        except Exception:
            details["employment_status"] = ""

        # Joined Date
        try:
            details["joined_date"] = self.get_attribute(self.JOINED_DATE_INPUT, "value") or ""
        except Exception:
            details["joined_date"] = ""

        return details

    def salary_components(self, employee_id: str) -> list[dict[str, str]]:
        """Get salary components for an employee."""
        self.search_employee_by_id(employee_id)
        self.click_element(self.SALARY_TAB)
        self.wait_for_loader()

        components = []
        with suppress(Exception):
            rows = self.driver.find_elements(*self.SALARY_COMPONENT_ROWS)
            for row in rows:
                cells = row.find_elements(By.CSS_SELECTOR, ".oxd-table-cell")
                if len(cells) >= 3:
                    components.append({
                        "component": cells[0].text.strip(),
                        "pay_grade": cells[1].text.strip() if len(cells) > 1 else "",
                        "currency": cells[2].text.strip() if len(cells) > 2 else "",
                        "amount": cells[3].text.strip() if len(cells) > 3 else "",
                    })

        return components
