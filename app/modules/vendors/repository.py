"""Database repository for vendor operations."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.vendors.models import Vendor


class VendorRepository:
    """Handles database queries for Vendor records."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_id(self, vendor_id: int) -> Vendor | None:
        stmt = select(Vendor).where(Vendor.id == vendor_id)
        return self._db.scalar(stmt)

    def update_missing_details(
        self,
        vendor: Vendor,
        *,
        gst_number: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        address: str | None = None,
    ) -> Vendor:
        """Populate blank vendor fields if newly extracted without overwriting existing ones."""
        updated = False
        if not vendor.gst_number and gst_number:
            # Avoid violating unique constraint if another vendor already owns this GST
            existing = self._db.scalar(
                select(Vendor).where(
                    Vendor.gst_number == gst_number, Vendor.id != vendor.id
                )
            )
            if existing is None:
                vendor.gst_number = gst_number
                updated = True
        if not vendor.email and email:
            vendor.email = email
            updated = True
        if not vendor.phone and phone:
            vendor.phone = phone
            updated = True
        if not vendor.address and address:
            vendor.address = address
            updated = True
        if updated:
            self._db.add(vendor)
            self._db.flush()
        return vendor
