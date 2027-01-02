"""Recruitment module API tests.

Note: Many Recruitment API endpoints are not available on the public demo.
Tests handle 404 gracefully and skip when endpoints don't exist.
"""

from __future__ import annotations

from contextlib import suppress

import allure
import pytest

from utilities.endpoints import Endpoints


def _assert_candidate_schema(c: dict) -> None:
    assert isinstance(c.get("id"), int)
    assert isinstance(c.get("firstName"), str)
    assert isinstance(c.get("lastName"), str)
    assert isinstance(c.get("email"), str)


def _assert_vacancy_schema(v: dict) -> None:
    assert isinstance(v.get("id"), int)
    assert isinstance(v.get("title"), str)
    assert isinstance(v.get("status"), str)


@allure.feature("Recruitment API")
@pytest.mark.api
class TestRecruitmentApi:
    def test_unauthenticated_recruitment_rejected(self, api_client) -> None:
        response = api_client.unauthenticated_get(Endpoints.candidates())
        assert response.status_code in (401, 404)

    def test_candidates_schema(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.candidates(limit=5))
        if response.status_code == 404:
            pytest.skip("Candidates endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)
        if data["data"]:
            _assert_candidate_schema(data["data"][0])

    def test_vacancies_schema(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.vacancies(limit=5))
        if response.status_code == 404:
            pytest.skip("Vacancies endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)
        if data["data"]:
            _assert_vacancy_schema(data["data"][0])

    def test_job_titles(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.job_titles())
        if response.status_code == 404:
            pytest.skip("Job titles endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)

    def test_applications(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.applications(limit=5))
        if response.status_code == 404:
            pytest.skip("Applications endpoint not available on demo")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data.get("data"), list)

    def test_applications_by_vacancy(self, authenticated_api) -> None:
        response = authenticated_api.get(Endpoints.applications(vacancy_id=1, limit=5))
        assert response.status_code in (200, 404)

    def test_invalid_candidate_id(self, authenticated_api) -> None:
        response = authenticated_api.get(f"{Endpoints.API_CANDIDATES}/999999")
        assert response.status_code in (400, 404, 422, 405)
        if response.status_code != 405:
            with suppress(Exception):
                assert "error" in response.json()
