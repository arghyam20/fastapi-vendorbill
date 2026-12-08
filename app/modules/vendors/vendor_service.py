"""Business logic for vendor lookup and enrichment."""

from app.core.exceptions import NotFoundError
from app.modules.vendors.vendor_entity import Vendor
from app.modules.vendors.vendor_repository import VendorRepository


class VendorService:
    """Vendor service layer."""

    def __init__(self, repository: VendorRepository) -> None:
        self._repository = repository

    def get_vendor_or_fail(self, vendor_id: int) -> Vendor:
        vendor = self._repository.get_by_id(vendor_id)
        if vendor is None:
            raise NotFoundError(f"Vendor with id {vendor_id} not found.")
        return vendor

    def enrich_vendor_if_missing(
        self,
        vendor: Vendor,
        *,
        gst_number: str | None = None,
        email: str | None = None,
        phone: str | None = None,
        address: str | None = None,
    ) -> Vendor:
        return self._repository.update_missing_details(
            vendor,
            gst_number=gst_number,
            email=email,
            phone=phone,
            address=address,
        )
