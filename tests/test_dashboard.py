import allure
import pytest
from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from utilities.config_reader import ConfigReader


@allure.feature("Dashboard & Navigation")
class TestDashboard:

    @pytest.fixture(autouse=True)
    def class_setup(self, setup):
        self.driver = setup
        self.login_page = LoginPage(self.driver)
        self.dashboard_page = DashboardPage(self.driver)

        config = ConfigReader.read_config()
        self.login_page.login(config["default_user"], config["default_password"])
        self.dashboard_page.verify_login_success()

    @pytest.mark.smoke
    @pytest.mark.regression
    @allure.story("Verify Core Navigation Modules")
    def test_dashboard_navigation_menu(self):
        menu_items = self.dashboard_page.get_menu_items()
        for expected_module in ("Admin", "PIM", "Leave", "Time", "My Info", "Dashboard"):
            assert expected_module in menu_items, f"'{expected_module}' missing from sidebar menu: {menu_items}"

    @pytest.mark.regression
    @allure.story("Navigate to My Info Module")
    def test_navigate_to_my_info(self):
        self.dashboard_page.navigate_to("My Info")
        assert self.dashboard_page.get_module_header().lower() == "pim", "My Info did not open Personal Details view"
