"""Custom Allure reporter utilities for enhanced test reporting."""

from __future__ import annotations

import json
import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import allure
from allure_commons.types import AttachmentType

logger = logging.getLogger(__name__)


class AllureReporter:
    """Enhanced Allure reporter with custom attachment methods."""

    def __init__(self, redact_secrets: bool = True):
        self.redact_secrets = redact_secrets
        self._attachments: list[tuple[str, str, AttachmentType]] = []

    def attach_screenshot(
        self, driver: Any, name: str, description: str = ""
    ) -> None:
        """Attach screenshot from WebDriver."""
        try:
            png = driver.get_screenshot_as_png()
            allure.attach(
                png,
                name=name,
                attachment_type=AttachmentType.PNG,
                description=description,
            )
        except Exception as e:
            logger.warning("Failed to attach screenshot: %s", e)

    def attach_page_source(
        self, driver: Any, name: str, description: str = ""
    ) -> None:
        """Attach page source (HTML) from WebDriver."""
        try:
            html = driver.page_source
            if self.redact_secrets:
                html = self._redact_secrets(html)
            allure.attach(
                html,
                name=name,
                attachment_type=AttachmentType.HTML,
                description=description,
            )
        except Exception as e:
            logger.warning("Failed to attach page source: %s", e)

    def attach_logs(self, logs: list[str], name: str, description: str = "") -> None:
        """Attach log lines as text."""
        content = "\n".join(logs)
        allure.attach(
            content,
            name=name,
            attachment_type=AttachmentType.TEXT,
            description=description,
        )

    def attach_json(self, data: dict, name: str, description: str = "") -> None:
        """Attach JSON data."""
        content = json.dumps(data, indent=2, default=str)
        allure.attach(
            content,
            name=name,
            attachment_type=AttachmentType.JSON,
            description=description,
        )

    def attach_comparison(
        self,
        baseline: str,
        current: str,
        name: str,
        description: str = "",
    ) -> None:
        """Attach comparison between baseline and current."""
        diff = {
            "baseline": baseline,
            "current": current,
            "match": baseline == current,
        }
        self.attach_json(diff, name, description)

    def attach_performance_metrics(
        self, metrics: dict[str, float], name: str, description: str = ""
    ) -> None:
        """Attach performance metrics."""
        self.attach_json(metrics, name, description)

    def attach_schema_diff(
        self,
        baseline_schema: dict,
        current_schema: dict,
        name: str,
        description: str = "",
    ) -> None:
        """Attach schema diff."""
        diff = {
            "baseline": baseline_schema,
            "current": current_schema,
            "compatible": self._schemas_compatible(baseline_schema, current_schema),
        }
        self.attach_json(diff, name, description)

    def _redact_secrets(self, content: str) -> str:
        """Redact sensitive data from content."""
        import re

        # Redact passwords, tokens, keys
        patterns = [
            (r'(password["\']?\s*[:=]\s*["\'])([^"\']+)(["\'])', r"\1***\3"),
            (r'(token["\']?\s*[:=]\s*["\'])([^"\']+)(["\'])', r"\1***\3"),
            (r'(api[_-]?key["\']?\s*[:=]\s*["\'])([^"\']+)(["\'])', r"\1***\3"),
            (r'(secret["\']?\s*[:=]\s*["\'])([^"\']+)(["\'])', r"\1***\3"),
        ]
        result = content
        for pattern, replacement in patterns:
            result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
        return result

    def _schemas_compatible(self, baseline: dict, current: dict) -> bool:
        """Check if schemas are compatible (no breaking changes)."""
        # Simple check - can be enhanced
        baseline_props = set(baseline.get("properties", {}).keys())
        current_props = set(current.get("properties", {}).keys())
        # Breaking if required properties removed
        baseline_required = set(baseline.get("required", []))
        current_required = set(current.get("required", []))
        return baseline_required.issubset(current_required)


@contextmanager
def allure_attachments(redact_secrets: bool = True):
    """Context manager for automatic attachment cleanup."""
    reporter = AllureReporter(redact_secrets=redact_secrets)
    try:
        yield reporter
    finally:
        pass  # Allure handles cleanup automatically


def attach_failure_context(
    driver: Any, test_name: str, error: Exception
) -> None:
    """Attach comprehensive failure context."""
    reporter = AllureReporter()
    reporter.attach_screenshot(driver, f"{test_name}_failure")
    reporter.attach_page_source(driver, f"{test_name}_page_source")
    reporter.attach_json(
        {"error": str(error), "type": type(error).__name__},
        f"{test_name}_error",
    )