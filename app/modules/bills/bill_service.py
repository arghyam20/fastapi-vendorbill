"""Business logic for uploading, extracting, validating, and listing bills."""

import math

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.helpers.file_upload import validate_and_save_upload
from app.helpers.openai_client import OpenAIClientWrapper
from app.modules.bills.bill_dto import (
    BillListData,
    BillListFilters,
    BillListItem,
    BillSchema,
    BillUploadData,
    PaginationMeta,
)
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

    def __init__(self, db: Session, settings: Settings) -> None:
        self._settings = settings
        self._bill_repository = BillRepository(db)
        self._vendor_service = VendorService(VendorRepository(db))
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
        self, vendor_id: int, bill_file: UploadFile
    ) -> BillUploadData:
        """Validate, store, extract, normalize, validate, and persist a vendor bill."""
        vendor = self._vendor_service.get_vendor_or_fail(vendor_id)
        saved_file = await validate_and_save_upload(bill_file, self._settings)

        doc_content = self._document_reader.read(
            saved_file.file_path, saved_file.category
        )
        ai_result = self._ai_extractor.extract(doc_content)
        bill_schema = self._normalizer.normalize(ai_result.parsed_data)

        is_duplicate = self._bill_repository.exists_duplicate_invoice(
            vendor.id, bill_schema.invoice_number
        )
        validation = self._validator.validate(
            bill_schema,
            is_duplicate=is_duplicate,
            confidence_score=ai_result.confidence_score,
        )

        self._vendor_service.enrich_vendor_if_missing(
            vendor,
            gst_number=bill_schema.vendor_details.gst_number,
            email=bill_schema.vendor_details.email,
            phone=bill_schema.vendor_details.phone,
            address=bill_schema.vendor_details.address,
        )

        error_message = (
            "; ".join(validation.warnings) if validation.warnings else None
        )
        bill = self._bill_repository.create_bill_with_relations(
            vendor_id=vendor.id,
            bill_schema=bill_schema,
            extraction_status=validation.extraction_status,
            review_status=validation.review_status,
            saved_file=saved_file,
            extraction_method=doc_content.extraction_method,
            extracted_text=doc_content.extracted_text,
            raw_ai_response=ai_result.raw_ai_response,
            confidence_score=ai_result.confidence_score,
            error_message=error_message,
        )

        return BillUploadData(
            bill_id=bill.id,
            vendor_id=bill.vendor_id,
            extraction_status=bill.extraction_status,
            review_status=bill.review_status,
            confidence_score=ai_result.confidence_score,
            validation_warnings=validation.warnings,
            **bill_schema.model_dump(),
        )

    def list_bills(self, filters: BillListFilters) -> BillListData:
        """Retrieve paginated standardized bills."""
        bills, total_items = self._bill_repository.list_bills(filters)
        total_pages = (
            math.ceil(total_items / filters.page_size) if total_items > 0 else 0
        )

        items: list[BillListItem] = []
        for bill in bills:
            schema_data = BillSchema.model_validate(bill.normalized_data)
            items.append(
                BillListItem(
                    bill_id=bill.id,
                    vendor_id=bill.vendor_id,
                    extraction_status=bill.extraction_status,
                    review_status=bill.review_status,
                    created_at=bill.created_at,
                    updated_at=bill.updated_at,
                    **schema_data.model_dump(),
                )
            )

        return BillListData(
            items=items,
            pagination=PaginationMeta(
                page=filters.page,
                page_size=filters.page_size,
                total_items=total_items,
                total_pages=total_pages,
            ),
        )
