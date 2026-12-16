"""Page object for the Admin / System Users module."""

from __future__ import annotations

from selenium.webdriver.common.by import By

from pages.base_page import BasePage


class AdminPage(BasePage):
    SYSTEM_USERS_HEADER = (By.XPATH, "//h5[text()='System Users']")
    USERNAME_INPUT = (By.XPATH, "//label[text()='Username']/../following-sibling::div/input")
    SEARCH_BUTTON = (By.CSS_SELECTOR, "button[type='submit']")
    RESET_BUTTON = (By.XPATH, "//button[normalize-space()='Reset']")
    TABLE_ROWS = (By.CSS_SELECTOR, ".oxd-table-card")
    NO_RECORDS_TEXT = (By.XPATH, "//span[text()='No Records Found']")

    def verify_admin_page(self) -> None:
        assert self.is_visible(self.SYSTEM_USERS_HEADER), "System Users header is not visible on Admin page"

    def search_user(self, username: str) -> None:
        self.verify_admin_page()
        self.search_and_wait_for_results(
            self.USERNAME_INPUT, self.SEARCH_BUTTON, username, self.TABLE_ROWS, self.NO_RECORDS_TEXT
        )

    def get_user_rows(self) -> list[str]:
        return self.get_row_texts(self.TABLE_ROWS)

    def reset_search(self) -> None:
        self.click_element(self.RESET_BUTTON)
