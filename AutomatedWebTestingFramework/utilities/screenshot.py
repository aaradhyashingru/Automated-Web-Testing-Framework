import os
import re
from datetime import datetime


class ScreenshotUtil:
    @staticmethod
    def capture_screenshot(driver, test_name):
        """
        Captures a screenshot of the current browser window and saves it to the screenshots directory.
        """
        screenshots_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "screenshots")
        os.makedirs(screenshots_dir, exist_ok=True)

        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(test_name)).strip("_") or "screenshot"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{safe_name}_{timestamp}.png"
        filepath = os.path.join(screenshots_dir, filename)

        try:
            driver.save_screenshot(filepath)
            return filepath
        except Exception as e:
            print(f"Failed to capture screenshot: {e}")
            return None
