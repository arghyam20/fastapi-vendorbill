"""Central SQLAlchemy model registry for Alembic and metadata discovery."""

from app.database.base import Base
from app.modules.bills.bill_entity import (
    Bill,
    BillDocument,
    BillItem,
    ExtractionLog,
)
from app.modules.vendors.vendor_entity import Vendor

__all__ = [
    "Base",
    "Vendor",
    "Bill",
    "BillItem",
    "BillDocument",
    "ExtractionLog",
]
