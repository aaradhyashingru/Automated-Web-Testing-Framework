"""Offline unit tests for the driver factory and base page behaviour."""

from __future__ import annotations

import logging
from unittest.mock import MagicMock

import pytest
from selenium.common.exceptions import ElementClickInterceptedException

from pages.base_page import BasePage
from utilities.driver_factory import DriverFactory
from utilities.settings import Settings, configure_settings, reset_settings

pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def settings() -> None:
    reset_settings()
    configure_settings(
        Settings(
            base_url="https://example.com/",
            default_user="unit_user",
            default_password="unit_pass",
        )
    )
    yield
    reset_settings()


class TestDriverFactory:
    def test_unsupported_browser_rejected(self) -> None:
        with pytest.raises(ValueError, match="not supported"):
            DriverFactory.validate_browser("safari")

    def test_browser_name_is_normalised(self) -> None:
        assert DriverFactory.validate_browser("Chrome") == "chrome"

    def test_chrome_headless_options(self) -> None:
        options = DriverFactory._chromium_options(
            "chrome", Settings(base_url="https://example.com/", headless=True, default_user="u", default_password="p")
        )
        assert "--headless=new" in options.arguments
        assert "--window-size=1920,1080" in options.arguments
        prefs = options.experimental_options.get("prefs", {})
        assert prefs.get("credentials_enable_service") is False

    def test_edge_options_use_edge_class(self) -> None:
        from selenium.webdriver.edge.options import Options as EdgeOptions

        options = DriverFactory._chromium_options(
            "edge",
            Settings(base_url="https://example.com/", default_user="u", default_password="p"),
        )
        assert isinstance(options, EdgeOptions)

    def test_firefox_headless_options(self) -> None:
        options = DriverFactory._firefox_options(
            Settings(base_url="https://example.com/", headless=True, default_user="u", default_password="p")
        )
        assert "-headless" in options.arguments


class TestBasePage:
    def test_enter_text_masks_passwords(self, caplog: pytest.LogCaptureFixture) -> None:
        driver = MagicMock()
        element = MagicMock()
        page = BasePage(driver)
        page.wait = MagicMock()
        page.wait.until.return_value = element

        with caplog.at_level(logging.INFO, logger="qa.BasePage"):
            page.enter_text(("name", "password"), "SuperSecret123", mask=True)

        assert "SuperSecret123" not in caplog.text
        assert "********" in caplog.text
        element.send_keys.assert_called()

    def test_enter_text_clears_then_types(self) -> None:
        driver = MagicMock()
        element = MagicMock()
        page = BasePage(driver)
        page.wait = MagicMock()
        page.wait.until.return_value = element

        page.enter_text(("name", "username"), "admin")

        assert element.send_keys.call_count == 3  # Ctrl+A, Backspace, text

    def test_click_falls_back_to_javascript(self) -> None:
        driver = MagicMock()
        element = MagicMock()
        element.click.side_effect = ElementClickInterceptedException("covered")
        page = BasePage(driver)
        page.wait = MagicMock()
        page.wait.until.return_value = element

        page.click_element(("css selector", "#save"), retries=1)

        driver.execute_script.assert_any_call("arguments[0].click();", element)

    def test_is_visible_returns_false_on_timeout(self) -> None:
        from selenium.common.exceptions import NoSuchElementException

        driver = MagicMock()
        driver.find_element.side_effect = NoSuchElementException("not found")
        page = BasePage(driver)

        assert page.is_visible(("css selector", "#nope"), timeout=0.1) is False

    def test_row_texts_are_normalised(self) -> None:
        driver = MagicMock()
        first, second = MagicMock(), MagicMock()
        first.text = "Alice\nDeveloper"
        second.text = "Bob\nManager"
        driver.find_elements.return_value = [first, second]
        page = BasePage(driver)

        assert page.get_row_texts(("css selector", ".row")) == ["Alice | Developer", "Bob | Manager"]
