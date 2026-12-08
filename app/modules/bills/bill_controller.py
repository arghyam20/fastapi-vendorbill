"""HTTP controller for bill upload endpoint."""

from typing import Annotated

from fastapi import APIRouter, File, UploadFile, status

from app.core.dependencies import AppSettings
from app.core.response import ApiResponse, api_response
from app.modules.bills.bill_dto import BillUploadData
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
        "normalize to the common BillSchema, and return the JSON."
    ),
)
async def upload_bill(
    settings: AppSettings,
    bill_file: Annotated[UploadFile, File(..., description="Vendor bill document")],
):
    data = await BillService(db=None, settings=settings).upload_and_extract(
        bill_file=bill_file,
    )
    return api_response(
        data,
        message="Bill uploaded and extracted successfully",
        code=status.HTTP_201_CREATED,
    )
