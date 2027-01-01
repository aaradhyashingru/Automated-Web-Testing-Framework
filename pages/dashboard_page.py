"""Page object for the authenticated dashboard shell and sidebar."""

from __future__ import annotations

from typing import ClassVar

from selenium.webdriver.common.by import By

from pages.base_page import BasePage
from utilities.waits import xpath_literal


class DashboardPage(BasePage):
    HEADER_MODULE = (By.CSS_SELECTOR, "h6.oxd-topbar-header-breadcrumb-module")
    USER_DROPDOWN = (By.CSS_SELECTOR, ".oxd-userdropdown-tab")
    LOGOUT_LINK = (By.XPATH, "//a[text()='Logout']")
    MENU_ITEMS = (By.CSS_SELECTOR, ".oxd-main-menu-item")
    MODULE_URL_FRAGMENTS: ClassVar[dict[str, str]] = {
        "dashboard": "dashboard",
        "admin": "admin",
        "pim": "pim",
        "my info": "pim",
        "leave": "leave",
        "time": "time",
        "recruitment": "recruitment",
        "performance": "performance",
        "directory": "directory",
    }

    def verify_login_success(self) -> None:
        assert self.is_visible(self.HEADER_MODULE, timeout=self.settings.explicit_wait), (
            "Dashboard header is not visible, login might have failed"
        )
        assert self.get_text(self.HEADER_MODULE).strip().lower() == "dashboard", (
            "Page header does not match 'Dashboard'"
        )

    def get_module_header(self) -> str:
        return self.get_text(self.HEADER_MODULE)

    def get_menu_items(self) -> list[str]:
        self.wait.until(lambda d: len(d.find_elements(*self.MENU_ITEMS)) > 0)
        return [element.text.strip() for element in self.find_all(self.MENU_ITEMS) if element.text.strip()]

    def navigate_to(self, module_name: str) -> None:
        locator = (By.XPATH, f"//span[normalize-space()={xpath_literal(module_name)}]")
        self.click_element(locator)
        fragment = self.MODULE_URL_FRAGMENTS.get(module_name.strip().lower(), module_name.strip().lower())
        self.wait.until(
            lambda d: fragment in d.current_url.lower(),
            f"Navigation to '{module_name}' did not reach a URL containing '{fragment}'",
        )

    def logout(self) -> None:
        self.click_element(self.USER_DROPDOWN)
        self.click_element(self.LOGOUT_LINK)
