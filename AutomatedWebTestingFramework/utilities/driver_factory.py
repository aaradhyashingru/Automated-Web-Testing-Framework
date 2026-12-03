from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.edge.service import Service as EdgeService
from webdriver_manager.chrome import ChromeDriverManager
from webdriver_manager.firefox import GeckoDriverManager
from webdriver_manager.microsoft import EdgeChromiumDriverManager


class DriverFactory:
    @staticmethod
    def _create_chromium_driver(driver_cls, service_cls, manager_cls, options_cls, headless, prefs=None):
        options = options_cls()
        if prefs:
            options.add_experimental_option("prefs", prefs)
        if headless:
            options.add_argument("--headless=new")
            options.add_argument("--window-size=1920,1080")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
        else:
            options.add_argument("--start-maximized")

        try:
            service = service_cls(manager_cls().install())
            return driver_cls(service=service, options=options)
        except Exception:
            return driver_cls(options=options)

    @staticmethod
    def get_driver(browser_name, headless=False):
        browser_name = browser_name.lower()

        if browser_name == "chrome":
            chrome_prefs = {
                "credentials_enable_service": False,
                "profile.password_manager_enabled": False,
                "profile.password_manager_leak_detection": False,
            }
            return DriverFactory._create_chromium_driver(
                webdriver.Chrome, ChromeService, ChromeDriverManager, webdriver.ChromeOptions, headless, chrome_prefs
            )

        if browser_name == "edge":
            return DriverFactory._create_chromium_driver(
                webdriver.Edge, EdgeService, EdgeChromiumDriverManager, webdriver.EdgeOptions, headless
            )

        if browser_name == "firefox":
            options = webdriver.FirefoxOptions()
            if headless:
                options.add_argument("-headless")
            try:
                service = FirefoxService(GeckoDriverManager().install())
                driver = webdriver.Firefox(service=service, options=options)
            except Exception:
                driver = webdriver.Firefox(options=options)

            if headless:
                driver.set_window_size(1920, 1080)
            else:
                driver.maximize_window()
            return driver

        raise ValueError(f"Browser '{browser_name}' is not supported. Use chrome, firefox, or edge.")
