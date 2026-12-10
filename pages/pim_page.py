from selenium.webdriver.common.by import By
from pages.base_page import BasePage


class PimPage(BasePage):
    # Locators
    ADD_EMPLOYEE_TAB = (By.XPATH, "//a[text()='Add Employee']")
    EMPLOYEE_LIST_TAB = (By.XPATH, "//a[text()='Employee List']")
    FIRST_NAME_INPUT = (By.NAME, "firstName")
    MIDDLE_NAME_INPUT = (By.NAME, "middleName")
    LAST_NAME_INPUT = (By.NAME, "lastName")
    SAVE_BUTTON = (By.CSS_SELECTOR, "button[type='submit']")
    SEARCH_BUTTON = (By.CSS_SELECTOR, "button[type='submit']")
    TOAST_MESSAGE = (By.CSS_SELECTOR, ".oxd-toast-content")
    PERSONAL_DETAILS_HEADER = (By.XPATH, "//h6[text()='Personal Details']")
    EMPLOYEE_INFO_HEADER = (By.XPATH, "//h5[text()='Employee Information']")
    SEARCH_NAME_INPUT = (By.XPATH, "//label[text()='Employee Name']/../following-sibling::div//input")
    TABLE_ROWS = (By.CSS_SELECTOR, ".oxd-table-card")
    NO_RECORDS_TEXT = (By.XPATH, "//span[text()='No Records Found']")
    FORM_LOADER = (By.CSS_SELECTOR, ".oxd-form-loader")
    DELETE_ICON = (By.CSS_SELECTOR, "i.bi-trash")
    CONFIRM_DELETE_BUTTON = (By.CSS_SELECTOR, "button.oxd-button--label-danger")

    def __init__(self, driver):
        super().__init__(driver)

    def wait_for_loader(self):
        self.driver.implicitly_wait(0)
        try:
            self.wait.until(lambda d: len(d.find_elements(*self.FORM_LOADER)) == 0)
        finally:
            self.driver.implicitly_wait(self.implicit_wait)

    def go_to_add_employee(self):
        self.click_element(self.ADD_EMPLOYEE_TAB)
        self.wait_for_loader()

    def go_to_employee_list(self):
        self.click_element(self.EMPLOYEE_LIST_TAB)
        assert self.is_element_visible(self.EMPLOYEE_INFO_HEADER), "Employee Information header not visible"

    def add_employee(self, first_name, last_name, middle_name=""):
        self.go_to_add_employee()
        self.enter_text(self.FIRST_NAME_INPUT, first_name)
        if middle_name:
            self.enter_text(self.MIDDLE_NAME_INPUT, middle_name)
        self.enter_text(self.LAST_NAME_INPUT, last_name)
        self.click_element(self.SAVE_BUTTON)
        assert self.is_element_visible(self.TOAST_MESSAGE), "Save confirmation toast not visible"
        assert self.is_element_visible(self.PERSONAL_DETAILS_HEADER), "Personal Details page did not load"

    def search_employee_by_name(self, name):
        self.go_to_employee_list()
        self.search_and_wait_for_results(
            self.SEARCH_NAME_INPUT, self.SEARCH_BUTTON, name, self.TABLE_ROWS, self.NO_RECORDS_TEXT
        )

    def get_employee_rows(self):
        return self.get_row_texts(self.TABLE_ROWS)

    def delete_first_employee(self):
        rows = self.get_elements(self.TABLE_ROWS)
        assert rows, "No employee row found to delete"
        trash = rows[0].find_element(*self.DELETE_ICON)
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", trash)
        trash.click()
        self.click_element(self.CONFIRM_DELETE_BUTTON)
        assert self.is_element_visible(self.TOAST_MESSAGE), "Delete confirmation toast not visible"
