from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from utilities.logger import Logger

class BasePage:
    def __init__(self, driver):
        self.driver = driver
        self.logger = Logger.get_logger(self.__class__.__name__)
        # Default wait time can be fetched from config, hardcoding 10s for simplicity in base
        self.wait = WebDriverWait(self.driver, 10)

    def click_element(self, locator):
        try:
            element = self.wait.until(EC.element_to_be_clickable(locator))
            element.click()
            self.logger.info(f"Clicked on element with locator: {locator}")
        except Exception as e:
            self.logger.error(f"Failed to click element: {locator}. Error: {e}")
            raise

    def enter_text(self, locator, text):
        try:
            element = self.wait.until(EC.presence_of_element_located(locator))
            element.clear()
            element.send_keys(text)
            self.logger.info(f"Entered text '{text}' in element with locator: {locator}")
        except Exception as e:
            self.logger.error(f"Failed to enter text in element: {locator}. Error: {e}")
            raise

    def get_text(self, locator):
        try:
            element = self.wait.until(EC.visibility_of_element_located(locator))
            text = element.text
            self.logger.info(f"Got text '{text}' from element with locator: {locator}")
            return text
        except Exception as e:
            self.logger.error(f"Failed to get text from element: {locator}. Error: {e}")
            raise

    def is_element_visible(self, locator, timeout=10):
        try:
            WebDriverWait(self.driver, timeout).until(EC.visibility_of_element_located(locator))
            self.logger.info(f"Element is visible: {locator}")
            return True
        except:
            self.logger.info(f"Element is not visible: {locator}")
            return False
