"""Leave module tests (read-only)."""

from __future__ import annotations

import allure
import pytest

from pages.dashboard_page import DashboardPage
from pages.leave_page import LeavePage


@allure.feature("Leave Management")
class TestLeave:
    @pytest.mark.smoke
    @pytest.mark.regression
    @allure.story("Navigate to Leave Module")
    def test_navigate_to_leave(self, auth_driver) -> None:
        DashboardPage(auth_driver).navigate_to("Leave")
        page = LeavePage(auth_driver)
        page.verify_page_loaded()

    @pytest.mark.regression
    @allure.story("Search Leave Records by Employee Name")
    def test_search_leave_by_employee(self, auth_driver) -> None:
        DashboardPage(auth_driver).navigate_to("Leave")
        page = LeavePage(auth_driver)
        page.search_by_employee_name("test")
        results = page.get_results()
        assert isinstance(results, list)

    @pytest.mark.regression
    @allure.story("Leave List Loads")
    def test_leave_list_loads(self, auth_driver) -> None:
        DashboardPage(auth_driver).navigate_to("Leave")
        page = LeavePage(auth_driver)
        page.verify_page_loaded()
        results = page.get_results()
        assert isinstance(results, list)

