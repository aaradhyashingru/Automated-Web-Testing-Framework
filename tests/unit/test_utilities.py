"""Offline unit tests for reusable framework utilities."""

from __future__ import annotations

import logging
from pathlib import Path
from unittest.mock import MagicMock

import openpyxl
import pytest

from utilities import waits
from utilities.api_client import ApiError, OrangeHRMApiClient
from utilities.data_factory import build_employee, build_invalid_credentials, unique_suffix
from utilities.endpoints import Endpoints
from utilities.excel_reader import ExcelReader
from utilities.screenshot import ScreenshotUtil

pytestmark = pytest.mark.unit


class TestExcelReader:
    def test_missing_file_returns_empty(self, tmp_path: Path) -> None:
        assert ExcelReader.get_data(str(tmp_path / "missing.xlsx"), "LoginData") == []

    def test_reads_rows_and_handles_blank_cells(self, tmp_path: Path) -> None:
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = "LoginData"
        sheet.append(["Username", "Password", "Expected Result"])
        sheet.append(["u1", "p1", "Pass"])
        sheet.append(["u2", None])
        path = tmp_path / "sample.xlsx"
        workbook.save(path)
        workbook.close()

        rows = ExcelReader.get_data(str(path), "LoginData")

        assert rows == [
            {"Username": "u1", "Password": "p1", "Expected Result": "Pass"},
            {"Username": "u2", "Password": None, "Expected Result": None},
        ]

    def test_unknown_sheet_returns_empty(self, tmp_path: Path) -> None:
        workbook = openpyxl.Workbook()
        path = tmp_path / "empty.xlsx"
        workbook.save(path)
        workbook.close()
        assert ExcelReader.get_data(str(path), "Nope") == []


class TestScreenshotUtil:
    def test_sanitizes_filenames(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr("utilities.screenshot.__file__", str(tmp_path / "utilities" / "screenshot.py"))
        driver = MagicMock()
        driver.save_screenshot.return_value = True

        path = ScreenshotUtil.capture_screenshot(driver, "test[a/b:c*d?]")

        assert path is not None
        filename = path.replace("\\", "/").split("/")[-1]
        assert filename.startswith("test_a_b_c_d_")
        assert filename.endswith(".png")
        for illegal in "[]:":
            assert illegal not in filename

    def test_returns_none_when_capture_fails(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr("utilities.screenshot.__file__", str(tmp_path / "utilities" / "screenshot.py"))
        driver = MagicMock()
        driver.save_screenshot.side_effect = RuntimeError("boom")
        assert ScreenshotUtil.capture_screenshot(driver, "failing") is None


class TestEndpoints:
    def test_query_building_and_encoding(self) -> None:
        assert Endpoints.pim_employees(limit=5).endswith("?limit=5")
        assert Endpoints.admin_users(limit=3, username="admin").endswith("?limit=3&username=admin")
        dashboard = Endpoints.dashboard_time_at_work("2026-01-02")
        assert "currentDate=2026-01-02" in dashboard
        assert "timezoneOffset=0" in dashboard

    def test_optional_username_is_dropped(self) -> None:
        assert "username" not in Endpoints.admin_users(username=None)


class TestDataFactory:
    def test_unique_suffixes(self) -> None:
        suffixes = {unique_suffix() for _ in range(50)}
        assert len(suffixes) == 50

    def test_employee_names_are_unique_and_labelled(self) -> None:
        employees = [build_employee() for _ in range(20)]
        assert len({employee.first_name for employee in employees}) == 20
        assert all(employee.first_name.startswith("Auto") for employee in employees)
        assert all(employee.last_name.startswith("Test") for employee in employees)
        assert len({employee.employee_id for employee in employees}) == 20
        assert all(len(employee.employee_id) == 10 for employee in employees)

    def test_full_name_skips_missing_middle_name(self) -> None:
        employee = build_employee()
        assert employee.full_name == f"{employee.first_name} {employee.last_name}"

    def test_invalid_credentials_are_non_empty(self) -> None:
        user, password = build_invalid_credentials()
        assert user and password
        assert user != password


class TestApiClient:
    def test_extracts_csrf_token(self) -> None:
        client = OrangeHRMApiClient("https://example.com")
        html = '<input type="hidden" name="_token" :token="abc123&quot;">'
        assert client.extract_csrf_token(html) == "abc123"
        client.close()

    def test_missing_token_raises(self) -> None:
        client = OrangeHRMApiClient("https://example.com")
        with pytest.raises(ApiError, match="CSRF token"):
            client.extract_csrf_token("<html></html>")
        client.close()

    def test_login_failure_when_redirected_back_to_login(self, monkeypatch: pytest.MonkeyPatch) -> None:
        client = OrangeHRMApiClient("https://example.com")
        login_page = MagicMock()
        login_page.text = ':token="token-value"'
        login_page.url = "https://example.com/web/index.php/auth/login"
        monkeypatch.setattr(client, "get_login_page", lambda: login_page)

        post_response = MagicMock()
        post_response.url = "https://example.com/web/index.php/auth/login"
        post_response.raise_for_status.return_value = None
        monkeypatch.setattr(client.session, "post", lambda *args, **kwargs: post_response)

        with pytest.raises(ApiError, match="Login failed"):
            client.login("user", "wrong")
        client.close()

    def test_context_manager_closes_session(self) -> None:
        with OrangeHRMApiClient("https://example.com") as client:
            assert client.base_url == "https://example.com"


class TestWaits:
    def test_any_visible_returns_winning_locator(self) -> None:
        element = MagicMock()
        element.is_displayed.return_value = True
        driver = MagicMock()
        driver.find_elements.side_effect = lambda by, value: [] if value == ".missing" else [element]

        winner = waits.wait_any_visible(driver, [("css selector", ".missing"), ("css selector", ".present")], timeout=1)

        assert winner == ("css selector", ".present")

    def test_wait_until_returns_value(self) -> None:
        result = waits.wait_until(MagicMock(), lambda _driver: "ready", timeout=1)
        assert result == "ready"

    def test_wait_stable_min_stable_reads(self) -> None:
        """Test wait_stable with configurable min_stable_reads."""
        el = MagicMock()
        el.text = "stable"
        driver = MagicMock()
        driver.find_elements.return_value = [el]

        # Should work with default min_stable_reads=2
        result = waits.wait_stable(driver, ("id", "x"), timeout=1, interval=0.01)
        assert result == ["stable"]

        # Should work with min_stable_reads=3
        result = waits.wait_stable(driver, ("id", "x"), timeout=1, interval=0.01, min_stable_reads=3)
        assert result == ["stable"]

        # min_stable_reads < 2 should raise
        with pytest.raises(ValueError, match="min_stable_reads must be >= 2"):
            waits.wait_stable(driver, ("id", "x"), timeout=1, min_stable_reads=1)


def test_logger_masks_nothing_but_is_namespaced(caplog: pytest.LogCaptureFixture) -> None:
    from utilities.logger import Logger

    logger = Logger.get_logger("UnitTest")
    with caplog.at_level(logging.INFO, logger="qa.UnitTest"):
        logger.info("hello")
    assert any(record.name == "qa.UnitTest" for record in caplog.records)
