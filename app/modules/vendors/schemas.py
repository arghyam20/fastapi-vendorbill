"""Pydantic schemas for vendors."""

from datetime import datetime
from pydantic import BaseModel, ConfigDict


class VendorBase(BaseModel):
    vendor_name: str
    gst_number: str | None = None
    email: str | None = None
    phone: str | None = None
    address: str | None = None


class VendorRead(VendorBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime
