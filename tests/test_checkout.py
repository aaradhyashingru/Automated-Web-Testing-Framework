import pytest
import allure
from pages.login_page import LoginPage
from pages.inventory_page import InventoryPage
from pages.cart_page import CartPage
from pages.checkout_page import CheckoutPage
from utilities.config_reader import ConfigReader
from faker import Faker

@allure.feature("Checkout Flow")
class TestCheckout:
    
    @pytest.fixture(autouse=True)
    def class_setup(self, setup):
        self.driver = setup
        self.login_page = LoginPage(self.driver)
        self.inventory_page = InventoryPage(self.driver)
        self.cart_page = CartPage(self.driver)
        self.checkout_page = CheckoutPage(self.driver)
        self.faker = Faker()
        
        config = ConfigReader.read_config()
        self.login_page.login(config["default_user"], config["default_password"])
        self.inventory_page.verify_login_success()

    @pytest.mark.smoke
    @pytest.mark.regression
    @allure.story("End to End Checkout Flow")
    def test_e2e_checkout(self):
        # 1. Add item to cart
        self.inventory_page.add_product_to_cart("Sauce Labs Onesie")
        self.inventory_page.go_to_cart()
        
        # 2. Proceed to checkout
        self.cart_page.go_to_checkout()
        
        # 3. Enter information (Using Faker for random data)
        first_name = self.faker.first_name()
        last_name = self.faker.last_name()
        zip_code = self.faker.zipcode()
        self.checkout_page.enter_checkout_info(first_name, last_name, zip_code)
        
        # 4. Verify overview
        self.checkout_page.verify_checkout_overview()
        
        # 5. Finish and verify
        self.checkout_page.finish_checkout()
        self.checkout_page.verify_order_completion()
