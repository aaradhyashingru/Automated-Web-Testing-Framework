"""OrangeHRM REST API functional, schema, and negative tests."""

from __future__ import annotations

from datetime import date
from typing import Any

import allure
import pytest

from utilities.endpoints import Endpoints
from utilities.settings import Settings


def _assert_employee_schema(employee: dict[str, Any]) -> None:
    assert isinstance(employee.get("empNumber"), int)
    assert isinstance(employee.get("firstName"), str)
    assert isinstance(employee.get("lastName"), str)
    assert "employeeId" in employee


def _assert_user_schema(user: dict[str, Any]) -> None:
    assert isinstance(user.get("id"), int)
    assert isinstance(user.get("userName"), str)
    assert isinstance(user.get("status"), bool)


@allure.feature("OrangeHRM REST API")
@pytest.mark.api
class TestOrangeHRMApi:
    def test_unauthenticated_api_rejected(self, api_client) -> None:
        response = api_client.unauthenticated_get(Endpoints.pim_employees(limit=5))
        assert response.status_code == 401
        assert response.json().get("error", {}).get("status") == 401

    def test_pim_employees_api_schema(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.pim_employees(limit=5))
        assert response.status_code == 200
        body = response.json()
        employees = body.get("data")
        assert isinstance(employees, list) and len(employees) > 0, "Expected at least one employee record"
        _assert_employee_schema(employees[0])

    def test_admin_users_api_contains_configured_user(self, authenticated_api, settings: Settings) -> None:
        response = authenticated_api.get(Endpoints.admin_users(limit=10, username=settings.default_user))
        assert response.status_code == 200
        users = response.json().get("data")
        assert isinstance(users, list) and len(users) > 0, "Expected matching admin user"
        _assert_user_schema(users[0])
        assert any(user.get("userName") == settings.default_user for user in users)

    def test_dashboard_time_at_work_api(self, authenticated_api) -> None:
        endpoint = Endpoints.dashboard_time_at_work(date.today().isoformat())
        response = authenticated_api.get(endpoint)
        assert response.status_code == 200
        data = response.json().get("data")
        assert isinstance(data, list)

    def test_nonexistent_employee_rejected(self, authenticated_api) -> None:
        response = authenticated_api.get(f"{Endpoints.API_PIM_EMPLOYEES}/999999999")
        assert response.status_code in (400, 404, 422), f"Expected 400/404/422, got {response.status_code}"
        assert "error" in response.json(), "Expected structured error envelope"
