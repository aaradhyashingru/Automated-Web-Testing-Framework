"""WCAG accessibility audits using axe-core with node-level diagnostics."""

from __future__ import annotations

import json
from typing import Any

import allure
import pytest
from axe_selenium_python import Axe

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from utilities.baseline_manager import BaselineManager


def run_axe_audit(driver: Any, page_name: str) -> dict[str, Any]:
    axe = Axe(driver)
    axe.inject()
    results = axe.run()
    violations = results.get("violations", [])
    summary = {
        "page": page_name,
        "passes": len(results.get("passes", [])),
        "violations_count": len(violations),
        "violations": [
            {
                "id": violation["id"],
                "impact": violation.get("impact"),
                "nodes": len(violation.get("nodes", [])),
                "targets": [node.get("target") for node in violation.get("nodes", [])[:5]],
            }
            for violation in violations
        ],
    }
    allure.attach(
        json.dumps(summary, indent=2),
        name=f"axe_audit_{page_name}",
        attachment_type=allure.attachment_type.JSON,
    )
    return summary


def get_critical_violations(summary: dict[str, Any]) -> int:
    """Extract count of critical violations from axe summary."""
    return len([v for v in summary["violations"] if v["impact"] == "critical"])


@allure.feature("Accessibility (WCAG / axe-core)")
@pytest.mark.accessibility
class TestAccessibility:
    @pytest.fixture(scope="class")
    def baseline_manager(self) -> BaselineManager:
        return BaselineManager()

    def test_login_page_accessibility(self, driver, baseline_manager: BaselineManager) -> None:
        LoginPage(driver).verify_login_page()
        summary = run_axe_audit(driver, "login")
        assert summary["passes"] > 0

        critical_count = get_critical_violations(summary)
        comparison = baseline_manager.compare_accessibility({"login": critical_count})

        # Attach comparison to Allure
        allure.attach(
            json.dumps({
                "page": "login",
                "critical_violations": critical_count,
                "baseline": baseline_manager.load_baseline("accessibility").get("login", 0),
                "passed": comparison.passed,
                "improvements": comparison.improvements,
                "regressions": comparison.regressions,
            }, indent=2),
            name="a11y_comparison_login",
            attachment_type=allure.attachment_type.JSON,
        )

        assert comparison.passed, f"Critical a11y regression on login: {comparison.regressions}"

        # Auto-update baseline if improved
        baseline_manager.update_if_improved("accessibility", {"login": critical_count}, comparison)

    def test_authenticated_pages_accessibility(self, auth_driver, baseline_manager: BaselineManager) -> None:
        dashboard = DashboardPage(auth_driver)
        current_violations = {}

        for module in ("Dashboard", "PIM", "Admin"):
            key = module.lower()
            dashboard.navigate_to(module)
            summary = run_axe_audit(auth_driver, key)
            assert summary["passes"] > 0

            current_violations[key] = get_critical_violations(summary)

        comparison = baseline_manager.compare_accessibility(current_violations)

        allure.attach(
            json.dumps({
                "current": current_violations,
                "baseline": baseline_manager.load_baseline("accessibility"),
                "passed": comparison.passed,
                "improvements": comparison.improvements,
                "regressions": comparison.regressions,
            }, indent=2),
            name="a11y_comparison_authenticated",
            attachment_type=allure.attachment_type.JSON,
        )

        assert comparison.passed, f"Critical a11y regression: {comparison.regressions}"

        baseline_manager.update_if_improved("accessibility", current_violations, comparison)
