"""FastAPI router for bill upload and bill listing endpoints."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.common.libraries.openai_client import OpenAIClientWrapper
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.modules.bills.controller import BillController
from app.modules.bills.extraction.ai_extractor import AIExtractor
from app.modules.bills.extraction.document_reader import DocumentReader
from app.modules.bills.extraction.excel_extractor import ExcelExtractor
from app.modules.bills.extraction.image_extractor import ImageExtractor
from app.modules.bills.extraction.normalizer import BillNormalizer
from app.modules.bills.extraction.ocr_service import OCRService
from app.modules.bills.extraction.pdf_extractor import PDFExtractor
from app.modules.bills.extraction.validator import BillValidator
from app.modules.bills.repository import BillRepository
from app.modules.bills.schemas import (
    ApiResponse,
    BillListData,
    BillListFilters,
    BillUploadData,
)
from app.modules.bills.service import BillService
from app.modules.vendors.repository import VendorRepository
from app.modules.vendors.service import VendorService

router = APIRouter(prefix="/bills", tags=["Bills"])


def get_bill_controller(
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> BillController:
    """Dependency injection factory assembling the bills HMVC stack."""
    ocr_service = OCRService(settings)
    document_reader = DocumentReader(
        pdf_extractor=PDFExtractor(ocr_service),
        image_extractor=ImageExtractor(ocr_service),
        excel_extractor=ExcelExtractor(),
    )
    ai_extractor = AIExtractor(OpenAIClientWrapper(settings))
    bill_service = BillService(
        settings=settings,
        bill_repository=BillRepository(db),
        vendor_service=VendorService(VendorRepository(db)),
        document_reader=document_reader,
        ai_extractor=ai_extractor,
        normalizer=BillNormalizer(),
        validator=BillValidator(),
    )
    return BillController(bill_service)


@router.post(
    "/upload",
    response_model=ApiResponse[BillUploadData],
    status_code=status.HTTP_201_CREATED,
    summary="Upload vendor bill and extract structured data",
    description=(
        "Upload a vendor bill (PDF, JPG/JPEG, PNG, scanned PDF, handwritten bill, "
        "or Excel .xlsx/.xls), extract invoice data using OCR and OpenAI Vision, "
        "normalize to the common BillSchema, store in MySQL, and return the JSON."
    ),
)
async def upload_bill(
    vendor_id: Annotated[int, Form(..., ge=1, description="ID of the vendor")],
    bill_file: Annotated[UploadFile, File(..., description="Vendor bill document")],
    controller: Annotated[BillController, Depends(get_bill_controller)],
) -> ApiResponse[BillUploadData]:
    return await controller.upload_bill(vendor_id=vendor_id, bill_file=bill_file)


@router.get(
    "",
    response_model=ApiResponse[BillListData],
    status_code=status.HTTP_200_OK,
    summary="List extracted vendor bills",
    description=(
        "Retrieve paginated vendor bills with optional search by invoice number "
        "or vendor name, and filters by vendor_id, processing status, and date range."
    ),
)
def list_bills(
    controller: Annotated[BillController, Depends(get_bill_controller)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    invoice_number: Annotated[str | None, Query()] = None,
    vendor_name: Annotated[str | None, Query()] = None,
    vendor_id: Annotated[int | None, Query(ge=1)] = None,
    processing_status: Annotated[str | None, Query()] = None,
    invoice_date_from: Annotated[date | None, Query()] = None,
    invoice_date_to: Annotated[date | None, Query()] = None,
) -> ApiResponse[BillListData]:
    filters = BillListFilters(
        page=page,
        page_size=page_size,
        invoice_number=invoice_number,
        vendor_name=vendor_name,
        vendor_id=vendor_id,
        processing_status=processing_status,
        invoice_date_from=invoice_date_from,
        invoice_date_to=invoice_date_to,
    )
    return controller.list_bills(filters)
