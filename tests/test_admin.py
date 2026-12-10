import allure
import pytest
from pages.admin_page import AdminPage
from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from utilities.config_reader import ConfigReader


@allure.feature("Admin & System Users")
class TestAdmin:

    @pytest.fixture(autouse=True)
    def class_setup(self, setup):
        self.driver = setup
        self.config = ConfigReader.read_config()
        self.login_page = LoginPage(self.driver)
        self.dashboard_page = DashboardPage(self.driver)
        self.admin_page = AdminPage(self.driver)

        self.login_page.login(self.config["default_user"], self.config["default_password"])
        self.dashboard_page.verify_login_success()
        self.dashboard_page.navigate_to("Admin")

    @pytest.mark.regression
    @allure.story("Search System User")
    def test_search_system_user(self):
        target_user = self.config["default_user"]
        self.admin_page.search_user(target_user)
        rows = self.admin_page.get_user_rows()
        assert any(target_user in row for row in rows), f"User '{target_user}' not found in Admin table: {rows}"
