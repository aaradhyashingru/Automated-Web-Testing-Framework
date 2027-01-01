"""Frontend navigation timing (Login + Dashboard) and multi-sample API latency checks."""

from __future__ import annotations

import json
import statistics
from datetime import date

import allure
import pytest

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from utilities.baseline_manager import BaselineManager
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
    @pytest.fixture(scope="class")
    def baseline_manager(self) -> BaselineManager:
        return BaselineManager()

    def test_frontend_navigation_timing(self, driver, settings: Settings, baseline_manager: BaselineManager) -> None:
        login_page = LoginPage(driver)
        login_page.verify_login_page()
        login_metrics = _read_navigation_metrics(driver)

        login_page.login(settings.default_user, settings.default_password)
        DashboardPage(driver).verify_login_success()
        dashboard_metrics = _read_navigation_metrics(driver)

        current_metrics = {
            "frontend_navigation": {
                "login": login_metrics,
                "dashboard": dashboard_metrics,
            },
        }

        allure.attach(
            json.dumps(current_metrics, indent=2),
            name="frontend_navigation_timing",
            attachment_type=allure.attachment_type.JSON,
        )

        # Compare against baseline with lenient threshold for shared demo
        comparison = baseline_manager.compare_performance(current_metrics, regression_threshold=1.5)

        allure.attach(
            json.dumps({
                "current": current_metrics,
                "baseline": baseline_manager.load_baseline("performance"),
                "passed": comparison.passed,
                "improvements": comparison.improvements,
                "regressions": comparison.regressions,
            }, indent=2),
            name="performance_comparison_frontend",
            attachment_type=allure.attachment_type.JSON,
        )

        # Safety net: only check for obviously broken metrics (negative or zero)
        for label, metrics in (("login", login_metrics), ("dashboard", dashboard_metrics)):
            assert metrics["ttfb_ms"] >= 0, f"{label} TTFB negative: {metrics}"
            assert metrics["dom_content_loaded_ms"] >= 0, f"{label} DCL negative: {metrics}"
            assert metrics["load_ms"] >= 0, f"{label} load negative: {metrics}"

        assert comparison.passed, f"Performance regression: {comparison.regressions}"
        baseline_manager.update_if_improved("performance", current_metrics, comparison)

    def test_api_endpoint_latency(self, authenticated_api, baseline_manager: BaselineManager) -> None:
        endpoints = [
            Endpoints.pim_employees(limit=5),
            Endpoints.admin_users(limit=5),
            Endpoints.dashboard_time_at_work(date.today().isoformat()),
        ]
        current_metrics: dict[str, dict[str, float]] = {}
        for endpoint in endpoints:
            samples: list[float] = []
            for _ in range(2):
                response = authenticated_api.get(endpoint)
                assert response.status_code == 200, f"Unexpected status for {endpoint}: {response.status_code}"
                samples.append(round(response.elapsed.total_seconds(), 3))
            median_s = round(statistics.median(samples), 3)
            # Use endpoint path as key
            key = endpoint.split("?")[0].replace("/", "_").strip("_")
            current_metrics["api_latency"] = {**current_metrics.get("api_latency", {}), key: {"median_s": median_s}}
            assert median_s < 5.0, f"Endpoint {endpoint} exceeded 5s median latency SLA: {median_s}s"

        allure.attach(
            json.dumps(current_metrics, indent=2),
            name="api_latency_seconds",
            attachment_type=allure.attachment_type.JSON,
        )

        comparison = baseline_manager.compare_performance(current_metrics)

        allure.attach(
            json.dumps({
                "current": current_metrics,
                "baseline": baseline_manager.load_baseline("performance"),
                "passed": comparison.passed,
                "improvements": comparison.improvements,
                "regressions": comparison.regressions,
            }, indent=2),
            name="performance_comparison_api",
            attachment_type=allure.attachment_type.JSON,
        )

        assert comparison.passed, f"API performance regression: {comparison.regressions}"
        baseline_manager.update_if_improved("performance", current_metrics, comparison)
