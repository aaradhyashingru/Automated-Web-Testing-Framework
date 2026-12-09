from selenium.webdriver.common.by import By
from pages.base_page import BasePage

class CheckoutPage(BasePage):
    # Locators
    FIRST_NAME_INPUT = (By.ID, "first-name")
    LAST_NAME_INPUT = (By.ID, "last-name")
    ZIP_CODE_INPUT = (By.ID, "postal-code")
    CONTINUE_BUTTON = (By.ID, "continue")
    FINISH_BUTTON = (By.ID, "finish")
    COMPLETE_HEADER = (By.CLASS_NAME, "complete-header")
    TOTAL_LABEL = (By.CLASS_NAME, "summary_total_label")

    def __init__(self, driver):
        super().__init__(driver)

    def enter_checkout_info(self, first_name, last_name, zip_code):
        self.enter_text(self.FIRST_NAME_INPUT, first_name)
        self.enter_text(self.LAST_NAME_INPUT, last_name)
        self.enter_text(self.ZIP_CODE_INPUT, zip_code)
        self.click_element(self.CONTINUE_BUTTON)
        
    def verify_checkout_overview(self):
        assert self.is_element_visible(self.TOTAL_LABEL), "Total label not visible on overview page"
        
    def finish_checkout(self):
        self.click_element(self.FINISH_BUTTON)
        
    def verify_order_completion(self):
        assert self.is_element_visible(self.COMPLETE_HEADER), "Order complete header not visible"
        assert self.get_text(self.COMPLETE_HEADER).lower() == "thank you for your order!", "Order complete text mismatch"
