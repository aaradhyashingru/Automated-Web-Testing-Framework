"""Frontend navigation timing and API latency checks."""

from __future__ import annotations

import json
from datetime import date

import allure
import pytest

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from utilities.endpoints import Endpoints
from utilities.settings import Settings


@allure.feature("Frontend & API Performance")
@pytest.mark.performance
class TestPerformance:
    def test_frontend_navigation_timing(self, setup, settings: Settings) -> None:
        login_page = LoginPage(setup)
        login_page.verify_login_page()

        navigation = setup.execute_script("return performance.getEntriesByType('navigation')[0]")
        metrics = {
            "ttfb_ms": round(navigation["responseStart"], 1),
            "dom_content_loaded_ms": round(navigation["domContentLoadedEventEnd"], 1),
            "load_ms": round(navigation["loadEventEnd"], 1),
        }
        allure.attach(
            json.dumps(metrics, indent=2),
            name="frontend_navigation_timing_login",
            attachment_type=allure.attachment_type.JSON,
        )

        assert 0 < metrics["ttfb_ms"] < 10000
        assert 0 < metrics["dom_content_loaded_ms"] < 15000
        assert 0 < metrics["load_ms"] < 15000

        login_page.login(settings.default_user, settings.default_password)
        DashboardPage(setup).verify_login_success()

    def test_api_endpoint_latency(self, authenticated_api) -> None:
        endpoints = [
            Endpoints.pim_employees(limit=5),
            Endpoints.admin_users(limit=5),
            Endpoints.dashboard_time_at_work(date.today().isoformat()),
        ]
        timings: dict[str, float] = {}
        for endpoint in endpoints:
            response = authenticated_api.get(endpoint)
            assert response.status_code == 200, f"Unexpected status for {endpoint}: {response.status_code}"
            elapsed = round(response.elapsed.total_seconds(), 3)
            timings[endpoint] = elapsed
            assert elapsed < 5.0, f"Endpoint {endpoint} exceeded 5s latency SLA: {elapsed}s"

        allure.attach(
            json.dumps(timings, indent=2),
            name="api_latency_seconds",
            attachment_type=allure.attachment_type.JSON,
        )
