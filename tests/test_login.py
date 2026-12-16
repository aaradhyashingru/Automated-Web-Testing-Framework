"""Authentication tests (read-only)."""

from __future__ import annotations

from pathlib import Path

import allure
import pytest

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from testdata.create_testdata import create_login_testdata
from utilities.excel_reader import ExcelReader
from utilities.settings import Settings

EXCEL_PATH = Path(__file__).resolve().parent.parent / "testdata" / "login.xlsx"
COLUMNS = ("Username", "Password", "Expected Result")


def load_login_rows() -> list[tuple[str, str, str]]:
    """Load Excel-driven cases, generating them when credentials are available."""
    try:
        if not EXCEL_PATH.exists():
            create_login_testdata()
        rows = ExcelReader.get_data(str(EXCEL_PATH), "LoginData")
    except Exception:  # configuration/IO problems surface as a clear skip later
        return []
    return [
        (str(row.get("Username") or ""), str(row.get("Password") or ""), str(row.get("Expected Result") or ""))
        for row in rows
        if row.get("Username") is not None or row.get("Password") is not None
    ]


LOGIN_ROWS = load_login_rows()


@allure.feature("Authentication")
class TestLogin:
    @pytest.mark.smoke
    @allure.story("Valid Login and Logout")
    @allure.severity(allure.severity_level.BLOCKER)
    def test_valid_login_smoke(self, setup, settings: Settings) -> None:
        login_page = LoginPage(setup)
        dashboard_page = DashboardPage(setup)

        login_page.login(settings.default_user, settings.default_password)
        dashboard_page.verify_login_success()
        dashboard_page.logout()
        login_page.verify_login_page()

    @pytest.mark.datadriven
    @pytest.mark.regression
    @allure.story("Data-Driven Login")
    @pytest.mark.parametrize(
        "case_index",
        range(len(LOGIN_ROWS)),
        ids=[f"case_{idx + 1}_{row[2] or 'unknown'}" for idx, row in enumerate(LOGIN_ROWS)],
    )
    def test_login_data_driven(self, setup, settings: Settings, case_index: int) -> None:
        if not LOGIN_ROWS:
            pytest.skip("No login test data available; configure TEST_USERNAME/TEST_PASSWORD")

        username, password, expected_result = LOGIN_ROWS[case_index]
        login_page = LoginPage(setup)
        login_page.login(username, password)

        if expected_result.strip().lower() == "pass":
            dashboard_page = DashboardPage(setup)
            dashboard_page.verify_login_success()
            dashboard_page.logout()
            login_page.verify_login_page()
        else:
            error_message = login_page.get_error_message()
            assert error_message != "", "Expected an error or validation message, but none was displayed."
