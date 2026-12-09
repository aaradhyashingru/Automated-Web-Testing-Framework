import os
import openpyxl
from dotenv import load_dotenv


def create_login_testdata():
    """
    Creates an Excel file with test data for data-driven testing using environment credentials.
    """
    project_root = os.path.dirname(os.path.dirname(__file__))
    load_dotenv(os.path.join(project_root, ".env"))

    username = os.environ.get("TEST_USERNAME", "")
    password = os.environ.get("TEST_PASSWORD", "")
    locked_user = os.environ.get("LOCKED_USERNAME", "")
    invalid_user = os.environ.get("INVALID_USERNAME", "invalid_user")
    invalid_pass = os.environ.get("INVALID_PASSWORD", "invalid_pass")

    if not username or not password:
        raise ValueError(
            "Missing TEST_USERNAME or TEST_PASSWORD. Copy .env.example to .env and set your credentials."
        )

    filepath = os.path.join(os.path.dirname(__file__), "login.xlsx")

    workbook = openpyxl.Workbook()
    try:
        sheet = workbook.active
        sheet.title = "LoginData"

        headers = ["Username", "Password", "Expected Result"]
        sheet.append(headers)

        data = [
            [username, password, "Pass"],
            [locked_user, password, "Fail"],
            [invalid_user, invalid_pass, "Fail"],
            ["", password, "Fail"],
            [username, "", "Fail"],
        ]

        for row in data:
            sheet.append(row)

        workbook.save(filepath)
        print(f"Test data generated at: {filepath}")
    finally:
        workbook.close()


if __name__ == "__main__":
    create_login_testdata()
