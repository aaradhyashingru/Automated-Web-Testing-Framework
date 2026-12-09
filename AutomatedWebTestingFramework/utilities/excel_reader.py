import openpyxl


class ExcelReader:
    @staticmethod
    def get_data(filepath, sheet_name):
        """
        Reads data from an Excel file and returns it as a list of dictionaries.
        """
        data_list = []
        workbook = None
        try:
            workbook = openpyxl.load_workbook(filepath)
            sheet = workbook[sheet_name]

            # Assuming first row is headers
            headers = [cell.value for cell in sheet[1]]

            for row in sheet.iter_rows(min_row=2, values_only=True):
                if any(row):  # Check if row is not completely empty
                    row_data = {
                        headers[i]: (row[i] if i < len(row) else None)
                        for i in range(len(headers))
                        if headers[i] is not None
                    }
                    data_list.append(row_data)
            return data_list
        except Exception as e:
            print(f"Error reading Excel file: {e}")
            return []
        finally:
            if workbook is not None:
                workbook.close()
