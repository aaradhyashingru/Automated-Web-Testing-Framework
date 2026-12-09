from selenium.webdriver.common.by import By
from pages.base_page import BasePage

class InventoryPage(BasePage):
    # Locators
    TITLE = (By.CLASS_NAME, "title")
    BURGER_MENU = (By.ID, "react-burger-menu-btn")
    LOGOUT_LINK = (By.ID, "logout_sidebar_link")
    CART_ICON = (By.CLASS_NAME, "shopping_cart_link")
    CART_BADGE = (By.CLASS_NAME, "shopping_cart_badge")

    def __init__(self, driver):
        super().__init__(driver)

    def verify_login_success(self):
        assert self.is_element_visible(self.TITLE), "Inventory page title is not visible, login might have failed"
        assert self.get_text(self.TITLE).lower() == "products", "Page title does not match 'Products'"
        
    def logout(self):
        self.click_element(self.BURGER_MENU)
        self.click_element(self.LOGOUT_LINK)
        
    def add_product_to_cart(self, product_name):
        # Generate locator dynamically based on product name (e.g., 'Sauce Labs Backpack')
        formatted_name = product_name.lower().replace(" ", "-")
        locator = (By.ID, f"add-to-cart-{formatted_name}")
        self.click_element(locator)
        
    def remove_product_from_cart(self, product_name):
        formatted_name = product_name.lower().replace(" ", "-")
        locator = (By.ID, f"remove-{formatted_name}")
        self.click_element(locator)
        
    def get_cart_item_count(self):
        if self.is_element_visible(self.CART_BADGE, timeout=2):
            return int(self.get_text(self.CART_BADGE))
        return 0

    def go_to_cart(self):
        self.click_element(self.CART_ICON)
