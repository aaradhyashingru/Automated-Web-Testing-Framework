"""WebDriver creation with Selenium Manager first and webdriver-manager fallback.

Supported targets:
- local Chrome / Edge / Firefox (Selenium Manager resolves the driver binary)
- remote Selenium Grid via ``grid_url`` / ``GRID_URL``

Every driver is returned with implicit wait disabled: the page layer relies on
explicit waits only.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import cast

from selenium import webdriver
from selenium.common.exceptions import SessionNotCreatedException, WebDriverException
from selenium.webdriver.remote.webdriver import WebDriver

from utilities.settings import SUPPORTED_BROWSERS, Settings

logger = logging.getLogger("qa.DriverFactory")


def _needs_no_sandbox(settings: Settings) -> bool:
    """Enable --no-sandbox only when explicitly requested or inside a Linux container."""
    if settings.container_no_sandbox:
        return True
    return sys.platform.startswith("linux") and Path("/.dockerenv").exists()


class DriverFactory:
    """Creates configured WebDriver instances."""

    @staticmethod
    def validate_browser(browser_name: str) -> str:
        name = (browser_name or "").strip().lower()
        if name not in SUPPORTED_BROWSERS:
            raise ValueError(f"Browser '{browser_name}' is not supported. Use {', '.join(SUPPORTED_BROWSERS)}.")
        return name

    @staticmethod
    def _chromium_options(browser: str, settings: Settings) -> webdriver.ChromeOptions | webdriver.EdgeOptions:
        options: webdriver.ChromeOptions | webdriver.EdgeOptions = (
            webdriver.EdgeOptions() if browser == "edge" else webdriver.ChromeOptions()
        )
        downloads = settings.artifacts_dir / "downloads"
        downloads.mkdir(parents=True, exist_ok=True)
        options.add_experimental_option(
            "prefs",
            {
                "download.default_directory": str(downloads),
                "credentials_enable_service": False,
                "profile.password_manager_enabled": False,
                "profile.password_manager_leak_detection": False,
            },
        )

        if settings.headless:
            options.add_argument("--headless=new")
            options.add_argument("--window-size=1920,1080")
            options.add_argument("--disable-gpu")
            if _needs_no_sandbox(settings):
                options.add_argument("--no-sandbox")
                options.add_argument("--disable-dev-shm-usage")
        else:
            options.add_argument("--start-maximized")

        options.add_argument("--disable-notifications")
        options.add_argument("--disable-search-engine-choice-screen")
        return options

    @staticmethod
    def _firefox_options(settings: Settings) -> webdriver.FirefoxOptions:
        options = webdriver.FirefoxOptions()
        if settings.headless:
            options.add_argument("-headless")
        options.set_preference("browser.download.dir", str(settings.artifacts_dir / "downloads"))
        options.set_preference("browser.helperApps.neverAsk.saveToDisk", "application/pdf")
        return options

    @classmethod
    def _build(cls, browser: str, settings: Settings) -> WebDriver:
        if settings.grid_url:
            logger.info("Creating remote %s session on %s", browser, settings.grid_url)
            remote_options = (
                cls._firefox_options(settings) if browser == "firefox" else cls._chromium_options(browser, settings)
            )
            return webdriver.Remote(command_executor=settings.grid_url, options=remote_options)

        if browser == "chrome":
            return webdriver.Chrome(options=cast(webdriver.ChromeOptions, cls._chromium_options(browser, settings)))
        if browser == "edge":
            return webdriver.Edge(options=cast(webdriver.EdgeOptions, cls._chromium_options(browser, settings)))
        return webdriver.Firefox(options=cls._firefox_options(settings))

    @classmethod
    def _build_with_fallback(cls, browser: str, settings: Settings) -> WebDriver:
        try:
            return cls._build(browser, settings)
        except (SessionNotCreatedException, WebDriverException) as exc:
            logger.warning("Selenium Manager failed for %s (%s); falling back to webdriver-manager", browser, exc)
            try:
                return cls._build_legacy(browser, settings)
            except (SessionNotCreatedException, WebDriverException) as legacy_exc:
                logger.error("webdriver-manager fallback also failed for %s: %s", browser, legacy_exc)
                raise RuntimeError(
                    f"Both Selenium Manager and webdriver-manager failed for {browser}. "
                    f"Selenium Manager error: {exc}. Fallback error: {legacy_exc}"
                ) from legacy_exc

    @classmethod
    def _build_legacy(cls, browser: str, settings: Settings) -> WebDriver:
        try:
            from webdriver_manager.chrome import ChromeDriverManager
            from webdriver_manager.firefox import GeckoDriverManager
            from webdriver_manager.microsoft import EdgeChromiumDriverManager
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise RuntimeError(
                "Driver could not be created and webdriver-manager is not installed. "
                "Install it or fix the Selenium Manager failure above."
            ) from exc

        if browser == "chrome":
            chrome_service = webdriver.ChromeService(ChromeDriverManager().install())
            return webdriver.Chrome(
                service=chrome_service,
                options=cast(webdriver.ChromeOptions, cls._chromium_options(browser, settings)),
            )
        if browser == "edge":
            edge_service = webdriver.EdgeService(EdgeChromiumDriverManager().install())
            return webdriver.Edge(
                service=edge_service,
                options=cast(webdriver.EdgeOptions, cls._chromium_options(browser, settings)),
            )
        firefox_service = webdriver.FirefoxService(GeckoDriverManager().install())
        return webdriver.Firefox(service=firefox_service, options=cls._firefox_options(settings))

    @classmethod
    def create(cls, settings: Settings) -> WebDriver:
        """Create a driver for ``settings.browser`` and apply framework timeouts."""
        browser = cls.validate_browser(settings.browser)
        logger.info(
            "Starting %s (headless=%s, grid=%s)",
            browser,
            settings.headless,
            settings.grid_url or "local",
        )
        driver = cls._build_with_fallback(browser, settings)
        cls._configure_timeouts(driver, settings)
        if not settings.headless and not settings.grid_url:
            driver.maximize_window()
        return driver

    @staticmethod
    def _configure_timeouts(driver: WebDriver, settings: Settings) -> None:
        driver.implicitly_wait(0)
        driver.set_page_load_timeout(settings.page_load_timeout)
        driver.set_script_timeout(settings.page_load_timeout)

    @classmethod
    @contextmanager
    def session(cls, settings: Settings) -> Iterator[WebDriver]:
        """Context manager that always quits the driver."""
        driver = cls.create(settings)
        try:
            yield driver
        finally:
            logger.info("Quitting %s session", settings.browser)
            driver.quit()
