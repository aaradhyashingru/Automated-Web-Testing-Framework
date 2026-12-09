import pytest
import allure
from pages.login_page import LoginPage
from pages.inventory_page import InventoryPage
from pages.cart_page import CartPage
from utilities.config_reader import ConfigReader

@allure.feature("Cart Functionality")
class TestCart:
    
    @pytest.fixture(autouse=True)
    def class_setup(self, setup):
        self.driver = setup
        self.login_page = LoginPage(self.driver)
        self.inventory_page = InventoryPage(self.driver)
        self.cart_page = CartPage(self.driver)
        
        config = ConfigReader.read_config()
        self.login_page.login(config["default_user"], config["default_password"])
        self.inventory_page.verify_login_success()

    @pytest.mark.regression
    @allure.story("Verify items in Cart")
    def test_verify_cart_items(self):
        product_name = "Sauce Labs Fleece Jacket"
        self.inventory_page.add_product_to_cart(product_name)
        self.inventory_page.go_to_cart()
        
        self.cart_page.verify_cart_page()
        cart_items = self.cart_page.get_product_names_in_cart()
        assert product_name in cart_items, f"{product_name} not found in cart"

    @pytest.mark.regression
    @allure.story("Remove item from Cart Page")
    def test_remove_item_from_cart(self):
        product_name = "Sauce Labs Bolt T-Shirt"
        self.inventory_page.add_product_to_cart(product_name)
        self.inventory_page.go_to_cart()
        self.cart_page.verify_cart_page()

        self.cart_page.remove_product(product_name)
        cart_items = self.cart_page.get_product_names_in_cart()
        assert product_name not in cart_items, f"{product_name} was not removed from cart"
