import pytest
import allure
from pages.login_page import LoginPage
from pages.inventory_page import InventoryPage
from utilities.config_reader import ConfigReader

@allure.feature("Product Inventory")
class TestProducts:
    
    @pytest.fixture(autouse=True)
    def class_setup(self, setup):
        self.driver = setup
        self.login_page = LoginPage(self.driver)
        self.inventory_page = InventoryPage(self.driver)
        
        config = ConfigReader.read_config()
        self.login_page.login(config["default_user"], config["default_password"])
        self.inventory_page.verify_login_success()

    @pytest.mark.regression
    @allure.story("Add Single Product to Cart")
    def test_add_product(self):
        self.inventory_page.add_product_to_cart("Sauce Labs Backpack")
        assert self.inventory_page.get_cart_item_count() == 1, "Cart item count did not update to 1"

    @pytest.mark.regression
    @allure.story("Remove Product from Cart")
    def test_remove_product(self):
        self.inventory_page.add_product_to_cart("Sauce Labs Bike Light")
        assert self.inventory_page.get_cart_item_count() == 1, "Cart item count did not update to 1"
        
        self.inventory_page.remove_product_from_cart("Sauce Labs Bike Light")
        assert self.inventory_page.get_cart_item_count() == 0, "Cart item count did not update to 0"
