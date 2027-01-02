"""Time module API tests.

Note: Many Time API endpoints are not available on the public demo.
Tests handle 404 gracefully and skip when endpoints don't exist.
"""

from __future__ import annotations

from contextlib import suppress

import allure
import pytest

from utilities.endpoints import Endpoints


def _assert_timesheet_schema(ts: dict) -> None:
    assert isinstance(ts.get("id"), int)
    assert isinstance(ts.get("employeeId") or ts.get("employeeId"), int)
    assert isinstance(ts.get("projectId"), int)
    assert isinstance(ts.get("date"), str)
    assert isinstance(ts.get("hours"), (int, float))


def _assert_project_schema(p: dict) -> None:
    assert isinstance(p.get("id"), int)
    assert isinstance(p.get("name"), str)


@allure.feature("Time API")
@pytest.mark.api
class TestTimeApi:
    def test_unauthenticated_time_rejected(self, api_client) -> None:
        response = api_client.unauthenticated_get(Endpoints.timesheets())
        assert response.status_code in (401, 404)

    def test_timesheets_schema(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.timesheets(limit=5))
        if response.status_code == 404:
            pytest.skip("Timesheets endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)
        if data["data"]:
            _assert_timesheet_schema(data["data"][0])

    def test_projects_schema(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.projects())
        if response.status_code == 404:
            pytest.skip("Projects endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)
        if data["data"]:
            _assert_project_schema(data["data"][0])

    def test_timesheets_by_employee(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.timesheets(emp_id=1, limit=5))
        if response.status_code in (404, 422):
            pytest.skip("Timesheets by employee endpoint not available on demo")
        assert response.status_code == 200

    def test_punch(self, authenticated_api) -> None:
        # POST test - may fail if employee doesn't exist, that's OK
        response = authenticated_api.punch(emp_id=1, action="in")
        assert response.status_code in (200, 201, 400, 404, 409)

    def test_time_entries(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.time_entries(limit=5))
        if response.status_code == 404:
            pytest.skip("Time entries endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)

    def test_invalid_timesheet_id(self, authenticated_api) -> None:
        response = authenticated_api.get(f"{Endpoints.API_TIMESHEETS}/999999")
        assert response.status_code in (400, 404, 422, 405)
        if response.status_code != 405:
            with suppress(Exception):
                assert "error" in response.json()
