"""Offline unit tests for the driver factory and page objects."""

from __future__ import annotations

import logging
from unittest.mock import MagicMock

import pytest
from selenium.common.exceptions import ElementClickInterceptedException, NoSuchElementException, WebDriverException
from selenium.webdriver.common.keys import Keys

from pages.base_page import BasePage
from pages.dashboard_page import DashboardPage
from pages.pim_page import PimPage
from utilities.driver_factory import DriverFactory, _needs_no_sandbox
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

    def test_chrome_headless_no_sandbox_only_when_needed(self, monkeypatch: pytest.MonkeyPatch) -> None:
        local = Settings(base_url="https://example.com/", headless=True, default_user="u", default_password="p")
        monkeypatch.setattr("utilities.driver_factory.sys.platform", "win32")
        assert _needs_no_sandbox(local) is False
        options = DriverFactory._chromium_options("chrome", local)
        assert "--headless=new" in options.arguments
        assert "--no-sandbox" not in options.arguments
        prefs = options.experimental_options.get("prefs", {})
        assert prefs.get("credentials_enable_service") is False

        container = local.with_overrides(container_no_sandbox=True)
        assert _needs_no_sandbox(container) is True
        container_opts = DriverFactory._chromium_options("chrome", container)
        assert "--no-sandbox" in container_opts.arguments
        assert "--disable-dev-shm-usage" in container_opts.arguments

    def test_edge_and_firefox_options(self) -> None:
        from selenium.webdriver.edge.options import Options as EdgeOptions

        s = Settings(base_url="https://example.com/", headless=True, default_user="u", default_password="p")
        assert isinstance(DriverFactory._chromium_options("edge", s), EdgeOptions)
        assert "-headless" in DriverFactory._firefox_options(s).arguments

    def test_create_configures_timeouts_and_session_quits(self, monkeypatch: pytest.MonkeyPatch) -> None:
        fake_driver = MagicMock()
        monkeypatch.setattr(DriverFactory, "_build", classmethod(lambda cls, b, s: fake_driver))
        s = Settings(base_url="https://example.com/", headless=False, default_user="u", default_password="p")

        with DriverFactory.session(s) as drv:
            assert drv is fake_driver
        fake_driver.implicitly_wait.assert_called_with(0)
        fake_driver.set_page_load_timeout.assert_called_with(s.page_load_timeout)
        fake_driver.maximize_window.assert_called_once()
        fake_driver.quit.assert_called_once()

    def test_fallback_called_when_selenium_manager_fails(self, monkeypatch: pytest.MonkeyPatch) -> None:
        fallback_driver = MagicMock()

        def fail_build(cls, b, s):
            raise WebDriverException("boom")

        monkeypatch.setattr(DriverFactory, "_build", classmethod(fail_build))
        monkeypatch.setattr(DriverFactory, "_build_legacy", classmethod(lambda cls, b, s: fallback_driver))
        s = Settings(base_url="https://example.com/", headless=True, default_user="u", default_password="p")
        assert DriverFactory.create(s) is fallback_driver


class TestBasePage:
    def test_enter_text_masks_passwords(self, caplog: pytest.LogCaptureFixture) -> None:
        driver = MagicMock()
        element = MagicMock()
        element.is_displayed.return_value = True
        driver.find_element.return_value = element
        page = BasePage(driver)

        with caplog.at_level(logging.INFO, logger="qa.BasePage"):
            page.enter_text(("name", "password"), "SuperSecret123", mask=True)

        assert "SuperSecret123" not in caplog.text
        assert "********" in caplog.text

    def test_enter_text_uses_command_on_macos(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr("pages.base_page.sys.platform", "darwin")
        driver = MagicMock()
        element = MagicMock()
        element.is_displayed.return_value = True
        driver.find_element.return_value = element
        page = BasePage(driver)

        page.enter_text(("name", "username"), "admin")
        first_call = element.send_keys.call_args_list[0]
        assert first_call.args[0] == Keys.COMMAND

    def test_click_raises_on_interception_by_default(self, monkeypatch: pytest.MonkeyPatch) -> None:
        driver = MagicMock()
        element = MagicMock()
        element.click.side_effect = ElementClickInterceptedException("covered")
        monkeypatch.setattr("pages.base_page.wait_clickable", lambda d, loc, t: element)
        page = BasePage(driver)

        with pytest.raises(ElementClickInterceptedException):
            page.click_element(("css selector", "#save"), retries=1)

    def test_click_js_fallback_only_when_opted_in(self, monkeypatch: pytest.MonkeyPatch) -> None:
        driver = MagicMock()
        element = MagicMock()
        element.click.side_effect = ElementClickInterceptedException("covered")
        monkeypatch.setattr("pages.base_page.wait_clickable", lambda d, loc, t: element)
        monkeypatch.setattr("pages.base_page.wait_present", lambda d, loc, t: element)
        page = BasePage(driver)

        page.click_element(("css selector", "#save"), retries=1, allow_js_fallback=True)
        driver.execute_script.assert_any_call("arguments[0].click();", element)

    def test_is_visible_returns_false_on_timeout(self) -> None:
        driver = MagicMock()
        driver.find_element.side_effect = NoSuchElementException("not found")
        assert BasePage(driver).is_visible(("css selector", "#nope"), timeout=0.1) is False

    def test_row_texts_are_normalised(self) -> None:
        driver = MagicMock()
        first, second = MagicMock(), MagicMock()
        first.text = "Alice\nDeveloper"
        second.text = "Bob\nManager"
        driver.find_elements.return_value = [first, second]
        assert BasePage(driver).get_row_texts(("css selector", ".row")) == ["Alice | Developer", "Bob | Manager"]


class TestPageObjects:
    def test_dashboard_navigate_quotes_apostrophe(self, monkeypatch: pytest.MonkeyPatch) -> None:
        driver = MagicMock()
        driver.current_url = "https://example.com/web/index.php/o'brien/index"
        clicked_locators: list[tuple[str, str]] = []
        page = DashboardPage(driver)
        monkeypatch.setattr(page, "click_element", lambda loc: clicked_locators.append(loc))
        page.navigate_to("O'Brien")
        assert clicked_locators == [("xpath", '//span[normalize-space()="O\'Brien"]')]

    def test_pim_delete_employee_by_id_matches_exact_cell(self, monkeypatch: pytest.MonkeyPatch) -> None:
        driver = MagicMock()
        wrong_row, right_row = MagicMock(), MagicMock()
        wrong_cell, right_cell = MagicMock(), MagicMock()
        wrong_cell.text = "12345"
        right_cell.text = "1234"
        wrong_row.find_elements.return_value = [wrong_cell]
        right_row.find_elements.return_value = [right_cell]
        driver.find_elements.return_value = [wrong_row, right_row]

        deleted: list[MagicMock] = []
        page = PimPage(driver)
        monkeypatch.setattr(page, "search_employee_by_id", lambda emp_id: None)
        monkeypatch.setattr(page, "_delete_row", lambda row: deleted.append(row))

        assert page.delete_employee_by_id("1234") is True
        assert deleted == [right_row]
