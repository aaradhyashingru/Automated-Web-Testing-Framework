import pytest
import os
import allure
from pages.login_page import LoginPage
from pages.inventory_page import InventoryPage
from testdata.create_testdata import create_login_testdata
from utilities.config_reader import ConfigReader
from utilities.excel_reader import ExcelReader

# Dynamically find the Excel file path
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

@allure.feature("Login Functionality")
class TestLogin:
    
    @pytest.mark.smoke
    @allure.story("Valid Login")
    def test_valid_login_smoke(self, setup):
        # This test ensures we have at least one basic smoke test without data-driven dependencies
        driver = setup
        config = ConfigReader.read_config()
        login_page = LoginPage(driver)
        inventory_page = InventoryPage(driver)

        login_page.login(config["default_user"], config["default_password"])
        inventory_page.verify_login_success()
        inventory_page.logout()
        assert login_page.is_element_visible(login_page.LOGIN_BUTTON), "Login button not visible after logout"

    @pytest.mark.datadriven
    @allure.story("Data-Driven Login")
    @pytest.mark.parametrize(
        "case_index",
        range(len(get_login_data())),
        ids=[f"case_{idx + 1}_{row[2]}" for idx, row in enumerate(get_login_data())],
    )
    def test_login_data_driven(self, setup, case_index):
        username, password, expected_result = get_login_data()[case_index]

        # Skip only if the row has no expected result (completely missing test expectation)
        if expected_result is None or str(expected_result).strip() == "":
            pytest.skip("Missing expected result in excel row")

        username = str(username) if username is not None else ""
        password = str(password) if password is not None else ""

        driver = setup
        login_page = LoginPage(driver)

        login_page.login(username, password)

        if str(expected_result).strip().lower() == "pass":
            inventory_page = InventoryPage(driver)
            inventory_page.verify_login_success()
            inventory_page.logout()
        else:
            # Check for error message
            error_message = login_page.get_error_message()
            assert error_message != "", "Expected an error message but none was displayed."
