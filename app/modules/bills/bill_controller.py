"""HTTP controller for bill upload and listing endpoints."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, File, Form, Query, UploadFile, status

from app.core.dependencies import AppSettings, Db
from app.core.response import ApiResponse, api_response
from app.modules.bills.bill_dto import (
    BillListData,
    BillListFilters,
    BillUploadData,
)
from app.modules.bills.bill_service import BillService

router = APIRouter(prefix="/bills", tags=["Bills"])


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
    db: Db,
    settings: AppSettings,
    vendor_id: Annotated[int, Form(..., ge=1, description="ID of the vendor")],
    bill_file: Annotated[UploadFile, File(..., description="Vendor bill document")],
):
    data = await BillService(db, settings).upload_and_extract(vendor_id, bill_file)
    return api_response(
        data,
        message="Bill uploaded and extracted successfully",
        code=status.HTTP_201_CREATED,
    )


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
    db: Db,
    settings: AppSettings,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    invoice_number: Annotated[str | None, Query()] = None,
    vendor_name: Annotated[str | None, Query()] = None,
    vendor_id: Annotated[int | None, Query(ge=1)] = None,
    processing_status: Annotated[str | None, Query()] = None,
    invoice_date_from: Annotated[date | None, Query()] = None,
    invoice_date_to: Annotated[date | None, Query()] = None,
):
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
    data = BillService(db, settings).list_bills(filters)
    return api_response(data, message="Bills retrieved successfully")
