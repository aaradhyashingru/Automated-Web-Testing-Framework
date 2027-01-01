"""Failure screenshot capture."""

from __future__ import annotations

import os
import re
from datetime import datetime

from selenium.webdriver.remote.webdriver import WebDriver

from utilities.logger import Logger

logger = Logger.get_logger("ScreenshotUtil")


class ScreenshotUtil:
    @staticmethod
    def capture_screenshot(driver: WebDriver, test_name: str) -> str | None:
        """Save a screenshot for ``test_name`` and return its path (or None on failure)."""
        screenshots_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "screenshots")
        os.makedirs(screenshots_dir, exist_ok=True)

        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(test_name)).strip("_") or "screenshot"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(screenshots_dir, f"{safe_name}_{timestamp}.png")

        try:
            driver.save_screenshot(filepath)
            return filepath
        except Exception as exc:
            logger.warning("Failed to capture screenshot for %s: %s", safe_name, exc)
            return None
