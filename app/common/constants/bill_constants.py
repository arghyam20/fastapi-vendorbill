"""Constants for bill extraction, validation, and file handling."""

from decimal import Decimal
from enum import Enum


class ExtractionStatus(str, Enum):
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"


class ReviewStatus(str, Enum):
    APPROVED = "approved"
    PENDING_REVIEW = "pending_review"
    MANUAL_REVIEW = "manual_review"


class DocumentCategory(str, Enum):
    PDF = "pdf"
    IMAGE = "image"
    EXCEL = "excel"


ALLOWED_EXTENSIONS: dict[str, tuple[DocumentCategory, str]] = {
    ".pdf": (DocumentCategory.PDF, "application/pdf"),
    ".jpg": (DocumentCategory.IMAGE, "image/jpeg"),
    ".jpeg": (DocumentCategory.IMAGE, "image/jpeg"),
    ".png": (DocumentCategory.IMAGE, "image/png"),
    ".xlsx": (
        DocumentCategory.EXCEL,
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ),
    ".xls": (DocumentCategory.EXCEL, "application/vnd.ms-excel"),
}

DEFAULT_CURRENCY = "INR"
FINANCIAL_TOLERANCE = Decimal("1.00")
