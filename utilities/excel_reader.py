"""Thin Excel reader used by data-driven tests."""

from __future__ import annotations

from typing import Any

import openpyxl

from utilities.logger import Logger

logger = Logger.get_logger("ExcelReader")


class ExcelReader:
    @staticmethod
    def get_data(filepath: str, sheet_name: str) -> list[dict[str, Any]]:
        """Read a worksheet into a list of header-keyed dictionaries."""
        data_list: list[dict[str, Any]] = []
        workbook = None
        try:
            workbook = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
            sheet = workbook[sheet_name]

            rows = sheet.iter_rows(values_only=True)
            header_row = next(rows, None)
            if not header_row:
                return []

            for row in rows:
                if any(cell is not None for cell in row):
                    row_data = {
                        str(header_row[index]): (row[index] if index < len(row) else None)
                        for index in range(len(header_row))
                        if header_row[index] is not None
                    }
                    data_list.append(row_data)
            return data_list
        except FileNotFoundError:
            logger.warning("Excel test data file not found: %s", filepath)
            return []
        except KeyError:
            logger.warning("Worksheet %r not found in %s", sheet_name, filepath)
            return []
        except Exception as exc:
            logger.error("Error reading Excel file %s: %s", filepath, exc)
            return []
        finally:
            if workbook is not None:
                workbook.close()
