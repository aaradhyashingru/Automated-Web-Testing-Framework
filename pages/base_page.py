"""Base page object: explicit waits, resilient interactions, masked logging."""

from __future__ import annotations

import sys
from collections.abc import Sequence

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    ElementNotInteractableException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support.ui import WebDriverWait

from utilities.logger import Logger
from utilities.settings import Settings, get_settings
from utilities.waits import wait_any_visible, wait_clickable, wait_present, wait_until, wait_visible

Locator = tuple[str, str]


class BasePage:
    """Common behaviour for all page objects (no implicit waits, no time.sleep)."""

    def __init__(self, driver: WebDriver, settings: Settings | None = None) -> None:
        self.driver = driver
        self.settings = settings or get_settings()
        self.logger = Logger.get_logger(self.__class__.__name__)
        self.wait = WebDriverWait(self.driver, self.settings.explicit_wait)

    # ------------------------------------------------------------------ finds
    def find(self, locator: Locator, timeout: float | None = None) -> WebElement:
        wait_timeout = self.settings.explicit_wait if timeout is None else timeout
        return wait_visible(self.driver, locator, wait_timeout)

    def find_all(self, locator: Locator) -> list[WebElement]:
        return list(self.driver.find_elements(*locator))

    def exists(self, locator: Locator) -> bool:
        return bool(self.driver.find_elements(*locator))

    # ------------------------------------------------------------- interactions
    def click_element(self, locator: Locator, retries: int = 2, allow_js_fallback: bool = False) -> None:
        """Click an element, retrying transient interception/staleness via explicit waits.

        JavaScript click bypasses hit-testing and is disabled by default so genuine
        overlay bugs fail tests instead of producing false passes.
        """
        last_error: Exception | None = None
        for attempt in range(1, retries + 1):
            try:
                element = wait_clickable(self.driver, locator, self.settings.explicit_wait)
                self._scroll_into_view(element)
                element.click()
                self.logger.info("Clicked %s", locator)
                return
            except (
                StaleElementReferenceException,
                ElementClickInterceptedException,
                ElementNotInteractableException,
            ) as exc:
                last_error = exc
                self.logger.info("Click retry %s/%s for %s (%s)", attempt, retries, locator, type(exc).__name__)
            except TimeoutException as exc:
                last_error = exc
                break

        if allow_js_fallback:
            element = wait_present(self.driver, locator, self.settings.explicit_wait)
            self._scroll_into_view(element)
            self.driver.execute_script("arguments[0].click();", element)
            self.logger.info("Clicked %s via explicit JavaScript fallback", locator)
            return

        self.logger.error("Failed to click element: %s", locator)
        if last_error is not None:
            raise last_error
        raise TimeoutException(f"Failed to click element: {locator}")

    def enter_text(self, locator: Locator, text: str, mask: bool = False, clear: bool = True) -> None:
        element = self.find(locator)
        if clear:
            select_all = Keys.COMMAND if sys.platform == "darwin" else Keys.CONTROL
            element.send_keys(select_all, "a")
            element.send_keys(Keys.BACKSPACE)
        if text:
            element.send_keys(str(text))
        display = "********" if mask and text else text
        self.logger.info("Entered text '%s' in element with locator: %s", display, locator)

    def get_text(self, locator: Locator) -> str:
        text = self.find(locator).text
        self.logger.info("Got text %r from element with locator: %s", text, locator)
        return text

    def get_attribute(self, locator: Locator, attribute: str) -> str | None:
        """Get an attribute value from an element."""
        value = self.find(locator).get_attribute(attribute)
        self.logger.info("Got attribute %s=%r from element with locator: %s", attribute, value, locator)
        return value

    def is_visible(self, locator: Locator, timeout: float = 2) -> bool:
        try:
            wait_visible(self.driver, locator, timeout)
            self.logger.info("Element is visible: %s", locator)
            return True
        except TimeoutException:
            self.logger.info("Element is not visible: %s", locator)
            return False

    def wait_for_any_visible(self, locators: Sequence[Locator], timeout: float | None = None) -> Locator:
        return wait_any_visible(
            self.driver,
            list(locators),
            self.settings.explicit_wait if timeout is None else timeout,
        )

    # ------------------------------------------------------------------ tables
    def get_row_texts(self, table_locator: Locator, retries: int = 2) -> list[str]:
        for attempt in range(retries):
            try:
                return [
                    " | ".join(part.strip() for part in row.text.splitlines() if part.strip())
                    for row in self.find_all(table_locator)
                ]
            except StaleElementReferenceException:
                if attempt == retries - 1:
                    raise
                self.logger.info("Row went stale while reading table %s; retrying", table_locator)
        return []

    def search_and_wait_for_results(
        self,
        input_locator: Locator,
        button_locator: Locator,
        query: str,
        table_locator: Locator,
        empty_locator: Locator,
        loader_locator: Locator | None = None,
        timeout: float | None = None,
    ) -> None:
        """Fill a search box, submit, and wait until results deterministically match or empty."""
        wait_timeout = self.settings.explicit_wait if timeout is None else timeout
        try:
            wait_any_visible(self.driver, [table_locator, empty_locator], timeout=min(5, wait_timeout))
        except TimeoutException:
            self.logger.info("Results container not visible before searching; continuing")

        self.enter_text(input_locator, query)
        self.click_element(button_locator)

        def results_updated(driver: WebDriver) -> bool:
            if loader_locator and driver.find_elements(*loader_locator):
                return False
            if driver.find_elements(*empty_locator):
                return True
            rows = driver.find_elements(*table_locator)
            if not rows:
                return False
            try:
                current = [" | ".join(part.strip() for part in row.text.splitlines() if part.strip()) for row in rows]
            except StaleElementReferenceException:
                return False
            return any(query.lower() in row.lower() for row in current)

        try:
            wait_until(
                self.driver,
                results_updated,
                timeout=wait_timeout,
                message=f"Search results for {query!r} did not update",
            )
        except TimeoutException:
            self.logger.warning("Search results did not match query %r within %.1fs", query, wait_timeout)

    # ------------------------------------------------------------------ helpers
    def _scroll_into_view(self, element: WebElement) -> None:
        try:
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
        except Exception:  # pragma: no cover - scroll failures are non-fatal
            self.logger.debug("scrollIntoView failed for %s", element)
