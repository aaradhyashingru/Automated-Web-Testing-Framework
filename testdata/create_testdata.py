import openpyxl
import os

def create_login_testdata():
    """
    Creates an Excel file with test data for data-driven testing.
    """
    filepath = os.path.join(os.path.dirname(__file__), "login.xlsx")
    
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "LoginData"
    
    # Headers
    headers = ["Username", "Password", "Expected Result"]
    sheet.append(headers)
    
    # Test Data Rows
    data = [
        ["standard_user", "secret_sauce", "Pass"],
        ["locked_out_user", "secret_sauce", "Fail"],
        ["invalid_user", "invalid_pass", "Fail"],
        ["", "secret_sauce", "Fail"],
        ["standard_user", "", "Fail"]
    ]
    
    for row in data:
        sheet.append(row)
        
    workbook.save(filepath)
    print(f"Test data generated at: {filepath}")

if __name__ == "__main__":
    create_login_testdata()
