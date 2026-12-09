import pytest
import os
import allure
from utilities.config_reader import ConfigReader
from utilities.driver_factory import DriverFactory
from utilities.screenshot import ScreenshotUtil
from utilities.logger import Logger

# Fixture to initialize and quit the driver
@pytest.fixture(scope="function")
def setup(request):
    logger = Logger.get_logger("SetupFixture")
    config = ConfigReader.read_config()
    
    browser = config.get("browser", "chrome")
    headless = config.get("headless", False)
    base_url = config.get("base_url")
    implicit_wait = config.get("implicit_wait", 10)
    
    logger.info(f"Initializing {browser} driver. Headless: {headless}")
    driver = DriverFactory.get_driver(browser, headless)

    try:
        driver.implicitly_wait(implicit_wait)
        logger.info(f"Navigating to {base_url}")
        driver.get(base_url)

        # Attach driver to the test class if it's a class-based test
        if request.cls is not None:
            request.cls.driver = driver

        yield driver
    finally:
        logger.info("Quitting driver.")
        driver.quit()

# Hook to capture screenshot on failure
@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    if report.when in ("setup", "call") and report.failed:
        logger = Logger.get_logger("pytest_runtest_makereport")
        logger.error(f"Test failed ({report.when}): {item.name}")

        # Get driver from fixture
        driver = item.funcargs.get("setup")
        if driver:
            screenshot_path = ScreenshotUtil.capture_screenshot(driver, item.name)
            if screenshot_path:
                logger.info(f"Screenshot saved to {screenshot_path}")
                # Attach to Allure report
                allure.attach.file(
                    source=screenshot_path,
                    name=f"Screenshot_{item.name}",
                    attachment_type=allure.attachment_type.PNG
                )
