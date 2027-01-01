"""Pytest wiring: settings, driver lifecycle, redacted artifacts and safety gates."""

from __future__ import annotations

import json
import os
import platform
import re
import sys
from collections.abc import Generator, Iterator
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import allure
import pytest
from selenium.common.exceptions import WebDriverException

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from utilities.api_client import OrangeHRMApiClient
from utilities.driver_factory import DriverFactory
from utilities.health_check import check_target_health
from utilities.logger import Logger, configure_logging, redact_secrets
from utilities.screenshot import ScreenshotUtil
from utilities.settings import (
    SUPPORTED_BROWSERS,
    ConfigurationError,
    Settings,
    configure_settings,
    get_settings,
)

LOGGER = Logger.get_logger("conftest")

_HIDDEN_INPUT_RE = re.compile(r'(?is)(<input\b[^>]*type=["\']hidden["\'][^>]*value=["\'])[^"\']*(["\'])')
_TOKEN_ATTR_RE = re.compile(r'(?i)(:token=["\'])[^"\']*(["\'])')


def redact_html(html: str) -> str:
    """Strip hidden input values, CSRF tokens, and registered secrets from HTML."""
    scrubbed = _HIDDEN_INPUT_RE.sub(r"\1REDACTED\2", html)
    scrubbed = _TOKEN_ATTR_RE.sub(r"\1REDACTED\2", scrubbed)
    return redact_secrets(scrubbed)


def sanitize_url(url: str) -> str:
    """Redact query-string values from URLs before attaching to test reports."""
    parts = urlsplit(url)
    if not parts.query:
        return redact_secrets(url)
    redacted_query = urlencode([(key, "REDACTED") for key, _ in parse_qsl(parts.query, keep_blank_values=True)])
    return redact_secrets(urlunsplit((parts.scheme, parts.netloc, parts.path, redacted_query, parts.fragment)))


# --------------------------------------------------------------------- options
def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("framework", "test framework options")
    group.addoption("--browser", action="store", default=None, choices=list(SUPPORTED_BROWSERS))
    group.addoption("--headless", action="store_true", default=None, help="Force headless execution")
    group.addoption("--base-url", action="store", default=None, help="Override the target base URL")
    group.addoption(
        "--run-destructive",
        action="store_true",
        default=None,
        help="Enable tests that create or delete data on the target system",
    )


def cli_overrides(config: pytest.Config) -> dict[str, Any]:
    overrides: dict[str, Any] = {
        "browser": config.getoption("browser"),
        "base_url": config.getoption("base_url"),
    }
    if config.getoption("headless"):
        overrides["headless"] = True
    if config.getoption("run_destructive"):
        overrides["run_destructive"] = True
    return overrides


def destructive_enabled(config: pytest.Config) -> bool:
    return bool(
        config.getoption("run_destructive")
        or os.environ.get("RUN_DESTRUCTIVE", "").strip().lower() in {"1", "true", "yes", "on"}
    )


# ------------------------------------------------------------------- lifecycle
def pytest_configure(config: pytest.Config) -> None:
    configure_logging(os.environ.get("LOG_LEVEL", "INFO"))
    try:
        active = Settings.load(overrides=cli_overrides(config))
    except ConfigurationError as exc:
        LOGGER.warning("Settings unavailable (%s). Driver-backed tests will fail until configured.", exc)
        return
    configure_settings(active)
    # Prune old screenshots using unified artifact policy
    ScreenshotUtil.prune_old_screenshots(active.artifact_policy)
    write_allure_environment(config, active)


def _allure_dir(config: pytest.Config, settings: Settings) -> Path:
    configured = config.getoption("alluredir", default=None)
    return Path(configured) if configured else settings.allure_results_dir


def write_allure_environment(config: pytest.Config, settings: Settings) -> None:
    results_dir = _allure_dir(config, settings)
    results_dir.mkdir(parents=True, exist_ok=True)
    # Keep environment metadata free of local filesystem paths and full host build strings.
    entries = {
        "Browser": settings.browser,
        "Headless": str(settings.headless).lower(),
        "Base.URL": sanitize_url(settings.base_url),
        "Grid": sanitize_url(settings.grid_url) if settings.grid_url else "local",
        "Python": f"{sys.version_info.major}.{sys.version_info.minor}",
        "OS": platform.system(),
    }
    environment_file = results_dir / "environment.properties"
    environment_file.write_text(
        "\n".join(f"{key}={value}" for key, value in entries.items()) + "\n",
        encoding="utf-8",
    )
    categories = [
        {"name": "Product defects", "matchedStatuses": ["failed"]},
        {"name": "Test defects", "matchedStatuses": ["broken"]},
        {"name": "Skipped / gated", "matchedStatuses": ["skipped"]},
    ]
    (results_dir / "categories.json").write_text(json.dumps(categories, indent=2), encoding="utf-8")


# -------------------------------------------------------------------- fixtures
@pytest.fixture(scope="session")
def settings(request: pytest.FixtureRequest) -> Settings:
    config = request.config
    active = Settings.load(overrides=cli_overrides(config))
    configure_settings(active)
    return active


@pytest.fixture
def driver(settings: Settings) -> Iterator[Any]:
    """Fresh browser per test, navigated to the configured base URL."""
    session_driver = DriverFactory.create(settings)
    try:
        session_driver.get(settings.base_url)
        yield session_driver
    finally:
        session_driver.quit()


@pytest.fixture
def auth_driver(driver: Any, settings: Settings) -> Any:
    LoginPage(driver).login(settings.default_user, settings.default_password)
    DashboardPage(driver).verify_login_success()
    return driver


@pytest.fixture
def api_client(settings: Settings) -> Iterator[OrangeHRMApiClient]:
    with OrangeHRMApiClient(
        settings.base_url,
        timeout=settings.api_timeout,
        allow_insecure_http=settings.allow_insecure_http,
    ) as client:
        yield client


@pytest.fixture
def authenticated_api(api_client: OrangeHRMApiClient, settings: Settings) -> OrangeHRMApiClient:
    api_client.login(settings.default_user, settings.default_password)
    return api_client


# --------------------------------------------------------------- safety gates
def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if destructive_enabled(config):
        return
    skip = pytest.mark.skip(reason="destructive test: set RUN_DESTRUCTIVE=1 (or pass --run-destructive) to enable")
    for item in items:
        if "destructive" in item.keywords:
            item.add_marker(skip)


# ------------------------------------------------------------------- reporting
@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[Any]) -> Generator[None, Any, None]:
    outcome = yield
    report: pytest.TestReport = outcome.get_result()

    if report.when not in ("setup", "call") or not report.failed:
        return

    LOGGER.error("Test failed (%s): %s", report.when, item.name)
    funcargs: dict[str, Any] = getattr(item, "funcargs", {})
    browser = funcargs.get("driver")
    if browser is None:
        return

    # Check if driver is still alive before capturing artifacts
    driver_alive = True
    try:
        _ = browser.current_url  # Accessing any property triggers WebDriverException if session dead
    except WebDriverException:
        driver_alive = False
        LOGGER.warning("Driver session already terminated; skipping screenshot/page artifacts for %s", item.name)

    if driver_alive:
        active = get_settings()
        screenshot_path = ScreenshotUtil.capture_screenshot(browser, item.name, active.artifact_policy)
        if screenshot_path:
            LOGGER.info("Screenshot saved to %s", screenshot_path)
            allure.attach.file(
                source=screenshot_path,
                name=f"Screenshot_{item.name}",
                attachment_type=allure.attachment_type.PNG,
            )
        try:
            allure.attach(
                sanitize_url(browser.current_url),
                name=f"CurrentUrl_{item.name}",
                attachment_type=allure.attachment_type.TEXT,
            )
            active = get_settings()
            if active.attach_page_source:
                allure.attach(
                    redact_html(browser.page_source),
                    name=f"PageSource_{item.name}",
                    attachment_type=allure.attachment_type.HTML,
                )
        except Exception as exc:  # pragma: no cover - driver may be dead
            LOGGER.warning("Could not capture page artifacts for %s: %s", item.name, exc)


# ------------------------------------------------------------------- session hooks
def pytest_sessionstart(session: object) -> None:
    """Run pre-flight health check before test collection."""
    from utilities.settings import ConfigurationError, get_settings

    try:
        active = get_settings()
    except ConfigurationError:
        LOGGER.warning("Settings not available; skipping health check")
        return

    try:
        check_target_health(active)
    except Exception as exc:
        # In CI, fail fast. Locally, warn but continue.
        import os
        if os.environ.get("CI"):
            raise
        LOGGER.warning("Health check failed (continuing locally): %s", exc)
