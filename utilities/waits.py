"""Explicit-wait helpers and locator utilities.

The framework never uses implicit waits. Every synchronisation point is an
explicit, intent-revealing condition with a bounded timeout.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, cast

from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

Locator = tuple[str, str]

DEFAULT_TIMEOUT = 15
DEFAULT_POLL = 0.15


def xpath_literal(value: str) -> str:
    """Safely quote an arbitrary string for use inside an XPath expression."""
    if "'" not in value:
        return f"'{value}'"
    if '"' not in value:
        return f'"{value}"'
    parts = value.split("'")
    segments = [f"'{part}'" for part in parts]
    return "concat(" + ', "\'", '.join(segments) + ")"


def wait_until(
    driver: WebDriver,
    condition: Callable[[WebDriver], Any],
    timeout: float = DEFAULT_TIMEOUT,
    poll: float = DEFAULT_POLL,
    message: str = "",
) -> Any:
    """Poll ``condition`` until it returns a truthy value or the timeout expires."""
    return WebDriverWait(driver, timeout, poll_frequency=poll).until(condition, message)


def wait_visible(driver: WebDriver, locator: Locator, timeout: float = DEFAULT_TIMEOUT) -> WebElement:
    return cast(
        WebElement,
        wait_until(
            driver,
            EC.visibility_of_element_located(locator),
            timeout,
            message=f"Element not visible: {locator}",
        ),
    )


def wait_present(driver: WebDriver, locator: Locator, timeout: float = DEFAULT_TIMEOUT) -> WebElement:
    return cast(
        WebElement,
        wait_until(
            driver,
            EC.presence_of_element_located(locator),
            timeout,
            message=f"Element not present in DOM: {locator}",
        ),
    )


def wait_clickable(driver: WebDriver, locator: Locator, timeout: float = DEFAULT_TIMEOUT) -> WebElement:
    return cast(
        WebElement,
        wait_until(
            driver,
            EC.element_to_be_clickable(locator),
            timeout,
            message=f"Element not clickable: {locator}",
        ),
    )


def wait_invisible(driver: WebDriver, locator: Locator, timeout: float = DEFAULT_TIMEOUT) -> bool:
    try:
        return bool(wait_until(driver, EC.invisibility_of_element_located(locator), timeout))
    except TimeoutException:
        return False


def wait_count(
    driver: WebDriver,
    locator: Locator,
    minimum: int = 1,
    timeout: float = DEFAULT_TIMEOUT,
) -> list[WebElement]:
    """Wait until at least ``minimum`` matching elements exist, then return them."""

    def _enough(d: WebDriver) -> list[WebElement] | bool:
        elements = d.find_elements(*locator)
        return elements if len(elements) >= minimum else False

    return cast(
        list[WebElement],
        wait_until(
            driver,
            _enough,
            timeout,
            message=f"Expected at least {minimum} elements for {locator}",
        ),
    )


def wait_any_visible(
    driver: WebDriver,
    locators: list[Locator] | tuple[Locator, ...],
    timeout: float = DEFAULT_TIMEOUT,
) -> Locator:
    """Wait until one of ``locators`` is visible and return the winning locator."""

    def _any_visible(d: WebDriver) -> Locator | bool:
        for locator in locators:
            try:
                if d.find_elements(*locator) and d.find_element(*locator).is_displayed():
                    return locator
            except StaleElementReferenceException:
                continue
        return False

    return cast(
        Locator,
        wait_until(
            driver,
            _any_visible,
            timeout,
            message=f"None of the locators became visible: {list(locators)}",
        ),
    )


def wait_for_text(
    driver: WebDriver,
    locator: Locator,
    expected: str,
    timeout: float = DEFAULT_TIMEOUT,
) -> bool:
    return bool(
        wait_until(
            driver,
            EC.text_to_be_present_in_element(locator, expected),
            timeout,
            message=f"Text '{expected}' did not appear in {locator}",
        )
    )


def wait_stable(
    driver: WebDriver,
    locator: Locator,
    timeout: float = DEFAULT_TIMEOUT,
    interval: float = 0.25,
    min_stable_reads: int = 2,
) -> list[str]:
    """Wait until the text of all matching elements stops changing for ``min_stable_reads`` consecutive polls."""
    if min_stable_reads < 2:
        raise ValueError("min_stable_reads must be >= 2")
    deadline_checks: list[list[str]] = []

    def _stable(d: WebDriver) -> bool:
        try:
            current = [element.text.strip() for element in d.find_elements(*locator)]
        except StaleElementReferenceException:
            return False
        deadline_checks.append(current)
        if len(deadline_checks) < min_stable_reads:
            return False
        return all(check == deadline_checks[-1] for check in deadline_checks[-min_stable_reads:])

    wait_until(driver, _stable, timeout, poll=interval, message=f"Content never stabilised: {locator}")
    return deadline_checks[-1]
