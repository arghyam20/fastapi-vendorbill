"""Unified document reader dispatching to PDF, Image, or Excel extractors."""

from dataclasses import dataclass

from app.common.constants.bill_constants import DocumentCategory
from app.core.exceptions import ExtractionError
from app.modules.bills.extraction.excel_extractor import ExcelExtractor
from app.modules.bills.extraction.image_extractor import ImageExtractor
from app.modules.bills.extraction.pdf_extractor import PDFExtractor


@dataclass
class DocumentContent:
    """Extracted raw text and/or visual page images from a vendor bill."""

    extracted_text: str
    images_base64: list[str]
    extraction_method: str


class DocumentReader:
    """Reads PDF, Image, and Excel documents into a uniform extraction payload."""

    def __init__(
        self,
        pdf_extractor: PDFExtractor,
        image_extractor: ImageExtractor,
        excel_extractor: ExcelExtractor,
    ) -> None:
        self._pdf_extractor = pdf_extractor
        self._image_extractor = image_extractor
        self._excel_extractor = excel_extractor

    def read(self, file_path: str, category: DocumentCategory) -> DocumentContent:
        if category == DocumentCategory.PDF:
            result = self._pdf_extractor.extract(file_path)
            method = (
                "pymupdf_ocr_vision" if result.is_scanned else "pymupdf_text_vision"
            )
            return DocumentContent(
                extracted_text=result.text,
                images_base64=result.images_base64,
                extraction_method=method,
            )

        if category == DocumentCategory.IMAGE:
            result = self._image_extractor.extract(file_path)
            return DocumentContent(
                extracted_text=result.text,
                images_base64=result.images_base64,
                extraction_method="ocr_vision",
            )

        if category == DocumentCategory.EXCEL:
            text = self._excel_extractor.extract(file_path)
            return DocumentContent(
                extracted_text=text,
                images_base64=[],
                extraction_method="openpyxl",
            )

        raise ExtractionError(f"Unsupported document category: {category}")
