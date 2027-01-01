"""Generate symbolic, secret-free login test data workbook."""

from __future__ import annotations

from pathlib import Path

import openpyxl

DEFAULT_WORKBOOK_PATH = Path(__file__).resolve().parent / "login.xlsx"


def create_login_testdata(filepath: Path | str | None = None) -> Path:
    """Create ``login.xlsx`` using symbolic credential keys (no plaintext passwords on disk)."""
    target = Path(filepath) if filepath is not None else DEFAULT_WORKBOOK_PATH
    target.parent.mkdir(parents=True, exist_ok=True)

    workbook = openpyxl.Workbook()
    try:
        sheet = workbook.active
        assert sheet is not None
        sheet.title = "LoginData"

        sheet.append(["Case", "Username Key", "Password Key", "Expected Result", "Expected Message"])
        rows = [
            ["valid", "valid_user", "valid_pass", "Pass", ""],
            ["invalid_both", "invalid_user", "invalid_pass", "Fail", "Invalid credentials"],
            ["wrong_password", "valid_user", "invalid_pass", "Fail", "Invalid credentials"],
            ["empty_username", "empty", "valid_pass", "Fail", "Required"],
            ["empty_password", "valid_user", "empty", "Fail", "Required"],
        ]
        for row in rows:
            sheet.append(row)

        workbook.save(target)
        return target
    finally:
        workbook.close()


if __name__ == "__main__":
    output = create_login_testdata()
    print(f"Symbolic test data generated at: {output}")
