"""WCAG accessibility audits using axe-core."""

from __future__ import annotations

import json
from typing import Any

import allure
import pytest
from axe_selenium_python import Axe

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage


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
            {"id": violation["id"], "impact": violation.get("impact"), "nodes": len(violation.get("nodes", []))}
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
    def test_login_page_accessibility(self, setup) -> None:
        LoginPage(setup).verify_login_page()
        summary = run_axe_audit(setup, "login")
        assert summary["passes"] > 0
        critical = [violation for violation in summary["violations"] if violation["impact"] == "critical"]
        assert len(critical) == 0, f"Unexpected critical a11y violations on login: {critical}"

    def test_authenticated_pages_accessibility(self, auth_driver) -> None:
        dashboard = DashboardPage(auth_driver)
        for module in ("Dashboard", "PIM", "Admin"):
            dashboard.navigate_to(module)
            summary = run_axe_audit(auth_driver, module.lower())
            assert summary["passes"] > 0
            critical = [violation for violation in summary["violations"] if violation["impact"] == "critical"]
            assert len(critical) <= 1, f"Critical a11y regression on {module}: {critical}"
