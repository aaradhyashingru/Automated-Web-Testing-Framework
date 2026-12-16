"""Dashboard and sidebar navigation tests (read-only)."""

from __future__ import annotations

import allure
import pytest

from pages.dashboard_page import DashboardPage


@allure.feature("Dashboard & Navigation")
class TestDashboard:
    @pytest.mark.smoke
    @pytest.mark.regression
    @allure.story("Verify Core Navigation Modules")
    def test_dashboard_navigation_menu(self, auth_driver) -> None:
        dashboard_page = DashboardPage(auth_driver)
        menu_items = dashboard_page.get_menu_items()
        for expected_module in ("Admin", "PIM", "Leave", "Time", "My Info", "Dashboard"):
            assert expected_module in menu_items, f"'{expected_module}' missing from sidebar menu: {menu_items}"

    @pytest.mark.regression
    @allure.story("Navigate to My Info Module")
    def test_navigate_to_my_info(self, auth_driver) -> None:
        dashboard_page = DashboardPage(auth_driver)
        dashboard_page.navigate_to("My Info")
        assert dashboard_page.get_module_header().lower() == "pim", "My Info did not open Personal Details view"
