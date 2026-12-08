"""Business logic for uploading, extracting, and validating bills."""

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.helpers.file_upload import validate_and_save_upload
from app.helpers.openai_client import OpenAIClientWrapper
from app.modules.bills.bill_dto import BillUploadData
from app.modules.bills.bill_repository import BillRepository
from app.modules.bills.extraction.ai_extractor import AIExtractor
from app.modules.bills.extraction.document_reader import DocumentReader
from app.modules.bills.extraction.excel_extractor import ExcelExtractor
from app.modules.bills.extraction.image_extractor import ImageExtractor
from app.modules.bills.extraction.normalizer import BillNormalizer
from app.modules.bills.extraction.ocr_service import OCRService
from app.modules.bills.extraction.pdf_extractor import PDFExtractor
from app.modules.bills.extraction.validator import BillValidator
from app.modules.vendors.vendor_repository import VendorRepository
from app.modules.vendors.vendor_service import VendorService


class BillService:
    """Orchestrates the end-to-end bill extraction and listing workflows."""

    def __init__(self, db: Session | None, settings: Settings) -> None:
        self._settings = settings
        self._bill_repository = BillRepository(db) if db is not None else None
        self._vendor_service = (
            VendorService(VendorRepository(db)) if db is not None else None
        )
        ocr_service = OCRService(settings)
        self._document_reader = DocumentReader(
            pdf_extractor=PDFExtractor(ocr_service),
            image_extractor=ImageExtractor(ocr_service),
            excel_extractor=ExcelExtractor(),
        )
        self._ai_extractor = AIExtractor(OpenAIClientWrapper(settings))
        self._normalizer = BillNormalizer()
        self._validator = BillValidator()

    async def upload_and_extract(
        self, bill_file: UploadFile
    ) -> BillUploadData:
        """Validate, extract, normalize, and validate a vendor bill without DB storage."""
        saved_file = await validate_and_save_upload(bill_file, self._settings)

        doc_content = self._document_reader.read(
            saved_file.file_path, saved_file.category
        )
        ai_result = self._ai_extractor.extract(doc_content)
        bill_schema = self._normalizer.normalize(ai_result.parsed_data)

        validation = self._validator.validate(
            bill_schema,
            is_duplicate=False,
            confidence_score=ai_result.confidence_score,
        )

        return BillUploadData(
            bill_id=None,
            extraction_status=validation.extraction_status,
            review_status=validation.review_status,
            confidence_score=ai_result.confidence_score,
            validation_warnings=validation.warnings,
            **bill_schema.model_dump(),
        )
