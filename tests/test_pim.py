import allure
import pytest
from faker import Faker
from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from pages.pim_page import PimPage
from utilities.config_reader import ConfigReader


@allure.feature("Employee Management (PIM)")
class TestPIM:

    @pytest.fixture(autouse=True)
    def class_setup(self, setup):
        self.driver = setup
        self.login_page = LoginPage(self.driver)
        self.dashboard_page = DashboardPage(self.driver)
        self.pim_page = PimPage(self.driver)
        self.faker = Faker()

        config = ConfigReader.read_config()
        self.login_page.login(config["default_user"], config["default_password"])
        self.dashboard_page.verify_login_success()
        self.dashboard_page.navigate_to("PIM")

    @pytest.mark.smoke
    @pytest.mark.regression
    @allure.story("Add, Search, and Delete Employee")
    def test_add_search_delete_employee(self):
        first_name = f"Auto{self.faker.first_name()}"
        last_name = f"Test{self.faker.last_name()}"

        self.pim_page.add_employee(first_name, last_name)
        self.pim_page.search_employee_by_name(first_name)

        rows = self.pim_page.get_employee_rows()
        assert any(first_name in row for row in rows), f"Created employee '{first_name}' not found in {rows}"

        self.pim_page.delete_first_employee()

    @pytest.mark.regression
    @allure.story("Search Nonexistent Employee")
    def test_search_nonexistent_employee(self):
        self.pim_page.search_employee_by_name("NoSuchEmployeeXYZ98765")
        assert self.pim_page.get_employee_rows() == [], "Expected no records for nonexistent employee"
