import os
import allure
import pytest
from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from testdata.create_testdata import create_login_testdata
from utilities.config_reader import ConfigReader
from utilities.excel_reader import ExcelReader

EXCEL_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "testdata", "login.xlsx")


def get_login_data():
    """
    Returns a list of tuples containing test data for parameterization.
    Auto-generates the Excel test data file if it does not exist yet.
    """
    if not os.path.exists(EXCEL_PATH):
        create_login_testdata()
    data = ExcelReader.get_data(EXCEL_PATH, "LoginData")
    return [(d["Username"], d["Password"], d["Expected Result"]) for d in data if "Username" in d]


_LOGIN_DATA = get_login_data()


@allure.feature("Authentication")
class TestLogin:

    @pytest.mark.smoke
    @allure.story("Valid Login and Logout")
    def test_valid_login_smoke(self, setup):
        driver = setup
        config = ConfigReader.read_config()
        login_page = LoginPage(driver)
        dashboard_page = DashboardPage(driver)

        login_page.login(config["default_user"], config["default_password"])
        dashboard_page.verify_login_success()
        dashboard_page.logout()
        login_page.verify_login_page()

    @pytest.mark.datadriven
    @allure.story("Data-Driven Login")
    @pytest.mark.parametrize(
        "case_index",
        range(len(_LOGIN_DATA)),
        ids=[f"case_{idx + 1}_{row[2]}" for idx, row in enumerate(_LOGIN_DATA)],
    )
    def test_login_data_driven(self, setup, case_index):
        username, password, expected_result = _LOGIN_DATA[case_index]

        if expected_result is None or str(expected_result).strip() == "":
            pytest.skip("Missing expected result in excel row")

        username = str(username) if username is not None else ""
        password = str(password) if password is not None else ""

        driver = setup
        login_page = LoginPage(driver)
        login_page.login(username, password)

        if str(expected_result).strip().lower() == "pass":
            dashboard_page = DashboardPage(driver)
            dashboard_page.verify_login_success()
            dashboard_page.logout()
            login_page.verify_login_page()
        else:
            error_message = login_page.get_error_message()
            assert error_message != "", "Expected an error or validation message, but none was displayed."
