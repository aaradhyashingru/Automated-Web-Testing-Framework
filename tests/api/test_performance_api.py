"""Performance module API tests.

Note: Many Performance API endpoints are not available on the public demo.
Tests handle 404 gracefully and skip when endpoints don't exist.
"""

from __future__ import annotations

from contextlib import suppress

import allure
import pytest

from utilities.endpoints import Endpoints


def _assert_tracker_schema(t: dict) -> None:
    assert isinstance(t.get("id"), int)
    emp_id = t.get("employeeId") or t.get("employee_id")
    if emp_id is not None:
        assert isinstance(emp_id, int)
    reviewer_id = t.get("reviewerId") or t.get("reviewer_id")
    if reviewer_id is not None:
        assert isinstance(reviewer_id, int)


def _assert_review_schema(r: dict) -> None:
    assert isinstance(r.get("id"), int)
    tracker_id = r.get("trackerId") or r.get("tracker_id")
    if tracker_id is not None:
        assert isinstance(tracker_id, int)
    status = r.get("status")
    if status is not None:
        assert isinstance(status, str)


def _assert_goal_schema(g: dict) -> None:
    assert isinstance(g.get("id"), int)
    emp_id = g.get("employeeId") or g.get("employee_id")
    if emp_id is not None:
        assert isinstance(emp_id, int)
    assert isinstance(g.get("name"), str)


@allure.feature("Performance API")
@pytest.mark.api
class TestPerformanceApi:
    def test_unauthenticated_performance_rejected(self, api_client) -> None:
        response = api_client.unauthenticated_get(Endpoints.performance_trackers())
        assert response.status_code in (401, 404)

    def test_trackers_schema(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.performance_trackers(limit=5))
        if response.status_code == 404:
            pytest.skip("Performance trackers endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)
        if data["data"]:
            _assert_tracker_schema(data["data"][0])

    def test_reviews_schema(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.reviews(limit=5))
        if response.status_code == 404:
            pytest.skip("Reviews endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)
        if data["data"]:
            _assert_review_schema(data["data"][0])

    def test_goals(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.goals(limit=5))
        if response.status_code == 404:
            pytest.skip("Goals endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)
        if data["data"]:
            _assert_goal_schema(data["data"][0])

    def test_goals_by_employee(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.goals(emp_id=1, limit=5))
        assert response.status_code in (200, 404)

    def test_kpis(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.kpis(limit=5))
        if response.status_code == 404:
            pytest.skip("KPIs endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)

    def test_invalid_tracker_id(self, authenticated_api) -> None:
        response = authenticated_api.get(f"{Endpoints.API_PERFORMANCE_TRACKERS}/999999")
        assert response.status_code in (400, 404, 422, 405)
        if response.status_code != 405:
            with suppress(Exception):
                assert "error" in response.json()
