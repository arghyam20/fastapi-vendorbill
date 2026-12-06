"""Excel invoice extraction using OpenPyXL."""

from openpyxl import load_workbook

from app.core.exceptions import ExtractionError


class ExcelExtractor:
    """Extracts structured sheet text from Excel (.xlsx) vendor invoices."""

    def extract(self, file_path: str) -> str:
        try:
            workbook = load_workbook(filename=file_path, data_only=True, read_only=True)
        except Exception as exc:
            raise ExtractionError(
                f"Unable to read Excel file (ensure valid .xlsx format): {exc}"
            ) from exc

        sections: list[str] = []
        try:
            for sheet_name in workbook.sheetnames:
                sheet = workbook[sheet_name]
                rows_text: list[str] = []
                for row in sheet.iter_rows(values_only=True):
                    cells = [str(cell).strip() if cell is not None else "" for cell in row]
                    if any(cells):
                        rows_text.append(" | ".join(cells))
                if rows_text:
                    sections.append(f"--- Sheet: {sheet_name} ---\n" + "\n".join(rows_text))
        finally:
            workbook.close()

        extracted = "\n\n".join(sections).strip()
        if not extracted:
            raise ExtractionError("Excel workbook contains no readable data.")
        return extracted
