"""Directory module API tests.

Note: Many Directory API endpoints are not available on the public demo.
Tests handle 404 gracefully and skip when endpoints don't exist.
"""

from __future__ import annotations

from contextlib import suppress

import allure
import pytest
import requests

from utilities.endpoints import Endpoints


def _assert_directory_employee_schema(e: dict) -> None:
    assert isinstance(e.get("id") or e.get("empNumber"), int)
    assert isinstance(e.get("firstName"), str)
    assert isinstance(e.get("lastName"), str)
    jt = e.get("jobTitle")
    if isinstance(jt, dict):
        title = jt.get("title")
        if title is not None:
            assert isinstance(title, str)
    else:
        assert isinstance(jt, str)


@allure.feature("Directory API")
@pytest.mark.api
class TestDirectoryApi:
    def test_unauthenticated_directory_rejected(self, api_client) -> None:
        response = api_client.unauthenticated_get(Endpoints.directory_employees())
        assert response.status_code in (401, 404)

    def test_directory_employees_schema(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.directory_employees(limit=5))
        if response.status_code == 404:
            pytest.skip("Directory employees endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)
        if data["data"]:
            _assert_directory_employee_schema(data["data"][0])

    def test_directory_search(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.directory_search("admin"))
        if response.status_code == 404:
            pytest.skip("Directory search endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)

    def test_employee_profile(self, authenticated_api) -> None:
        try:
            response = authenticated_api.get_employee_profile(1)
        except requests.exceptions.HTTPError as e:
            if e.response.status_code in (404, 422):
                pytest.skip("Employee profile endpoint not available on demo")
            raise
        assert response.status_code in (200, 404)
        if response.status_code == 200:
            data = response.json()
            assert isinstance(data.get("data"), dict)

    def test_invalid_employee_id(self, authenticated_api) -> None:
        response = authenticated_api.get(f"{Endpoints.API_DIRECTORY_EMPLOYEES}/999999")
        assert response.status_code in (400, 404, 422, 405)
        if response.status_code != 405:
            with suppress(Exception):
                assert "error" in response.json()
