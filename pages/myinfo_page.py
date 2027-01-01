"""Page object for the My Info (Personal Details) module."""

from __future__ import annotations

from typing import ClassVar

from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class MyInfoPage(BasePage):
    """Page object for My Info - Personal Details."""

    # --- Locators ---
    HEADER = (By.CSS_SELECTOR, "h6.oxd-topbar-header-breadcrumb-module")

    # Personal Details form fields
    FIRST_NAME = (By.NAME, "firstName")
    MIDDLE_NAME = (By.NAME, "middleName")
    LAST_NAME = (By.NAME, "lastName")
    EMPLOYEE_ID = (
        By.XPATH,
        "//label[normalize-space()='Employee Id']"
        "/../following-sibling::div/input",
    )
    NATIONALITY = (
        By.XPATH,
        "//label[normalize-space()='Nationality']"
        "/../following-sibling::div//div[contains(@class,'oxd-select-text')]",
    )
    MARITAL_STATUS = (
        By.XPATH,
        "//label[normalize-space()='Marital Status']"
        "/../following-sibling::div//div[contains(@class,'oxd-select-text')]",
    )
    DATE_OF_BIRTH = (
        By.XPATH,
        "//label[normalize-space()='Date of Birth']"
        "/../following-sibling::div//input",
    )
    GENDER_MALE = (By.XPATH, "//label[normalize-space()='Male']/..//input[@type='radio']")
    GENDER_FEMALE = (
        By.XPATH, "//label[normalize-space()='Female']/..//input[@type='radio']"
    )
    SAVE_BUTTON = (By.CSS_SELECTOR, "button[type='submit']")

    # Tabs
    PERSONAL_DETAILS_TAB = (By.XPATH, "//a[normalize-space()='Personal Details']")
    CONTACT_DETAILS_TAB = (By.XPATH, "//a[normalize-space()='Contact Details']")
    EMERGENCY_CONTACTS_TAB = (By.XPATH, "//a[normalize-space()='Emergency Contacts']")
    DEPENDENTS_TAB = (By.XPATH, "//a[normalize-space()='Dependents']")
    IMMIGRATION_TAB = (By.XPATH, "//a[normalize-space()='Immigration']")
    JOB_TAB = (By.XPATH, "//a[normalize-space()='Job']")
    SALARY_TAB = (By.XPATH, "//a[normalize-space()='Salary']")
    QUALIFICATIONS_TAB = (By.XPATH, "//a[normalize-space()='Qualifications']")
    MEMBERSHIPS_TAB = (By.XPATH, "//a[normalize-space()='Memberships']")

    # URL fragment for navigation verification (My Info is under PIM)
    URL_FRAGMENT: ClassVar[str] = "pim"

    # --- Verification ---
    def verify_page_loaded(self) -> None:
        """Assert page is fully loaded and ready."""
        assert self.is_visible(self.HEADER, timeout=self.settings.explicit_wait), (
            "My Info header not visible"
        )
        # My Info page shows "PIM" as header since it's under PIM module
        assert self.get_text(self.HEADER).strip().lower() == "pim", (
            "Page header mismatch: expected 'pim'"
        )

    # --- Actions ---
    def get_personal_details(self) -> dict[str, str]:
        """Get current personal details from form."""
        return {
            "first_name": self.get_attribute(self.FIRST_NAME, "value") or "",
            "middle_name": self.get_attribute(self.MIDDLE_NAME, "value") or "",
            "last_name": self.get_attribute(self.LAST_NAME, "value") or "",
            "employee_id": self.get_attribute(self.EMPLOYEE_ID, "value") or "",
        }

    def update_personal_details(
        self,
        first_name: str | None = None,
        middle_name: str | None = None,
        last_name: str | None = None,
    ) -> None:
        """Update personal details fields."""
        if first_name is not None:
            self.enter_text(self.FIRST_NAME, first_name)
        if middle_name is not None:
            self.enter_text(self.MIDDLE_NAME, middle_name)
        if last_name is not None:
            self.enter_text(self.LAST_NAME, last_name)
        self.click_element(self.SAVE_BUTTON)
        # Wait for success toast
        self.wait.until(
            lambda d: d.find_elements(*self.TOAST_MESSAGE)
            if hasattr(self, "TOAST_MESSAGE")
            else True,
            "Save confirmation not visible",
        )

    def navigate_to_tab(self, tab_name: str) -> None:
        """Navigate to a specific tab in My Info."""
        tab_map = {
            "personal details": self.PERSONAL_DETAILS_TAB,
            "contact details": self.CONTACT_DETAILS_TAB,
            "emergency contacts": self.EMERGENCY_CONTACTS_TAB,
            "dependents": self.DEPENDENTS_TAB,
            "immigration": self.IMMIGRATION_TAB,
            "job": self.JOB_TAB,
            "salary": self.SALARY_TAB,
            "qualifications": self.QUALIFICATIONS_TAB,
            "memberships": self.MEMBERSHIPS_TAB,
        }
        locator = tab_map.get(tab_name.lower())
        if locator:
            self.click_element(locator)
            self.wait.until(
                lambda d: self.is_visible(self.HEADER),
                f"Tab '{tab_name}' did not load",
            )

    # --- Private Helpers ---
    # Add module-specific methods below
