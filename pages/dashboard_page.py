from selenium.webdriver.common.by import By
from pages.base_page import BasePage


class DashboardPage(BasePage):
    # Locators
    HEADER_MODULE = (By.CSS_SELECTOR, "h6.oxd-topbar-header-breadcrumb-module")
    USER_DROPDOWN = (By.CSS_SELECTOR, ".oxd-userdropdown-tab")
    LOGOUT_LINK = (By.XPATH, "//a[text()='Logout']")
    MENU_ITEMS = (By.CSS_SELECTOR, ".oxd-main-menu-item")

    def __init__(self, driver):
        super().__init__(driver)

    def verify_login_success(self):
        assert self.is_element_visible(self.HEADER_MODULE), "Dashboard header is not visible, login might have failed"
        assert self.get_text(self.HEADER_MODULE).lower() == "dashboard", "Page header does not match 'Dashboard'"

    def get_module_header(self):
        return self.get_text(self.HEADER_MODULE)

    def get_menu_items(self):
        self.wait.until(lambda d: len(self.get_elements(self.MENU_ITEMS)) > 0)
        return [elem.text.strip() for elem in self.get_elements(self.MENU_ITEMS)]

    def navigate_to(self, module_name):
        locator = (By.XPATH, f"//span[text()='{module_name}']")
        self.click_element(locator)

    def logout(self):
        self.click_element(self.USER_DROPDOWN)
        self.click_element(self.LOGOUT_LINK)
