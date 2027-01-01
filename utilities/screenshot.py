"""Failure screenshot capture and retention."""

from __future__ import annotations

import re
from datetime import datetime
from typing import TYPE_CHECKING

from selenium.webdriver.remote.webdriver import WebDriver

from utilities.logger import Logger

if TYPE_CHECKING:
    from utilities.settings import ArtifactPolicy

logger = Logger.get_logger("ScreenshotUtil")


class ScreenshotUtil:
    @staticmethod
    def capture_screenshot(
        driver: WebDriver,
        test_name: str,
        artifact_policy: ArtifactPolicy | None = None,
    ) -> str | None:
        """Save a screenshot for ``test_name`` and return its path (or None on failure)."""
        # Lazy import to avoid circular dependency
        from utilities.settings import get_settings as _get_settings

        if artifact_policy is None:
            artifact_policy = _get_settings().artifact_policy

        screenshots_dir = _get_settings().screenshots_dir
        screenshots_dir.mkdir(parents=True, exist_ok=True)

        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(test_name)).strip("_") or "screenshot"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = screenshots_dir / f"{safe_name}_{timestamp}.png"

        try:
            driver.save_screenshot(str(filepath))
            return str(filepath)
        except Exception as exc:
            logger.warning("Failed to capture screenshot for %s: %s", safe_name, exc)
            return None

    @staticmethod
    def prune_old_screenshots(artifact_policy: ArtifactPolicy | None = None) -> int:
        """Delete old screenshots per artifact policy."""
        # Lazy import to avoid circular dependency
        from utilities.logger import prune_old_artifacts
        from utilities.settings import get_settings as _get_settings

        if artifact_policy is None:
            artifact_policy = _get_settings().artifact_policy

        screenshots_dir = _get_settings().screenshots_dir
        if not screenshots_dir.exists():
            return 0

        return prune_old_artifacts(
            screenshots_dir,
            artifact_policy.screenshot_pattern,
            artifact_policy.retention_days,
        )
