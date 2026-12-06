"""Database repository for bills, line items, documents, and extraction logs."""

from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.common.helpers.date_helper import parse_iso_date
from app.common.helpers.file_helper import SavedFileInfo
from app.modules.bills.models import Bill, BillDocument, BillItem, ExtractionLog
from app.modules.bills.schemas import BillListFilters, BillSchema
from app.modules.vendors.models import Vendor


class BillRepository:
    """Handles all database persistence and queries for bills."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def exists_duplicate_invoice(
        self, vendor_id: int, invoice_number: str | None
    ) -> bool:
        if not invoice_number:
            return False
        stmt = select(Bill.id).where(
            Bill.vendor_id == vendor_id,
            Bill.invoice_number == invoice_number,
        )
        return self._db.scalar(stmt) is not None

    def create_bill_with_relations(
        self,
        *,
        vendor_id: int,
        bill_schema: BillSchema,
        extraction_status: str,
        review_status: str,
        saved_file: SavedFileInfo,
        extraction_method: str,
        extracted_text: str | None,
        raw_ai_response: str | None,
        confidence_score: Decimal | None,
        error_message: str | None = None,
    ) -> Bill:
        """Persist bill, items, document metadata, and extraction audit log atomically."""
        normalized_json = bill_schema.model_dump(mode="json")
        amounts = bill_schema.amount_details

        bill = Bill(
            vendor_id=vendor_id,
            invoice_number=bill_schema.invoice_number,
            invoice_date=parse_iso_date(bill_schema.invoice_date),
            due_date=parse_iso_date(bill_schema.due_date),
            po_number=bill_schema.po_number,
            subtotal=amounts.subtotal,
            discount=amounts.discount,
            tax_amount=amounts.tax_amount,
            other_charges=amounts.other_charges,
            grand_total=amounts.grand_total,
            currency=amounts.currency,
            normalized_data=normalized_json,
            extraction_status=extraction_status,
            review_status=review_status,
        )
        self._db.add(bill)
        self._db.flush()

        for item in bill_schema.items:
            self._db.add(
                BillItem(
                    bill_id=bill.id,
                    item_name=item.item_name,
                    description=item.description,
                    quantity=item.quantity,
                    unit=item.unit,
                    rate=item.rate,
                    tax_percentage=item.tax_percentage,
                    tax_amount=item.tax_amount,
                    discount=item.discount,
                    total=item.total,
                )
            )

        self._db.add(
            BillDocument(
                bill_id=bill.id,
                original_filename=saved_file.original_filename,
                file_path=saved_file.file_path,
                file_type=saved_file.file_type,
                file_size=saved_file.file_size,
            )
        )

        self._db.add(
            ExtractionLog(
                bill_id=bill.id,
                extraction_method=extraction_method,
                extracted_text=extracted_text,
                raw_ai_response=raw_ai_response,
                confidence_score=confidence_score,
                error_message=error_message,
            )
        )

        self._db.commit()
        self._db.refresh(bill)
        return bill

    def list_bills(self, filters: BillListFilters) -> tuple[list[Bill], int]:
        """Return paginated bills and total count matching filters."""
        stmt = select(Bill).join(Vendor, Bill.vendor_id == Vendor.id)
        count_stmt = select(func.count(Bill.id)).join(Vendor, Bill.vendor_id == Vendor.id)

        conditions = []
        if filters.vendor_id is not None:
            conditions.append(Bill.vendor_id == filters.vendor_id)
        if filters.invoice_number:
            conditions.append(Bill.invoice_number.ilike(f"%{filters.invoice_number.strip()}%"))
        if filters.vendor_name:
            conditions.append(Vendor.vendor_name.ilike(f"%{filters.vendor_name.strip()}%"))
        if filters.processing_status:
            status_val = filters.processing_status.strip()
            conditions.append(
                or_(
                    Bill.extraction_status == status_val,
                    Bill.review_status == status_val,
                )
            )
        if filters.invoice_date_from is not None:
            conditions.append(Bill.invoice_date >= filters.invoice_date_from)
        if filters.invoice_date_to is not None:
            conditions.append(Bill.invoice_date <= filters.invoice_date_to)

        if conditions:
            stmt = stmt.where(*conditions)
            count_stmt = count_stmt.where(*conditions)

        total_items = self._db.scalar(count_stmt) or 0
        offset = (filters.page - 1) * filters.page_size

        stmt = (
            stmt.options(joinedload(Bill.vendor), joinedload(Bill.items))
            .order_by(Bill.created_at.desc(), Bill.id.desc())
            .offset(offset)
            .limit(filters.page_size)
        )
        bills = list(self._db.scalars(stmt).unique().all())
        return bills, total_items
