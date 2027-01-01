"""Employee management (PIM) tests.

Mutating scenarios are marked ``destructive`` and are skipped unless
``RUN_DESTRUCTIVE=1`` (or ``--run-destructive``) is set.
"""

from __future__ import annotations

import allure
import pytest

from pages.dashboard_page import DashboardPage
from pages.pim_page import PimPage
from utilities.cleanup import verify_cleanup
from utilities.data_factory import build_employee


@allure.feature("Employee Management (PIM)")
class TestPIM:
    @pytest.mark.smoke
    @pytest.mark.regression
    @pytest.mark.destructive
    @allure.story("Add, Search, and Delete Employee")
    def test_add_search_delete_employee(self, auth_driver) -> None:
        employee = build_employee()
        dashboard_page = DashboardPage(auth_driver)
        pim_page = PimPage(auth_driver)
        dashboard_page.navigate_to("PIM")

        with verify_cleanup(
            lambda: pim_page.delete_employee_by_id(employee.employee_id),
            identifier=employee.employee_id,
            description=f"Delete employee {employee.first_name} {employee.last_name} (ID: {employee.employee_id})",
        ):
            pim_page.add_employee(employee.first_name, employee.last_name, employee_id=employee.employee_id)
            pim_page.search_employee_by_id(employee.employee_id)
            rows = pim_page.get_employee_rows()
            assert any(employee.employee_id in row for row in rows), (
                f"Created employee '{employee.employee_id}' not found in {rows}"
            )

    @pytest.mark.regression
    @allure.story("Search Nonexistent Employee")
    def test_search_nonexistent_employee(self, auth_driver) -> None:
        dashboard_page = DashboardPage(auth_driver)
        pim_page = PimPage(auth_driver)
        dashboard_page.navigate_to("PIM")

        pim_page.search_employee_by_name("NoSuchEmployeeXYZ98765")
        assert pim_page.get_employee_rows() == [], "Expected no records for nonexistent employee"
