"""Admin / System Users tests (read-only)."""

from __future__ import annotations

import allure
import pytest

from pages.admin_page import AdminPage
from pages.dashboard_page import DashboardPage
from utilities.settings import Settings


@allure.feature("Admin & System Users")
class TestAdmin:
    @pytest.mark.regression
    @allure.story("Search System User")
    def test_search_system_user(self, auth_driver, settings: Settings) -> None:
        DashboardPage(auth_driver).navigate_to("Admin")
        admin_page = AdminPage(auth_driver)

        admin_page.search_user(settings.default_user)
        rows = admin_page.get_user_rows()
        assert any(settings.default_user in row for row in rows), (
            f"User '{settings.default_user}' not found in Admin table: {rows}"
        )
