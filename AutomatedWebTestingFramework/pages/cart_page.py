from selenium.webdriver.common.by import By
from pages.base_page import BasePage

class CartPage(BasePage):
    # Locators
    TITLE = (By.CLASS_NAME, "title")
    CHECKOUT_BUTTON = (By.ID, "checkout")
    CART_ITEM_NAME = (By.CLASS_NAME, "inventory_item_name")

    def __init__(self, driver):
        super().__init__(driver)

    def verify_cart_page(self):
        assert self.is_element_visible(self.TITLE), "Cart page title is not visible"
        assert self.get_text(self.TITLE).lower() == "your cart", "Page title does not match 'Your Cart'"
        
    def get_product_names_in_cart(self):
        # We need a custom wait and find_elements for this, using driver directly or a helper
        self.wait.until(lambda d: d.find_elements(*self.CART_ITEM_NAME) or True)
        elements = self.driver.find_elements(*self.CART_ITEM_NAME)
        return [elem.text for elem in elements]
        
    def remove_product(self, product_name):
        formatted_name = product_name.lower().replace(" ", "-")
        locator = (By.ID, f"remove-{formatted_name}")
        self.click_element(locator)

    def go_to_checkout(self):
        self.click_element(self.CHECKOUT_BUTTON)
