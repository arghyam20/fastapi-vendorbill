"""Controller layer coordinating HTTP inputs/outputs with BillService."""

from fastapi import UploadFile

from app.modules.bills.schemas import (
    ApiResponse,
    BillListData,
    BillListFilters,
    BillUploadData,
)
from app.modules.bills.service import BillService


class BillController:
    """Coordinates request/response formatting for bill endpoints."""

    def __init__(self, bill_service: BillService) -> None:
        self._bill_service = bill_service

    async def upload_bill(
        self, vendor_id: int, bill_file: UploadFile
    ) -> ApiResponse[BillUploadData]:
        data = await self._bill_service.upload_and_extract(vendor_id, bill_file)
        return ApiResponse(
            success=True,
            message="Bill uploaded and extracted successfully",
            data=data,
        )

    def list_bills(self, filters: BillListFilters) -> ApiResponse[BillListData]:
        data = self._bill_service.list_bills(filters)
        return ApiResponse(
            success=True,
            message="Bills retrieved successfully",
            data=data,
        )
