"""My Info module tests (read-only)."""

from __future__ import annotations

import allure
import pytest

from pages.dashboard_page import DashboardPage
from pages.myinfo_page import MyInfoPage


@allure.feature("My Info / Personal Details")
class TestMyInfo:
    @pytest.mark.smoke
    @pytest.mark.regression
    @allure.story("Navigate to My Info Module")
    def test_navigate_to_my_info(self, auth_driver) -> None:
        DashboardPage(auth_driver).navigate_to("My Info")
        page = MyInfoPage(auth_driver)
        page.verify_page_loaded()

    @pytest.mark.regression
    @allure.story("Personal Details Load")
    def test_personal_details_load(self, auth_driver) -> None:
        DashboardPage(auth_driver).navigate_to("My Info")
        page = MyInfoPage(auth_driver)
        page.verify_page_loaded()
        details = page.get_personal_details()
        assert isinstance(details, dict)
        assert "first_name" in details
        assert "employee_id" in details

    @pytest.mark.regression
    @allure.story("Navigate My Info Tabs")
    def test_navigate_tabs(self, auth_driver) -> None:
        DashboardPage(auth_driver).navigate_to("My Info")
        page = MyInfoPage(auth_driver)
        page.verify_page_loaded()
        # Test navigating to a tab
        page.navigate_to_tab("contact details")
        page.navigate_to_tab("personal details")
        # Just verify no exception thrown
        assert True

