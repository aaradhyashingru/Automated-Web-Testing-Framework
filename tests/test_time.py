"""Time module tests (read-only)."""

from __future__ import annotations

import allure
import pytest

from pages.dashboard_page import DashboardPage
from pages.time_page import TimePage


@allure.feature("Time Tracking")
class TestTime:
    @pytest.mark.smoke
    @pytest.mark.regression
    @allure.story("Navigate to Time Module")
    def test_navigate_to_time(self, auth_driver) -> None:
        DashboardPage(auth_driver).navigate_to("Time")
        page = TimePage(auth_driver)
        page.verify_page_loaded()

    @pytest.mark.regression
    @allure.story("Search Time Records by Employee Name")
    def test_search_time_by_employee(self, auth_driver) -> None:
        DashboardPage(auth_driver).navigate_to("Time")
        page = TimePage(auth_driver)
        page.search_by_employee_name("test")
        results = page.get_results()
        assert isinstance(results, list)

    @pytest.mark.regression
    @allure.story("Timesheet Loads")
    def test_timesheet_loads(self, auth_driver) -> None:
        DashboardPage(auth_driver).navigate_to("Time")
        page = TimePage(auth_driver)
        page.verify_page_loaded()
        results = page.get_results()
        assert isinstance(results, list)

