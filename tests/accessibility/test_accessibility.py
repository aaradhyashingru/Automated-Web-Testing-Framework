"""WCAG accessibility audits using axe-core with node-level diagnostics."""

from __future__ import annotations

import json
from typing import Any

import allure
import pytest
from axe_selenium_python import Axe

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage

# Observed baselines on the third-party OrangeHRM demo so new regressions fail CI.
BASELINE_CRITICAL = {"login": 0, "dashboard": 1, "pim": 1, "admin": 1}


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


@allure.feature("Accessibility (WCAG / axe-core)")
@pytest.mark.accessibility
class TestAccessibility:
    def test_login_page_accessibility(self, driver) -> None:
        LoginPage(driver).verify_login_page()
        summary = run_axe_audit(driver, "login")
        assert summary["passes"] > 0
        critical = [v for v in summary["violations"] if v["impact"] == "critical"]
        assert len(critical) <= BASELINE_CRITICAL["login"], f"Critical a11y regression on login: {critical}"

    def test_authenticated_pages_accessibility(self, auth_driver) -> None:
        dashboard = DashboardPage(auth_driver)
        for module in ("Dashboard", "PIM", "Admin"):
            key = module.lower()
            dashboard.navigate_to(module)
            summary = run_axe_audit(auth_driver, key)
            assert summary["passes"] > 0
            critical = [v for v in summary["violations"] if v["impact"] == "critical"]
            assert len(critical) <= BASELINE_CRITICAL[key], f"Critical a11y regression on {module}: {critical}"
