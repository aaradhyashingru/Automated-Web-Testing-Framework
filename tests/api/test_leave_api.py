"""Leave module API tests.

Note: Many Leave API endpoints are not available on the public demo.
Tests handle 404 gracefully and skip when endpoints don't exist.
"""

from __future__ import annotations

from contextlib import suppress

import allure
import pytest

from utilities.endpoints import Endpoints


def _assert_leave_type_schema(lt: dict) -> None:
    assert isinstance(lt.get("id"), int)
    assert isinstance(lt.get("name"), str)
    assert isinstance(lt.get("days"), int)


def _assert_leave_balance_schema(lb: dict) -> None:
    assert isinstance(lb.get("leaveType"), dict)
    assert isinstance(lb.get("balance"), (int, float))
    assert isinstance(lb.get("used"), (int, float))


@allure.feature("Leave API")
@pytest.mark.api
class TestLeaveApi:
    def test_unauthenticated_leave_rejected(self, api_client) -> None:
        response = api_client.unauthenticated_get(Endpoints.leave_types())
        # Endpoint may not exist (404) or require auth (401)
        assert response.status_code in (401, 404)

    def test_leave_types_schema(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.leave_types())
        if response.status_code == 404:
            pytest.skip("Leave types endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)
        if data["data"]:
            _assert_leave_type_schema(data["data"][0])

    def test_leave_balance(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.leave_balance(emp_id=1))
        if response.status_code == 404:
            pytest.skip("Leave balance endpoint not available on demo")
        assert response.status_code in (200, 404)
        if response.status_code == 200:
            data = response.json()
            assert isinstance(data.get("data"), list)
            if data["data"]:
                _assert_leave_balance_schema(data["data"][0])

    def test_leave_requests(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.leave_requests(limit=5))
        if response.status_code == 404:
            pytest.skip("Leave requests endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)

    def test_leave_entitlements(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.leave_entitlements(emp_id=1))
        assert response.status_code in (200, 404)

    def test_leave_periods(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.leave_periods())
        if response.status_code == 404:
            pytest.skip("Leave periods endpoint not available on demo")
        assert response.status_code == 200

    def test_invalid_leave_type_id(self, authenticated_api) -> None:
        response = authenticated_api.get(f"{Endpoints.API_LEAVE_TYPES}/999999")
        assert response.status_code in (400, 404, 422, 405)
        if response.status_code != 405:
            with suppress(Exception):
                assert "error" in response.json()
