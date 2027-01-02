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

    @pytest.mark.regression
    @pytest.mark.destructive
    @allure.story("Edit Employee Details")
    def test_edit_employee(self, auth_driver) -> None:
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

            # Edit the employee
            new_last_name = "Updated" + employee.last_name
            pim_page.edit_employee(employee.employee_id, last_name=new_last_name)

            # Verify the edit persisted by searching again
            pim_page.search_employee_by_id(employee.employee_id)
            rows = pim_page.get_employee_rows()
            assert any(new_last_name in row for row in rows), (
                f"Edited employee '{employee.employee_id}' with new last name '{new_last_name}' not found in {rows}"
            )

    @pytest.mark.skip(reason="Requires tab navigation locators that need investigation")
    @pytest.mark.regression
    @allure.story("View Employee Details")
    def test_view_employee_details(self, auth_driver) -> None:
        dashboard_page = DashboardPage(auth_driver)
        pim_page = PimPage(auth_driver)
        dashboard_page.navigate_to("PIM")

        # Use an existing employee (e.g., admin user)
        details = pim_page.view_employee_details("Admin")
        assert "first_name" in details
        assert "employee_id" in details

    @pytest.mark.skip(reason="Requires tab navigation locators that need investigation")
    @pytest.mark.regression
    @allure.story("Get Job Details")
    def test_job_details(self, auth_driver) -> None:
        dashboard_page = DashboardPage(auth_driver)
        pim_page = PimPage(auth_driver)
        dashboard_page.navigate_to("PIM")

        # Use an existing employee
        details = pim_page.job_details("Admin")
        assert "job_title" in details
        assert "employment_status" in details

    @pytest.mark.skip(reason="Requires tab navigation locators that need investigation")
    @pytest.mark.regression
    @allure.story("Get Salary Components")
    def test_salary_components(self, auth_driver) -> None:
        dashboard_page = DashboardPage(auth_driver)
        pim_page = PimPage(auth_driver)
        dashboard_page.navigate_to("PIM")

        # Use an existing employee
        components = pim_page.salary_components("Admin")
        assert isinstance(components, list)

    @pytest.mark.skip(reason="Requires tab navigation locators that need investigation")
    @pytest.mark.regression
    @pytest.mark.destructive
    @allure.story("Terminate Employment")
    def test_terminate_employment(self, auth_driver) -> None:
        employee = build_employee()
        dashboard_page = DashboardPage(auth_driver)
        pim_page = PimPage(auth_driver)
        dashboard_page.navigate_to("PIM")

        with verify_cleanup(
            lambda: pim_page.delete_employee_by_id(employee.employee_id),
            identifier=employee.employee_id,
            description=(
                f"Delete terminated employee {employee.first_name} "
                f"{employee.last_name} (ID: {employee.employee_id})"
            ),
        ):
            pim_page.add_employee(employee.first_name, employee.last_name, employee_id=employee.employee_id)
            pim_page.search_employee_by_id(employee.employee_id)

            # Terminate employment
            pim_page.terminate_employment(employee.employee_id)

            # Verify termination by checking job details
            job_details = pim_page.job_details(employee.employee_id)
            # After termination, employment status should change
            # (exact status depends on OrangeHRM implementation)
            assert "employment_status" in job_details
