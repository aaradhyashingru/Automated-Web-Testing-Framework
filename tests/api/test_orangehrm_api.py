"""OrangeHRM REST API functional and schema tests."""

from __future__ import annotations

from datetime import date

import allure
import pytest

from utilities.endpoints import Endpoints
from utilities.settings import Settings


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
        assert isinstance(body.get("data"), list)
        if body["data"]:
            employee = body["data"][0]
            for key in ("empNumber", "firstName", "lastName"):
                assert key in employee, f"Missing '{key}' in employee payload"

    def test_admin_users_api_contains_configured_user(self, authenticated_api, settings: Settings) -> None:
        response = authenticated_api.get(Endpoints.admin_users(limit=10, username=settings.default_user))
        assert response.status_code == 200
        users = response.json().get("data", [])
        assert any(user.get("userName") == settings.default_user for user in users)

    def test_dashboard_time_at_work_api(self, authenticated_api) -> None:
        endpoint = Endpoints.dashboard_time_at_work(date.today().isoformat())
        response = authenticated_api.get(endpoint)
        assert response.status_code == 200
        assert isinstance(response.json().get("data"), list)
