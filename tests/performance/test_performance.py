"""Frontend navigation timing (Login + Dashboard) and multi-sample API latency checks."""

from __future__ import annotations

import json
import statistics
from datetime import date

import allure
import pytest

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from utilities.endpoints import Endpoints
from utilities.settings import Settings


def _read_navigation_metrics(driver) -> dict[str, float]:
    navigation = driver.execute_script("return performance.getEntriesByType('navigation')[0]")
    return {
        "ttfb_ms": round(navigation["responseStart"], 1),
        "dom_content_loaded_ms": round(navigation["domContentLoadedEventEnd"], 1),
        "load_ms": round(navigation["loadEventEnd"], 1),
    }


@allure.feature("Frontend & API Performance")
@pytest.mark.performance
class TestPerformance:
    def test_frontend_navigation_timing(self, driver, settings: Settings) -> None:
        login_page = LoginPage(driver)
        login_page.verify_login_page()
        login_metrics = _read_navigation_metrics(driver)

        login_page.login(settings.default_user, settings.default_password)
        DashboardPage(driver).verify_login_success()
        dashboard_metrics = _read_navigation_metrics(driver)

        allure.attach(
            json.dumps({"login": login_metrics, "dashboard": dashboard_metrics}, indent=2),
            name="frontend_navigation_timing",
            attachment_type=allure.attachment_type.JSON,
        )

        for label, metrics in (("login", login_metrics), ("dashboard", dashboard_metrics)):
            assert 0 <= metrics["ttfb_ms"] < 10000, f"{label} TTFB exceeded budget: {metrics}"
            assert 0 <= metrics["dom_content_loaded_ms"] < 15000, f"{label} DCL exceeded budget: {metrics}"
            assert 0 <= metrics["load_ms"] < 15000, f"{label} load exceeded budget: {metrics}"

    def test_api_endpoint_latency(self, authenticated_api) -> None:
        endpoints = [
            Endpoints.pim_employees(limit=5),
            Endpoints.admin_users(limit=5),
            Endpoints.dashboard_time_at_work(date.today().isoformat()),
        ]
        summary: dict[str, dict[str, float]] = {}
        for endpoint in endpoints:
            samples: list[float] = []
            for _ in range(2):
                response = authenticated_api.get(endpoint)
                assert response.status_code == 200, f"Unexpected status for {endpoint}: {response.status_code}"
                samples.append(round(response.elapsed.total_seconds(), 3))
            median_s = round(statistics.median(samples), 3)
            summary[endpoint] = {"min_s": min(samples), "max_s": max(samples), "median_s": median_s}
            assert median_s < 5.0, f"Endpoint {endpoint} exceeded 5s median latency SLA: {summary[endpoint]}"

        allure.attach(
            json.dumps(summary, indent=2),
            name="api_latency_seconds",
            attachment_type=allure.attachment_type.JSON,
        )
