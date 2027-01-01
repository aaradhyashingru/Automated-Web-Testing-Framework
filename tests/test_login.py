"""Authentication tests (read-only) with symbolic secret-free test data."""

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
REQUIRED_COLUMNS = {"Case", "Username Key", "Password Key", "Expected Result", "Expected Message"}


def resolve_credential_key(key: str, settings: Settings) -> str:
    """Resolve a symbolic test-data key to a runtime credential value in memory.

    Credential keys map to Settings fields which are populated from:
    - valid_user / valid_pass → TEST_USERNAME / TEST_PASSWORD (required)
    - invalid_user / invalid_pass → INVALID_USERNAME / INVALID_PASSWORD (optional, defaults in config.json)
    - empty → empty string
    """
    mapping = {
        "valid_user": settings.default_user,
        "valid_pass": settings.default_password,
        "invalid_user": settings.invalid_user,
        "invalid_pass": settings.invalid_password,
        "empty": "",
    }
    if key not in mapping:
        raise ValueError(f"Unknown symbolic credential key: {key!r}")
    return mapping[key]


def load_login_rows() -> list[tuple[str, str, str, str, str]]:
    """Load symbolic Excel-driven cases, generating the workbook if absent."""
    if not EXCEL_PATH.exists():
        create_login_testdata(EXCEL_PATH)
    rows = ExcelReader.get_data(str(EXCEL_PATH), "LoginData")
    if not rows:
        raise RuntimeError(f"No rows found in {EXCEL_PATH} (sheet 'LoginData')")
    missing = REQUIRED_COLUMNS - set(rows[0].keys())
    if missing:
        create_login_testdata(EXCEL_PATH)
        rows = ExcelReader.get_data(str(EXCEL_PATH), "LoginData")
        missing = REQUIRED_COLUMNS - set(rows[0].keys())
        if missing:
            raise RuntimeError(f"Missing columns {sorted(missing)} in {EXCEL_PATH}")
    return [
        (
            str(row.get("Case") or ""),
            str(row.get("Username Key") or ""),
            str(row.get("Password Key") or ""),
            str(row.get("Expected Result") or ""),
            str(row.get("Expected Message") or ""),
        )
        for row in rows
    ]


LOGIN_ROWS = load_login_rows()


@allure.feature("Authentication")
class TestLogin:
    @pytest.mark.smoke
    @allure.story("Valid Login and Logout")
    @allure.severity(allure.severity_level.BLOCKER)
    def test_valid_login_smoke(self, driver, settings: Settings) -> None:
        login_page = LoginPage(driver)
        dashboard_page = DashboardPage(driver)

        login_page.login(settings.default_user, settings.default_password)
        dashboard_page.verify_login_success()
        dashboard_page.logout()
        login_page.verify_login_page()

    @pytest.mark.datadriven
    @pytest.mark.regression
    @allure.story("Data-Driven Login")
    @pytest.mark.parametrize(
        "case",
        LOGIN_ROWS,
        ids=[f"{row[0]}_{row[3]}" for row in LOGIN_ROWS],
    )
    def test_login_data_driven(self, driver, settings: Settings, case: tuple[str, str, str, str, str]) -> None:
        _, user_key, pass_key, expected_result, expected_message = case
        username = resolve_credential_key(user_key, settings)
        password = resolve_credential_key(pass_key, settings)

        login_page = LoginPage(driver)
        login_page.login(username, password)

        if expected_result.strip().lower() == "pass":
            dashboard_page = DashboardPage(driver)
            dashboard_page.verify_login_success()
            dashboard_page.logout()
            login_page.verify_login_page()
        else:
            login_page.verify_error(expected_message)
