"""Thin Excel reader used by data-driven tests."""

from __future__ import annotations

from typing import Any

import openpyxl


class ExcelReader:
    @staticmethod
    def get_data(filepath: str, sheet_name: str) -> list[dict[str, Any]]:
        """Read a worksheet into a list of header-keyed dictionaries."""
        data_list: list[dict[str, Any]] = []
        workbook = None
        try:
            workbook = openpyxl.load_workbook(filepath)
            sheet = workbook[sheet_name]

            headers = [cell.value for cell in sheet[1]]

            for row in sheet.iter_rows(min_row=2, values_only=True):
                if any(row):
                    row_data = {
                        str(headers[index]): (row[index] if index < len(row) else None)
                        for index in range(len(headers))
                        if headers[index] is not None
                    }
                    data_list.append(row_data)
            return data_list
        except Exception as exc:
            print(f"Error reading Excel file: {exc}")
            return []
        finally:
            if workbook is not None:
                workbook.close()
