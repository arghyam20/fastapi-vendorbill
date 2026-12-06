"""Common BillSchema and API request/response schemas."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer


def _serialize_decimal(value: Decimal) -> int | float:
    return int(value) if value == value.to_integral_value() else float(value)


JsonDecimal = Annotated[
    Decimal,
    PlainSerializer(_serialize_decimal, return_type=float, when_used="json"),
]


class VendorDetailsSchema(BaseModel):
    """Standardized vendor details inside BillSchema."""

    vendor_name: str | None = None
    gst_number: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None


class BillItemSchema(BaseModel):
    """Standardized line item inside BillSchema."""

    item_name: str | None = None
    description: str | None = None
    quantity: JsonDecimal | None = None
    unit: str | None = None
    rate: JsonDecimal | None = None
    tax_percentage: JsonDecimal | None = None
    tax_amount: JsonDecimal | None = None
    discount: JsonDecimal = Decimal("0")
    total: JsonDecimal | None = None


class AmountDetailsSchema(BaseModel):
    """Standardized financial summary inside BillSchema."""

    subtotal: JsonDecimal | None = None
    discount: JsonDecimal = Decimal("0")
    tax_amount: JsonDecimal | None = None
    other_charges: JsonDecimal = Decimal("0")
    grand_total: JsonDecimal | None = None
    currency: str = "INR"


class BillSchema(BaseModel):
    """One common BillSchema for every vendor and every document format."""

    vendor_details: VendorDetailsSchema = Field(default_factory=VendorDetailsSchema)
    invoice_number: str | None = None
    invoice_date: str | None = None
    due_date: str | None = None
    po_number: str | None = None
    items: list[BillItemSchema] = Field(default_factory=list)
    amount_details: AmountDetailsSchema = Field(default_factory=AmountDetailsSchema)
    notes: str | None = None


class BillUploadData(BillSchema):
    """Response payload for POST /api/v1/bills/upload."""

    bill_id: int
    vendor_id: int
    extraction_status: str
    review_status: str
    confidence_score: JsonDecimal | None = None
    validation_warnings: list[str] = Field(default_factory=list)


class BillListItem(BillSchema):
    """Standardized bill record returned in GET /api/v1/bills."""

    model_config = ConfigDict(from_attributes=True)

    bill_id: int
    vendor_id: int
    extraction_status: str
    review_status: str
    created_at: datetime
    updated_at: datetime


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total_items: int
    total_pages: int


class BillListData(BaseModel):
    items: list[BillListItem]
    pagination: PaginationMeta


class BillListFilters(BaseModel):
    """Query filters for GET /api/v1/bills."""

    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    invoice_number: str | None = None
    vendor_name: str | None = None
    vendor_id: int | None = Field(default=None, ge=1)
    processing_status: str | None = None
    invoice_date_from: date | None = None
    invoice_date_to: date | None = None


T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """Consistent API response envelope."""

    success: bool = True
    message: str
    data: T | Any = None
