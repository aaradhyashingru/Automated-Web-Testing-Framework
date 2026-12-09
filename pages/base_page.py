from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from utilities.config_reader import ConfigReader
from utilities.logger import Logger


class BasePage:
    def __init__(self, driver):
        self.driver = driver
        self.logger = Logger.get_logger(self.__class__.__name__)
        config = ConfigReader.read_config()
        self.implicit_wait = config.get("implicit_wait", 10)
        self.explicit_wait = config.get("explicit_wait", 10)
        self.wait = WebDriverWait(self.driver, self.explicit_wait)

    def click_element(self, locator):
        for attempt in range(2):
            try:
                element = self.wait.until(EC.element_to_be_clickable(locator))
                self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
                element.click()
                self.logger.info(f"Clicked on element with locator: {locator}")
                return
            except StaleElementReferenceException:
                if attempt == 1:
                    self.logger.error(f"Failed to click element (stale): {locator}")
                    raise
            except Exception as e:
                self.logger.error(f"Failed to click element: {locator}. Error: {e}")
                raise

    def enter_text(self, locator, text, mask=False):
        try:
            element = self.wait.until(EC.visibility_of_element_located(locator))
            element.clear()
            element.send_keys(text)
            logged_text = "********" if mask and text else text
            self.logger.info(f"Entered text '{logged_text}' in element with locator: {locator}")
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

    def is_element_visible(self, locator, timeout=None):
        wait_time = self.explicit_wait if timeout is None else timeout
        self.driver.implicitly_wait(0)
        try:
            WebDriverWait(self.driver, wait_time).until(EC.visibility_of_element_located(locator))
            self.logger.info(f"Element is visible: {locator}")
            return True
        except TimeoutException:
            self.logger.info(f"Element is not visible: {locator}")
            return False
        finally:
            self.driver.implicitly_wait(self.implicit_wait)

    def get_elements(self, locator):
        self.driver.implicitly_wait(0)
        try:
            return self.driver.find_elements(*locator)
        finally:
            self.driver.implicitly_wait(self.implicit_wait)
