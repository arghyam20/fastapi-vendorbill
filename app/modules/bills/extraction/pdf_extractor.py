"""PDF text and page-image extraction using PyMuPDF and OCRService."""

import base64
from dataclasses import dataclass

import pymupdf

from app.core.exceptions import ExtractionError
from app.modules.bills.extraction.ocr_service import OCRService


@dataclass
class PDFExtractionOutput:
    text: str
    images_base64: list[str]
    is_scanned: bool


class PDFExtractor:
    """Extracts embedded text and rendered page images from PDFs (digital & scanned)."""

    MAX_VISION_PAGES = 5
    SPARSE_TEXT_THRESHOLD = 40

    def __init__(self, ocr_service: OCRService) -> None:
        self._ocr_service = ocr_service

    def extract(self, file_path: str) -> PDFExtractionOutput:
        """Read PDF, extract text, and render pages to PNG for OCR/Vision AI."""
        try:
            doc = pymupdf.open(file_path)
        except Exception as exc:
            raise ExtractionError(f"Unable to open PDF document: {exc}") from exc

        extracted_pages: list[str] = []
        images_base64: list[str] = []
        scanned_pages = 0

        try:
            if doc.page_count == 0:
                raise ExtractionError("PDF document contains no pages.")

            for idx, page in enumerate(doc):
                page_text = (page.get_text("text") or "").strip()
                needs_ocr = len(page_text) < self.SPARSE_TEXT_THRESHOLD

                if needs_ocr:
                    scanned_pages += 1

                # Render pages for OCR (if needed) and Vision AI (up to MAX_VISION_PAGES)
                if needs_ocr or idx < self.MAX_VISION_PAGES:
                    pix = page.get_pixmap(dpi=200)
                    png_bytes = pix.tobytes("png")

                    if idx < self.MAX_VISION_PAGES:
                        images_base64.append(base64.b64encode(png_bytes).decode("ascii"))

                    if needs_ocr:
                        ocr_text = self._ocr_service.extract_text(png_bytes)
                        if ocr_text:
                            page_text = f"{page_text}\n{ocr_text}".strip()

                if page_text:
                    extracted_pages.append(f"--- Page {idx + 1} ---\n{page_text}")
        finally:
            doc.close()

        return PDFExtractionOutput(
            text="\n\n".join(extracted_pages).strip(),
            images_base64=images_base64,
            is_scanned=scanned_pages > 0,
        )
