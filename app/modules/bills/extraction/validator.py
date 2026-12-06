"""Validates normalized BillSchema fields and financial calculations."""

from dataclasses import dataclass, field
from decimal import Decimal

from app.common.constants.bill_constants import (
    ExtractionStatus,
    FINANCIAL_TOLERANCE,
    ReviewStatus,
)
from app.common.helpers.date_helper import parse_iso_date
from app.modules.bills.schemas import BillSchema


@dataclass
class ValidationResult:
    """Outcome of bill validation without mutating extracted values."""

    is_valid: bool
    extraction_status: str
    review_status: str
    warnings: list[str] = field(default_factory=list)


class BillValidator:
    """Checks completeness, dates, line-item math, totals, and duplicates."""

    CONFIDENCE_THRESHOLD = Decimal("0.75")

    def validate(
        self,
        bill: BillSchema,
        *,
        is_duplicate: bool = False,
        confidence_score: Decimal | None = None,
    ) -> ValidationResult:
        warnings: list[str] = []

        # 1. Invoice number & vendor details
        if not bill.invoice_number:
            warnings.append("Missing invoice_number.")
        if not bill.vendor_details.vendor_name:
            warnings.append("Missing vendor_details.vendor_name.")

        # 2. Invoice date & due date
        inv_date = parse_iso_date(bill.invoice_date)
        due_date = parse_iso_date(bill.due_date)
        if not inv_date:
            warnings.append("Missing or unparseable invoice_date.")
        elif due_date and due_date < inv_date:
            warnings.append("due_date is earlier than invoice_date.")

        # 3. Duplicate invoice check
        if is_duplicate:
            warnings.append(
                f"Duplicate invoice detected for vendor: '{bill.invoice_number}'."
            )

        # 4. Line items validation
        if not bill.items:
            warnings.append("No line items extracted.")

        computed_items_base_sum = Decimal("0.00")
        computed_items_total_sum = Decimal("0.00")
        all_items_have_totals = bool(bill.items)

        for idx, item in enumerate(bill.items, start=1):
            if not item.item_name and not item.description:
                warnings.append(f"Item {idx}: missing item_name and description.")
            if item.quantity is not None and item.quantity <= Decimal("0"):
                warnings.append(f"Item {idx}: non-positive quantity ({item.quantity}).")
            if item.rate is not None and item.rate < Decimal("0"):
                warnings.append(f"Item {idx}: negative rate ({item.rate}).")

            if item.quantity is not None and item.rate is not None:
                base_amount = item.quantity * item.rate - (item.discount or Decimal("0.00"))
                computed_items_base_sum += base_amount

                item_tax = item.tax_amount
                if item_tax is None and item.tax_percentage is not None:
                    item_tax = (base_amount * item.tax_percentage) / Decimal("100")
                elif (
                    item_tax is not None
                    and item.tax_percentage is not None
                    and base_amount > Decimal("0")
                ):
                    expected_tax = (base_amount * item.tax_percentage) / Decimal("100")
                    if abs(expected_tax - item_tax) > FINANCIAL_TOLERANCE:
                        warnings.append(
                            f"Item {idx}: tax_amount ({item_tax}) differs from "
                            f"tax_percentage calculation ({expected_tax:.2f})."
                        )

                expected_item_total = base_amount + (item_tax or Decimal("0.00"))
                if item.total is not None:
                    computed_items_total_sum += item.total
                    if abs(expected_item_total - item.total) > FINANCIAL_TOLERANCE:
                        warnings.append(
                            f"Item {idx}: total ({item.total}) does not match "
                            f"quantity*rate - discount + tax ({expected_item_total:.2f})."
                        )
                else:
                    all_items_have_totals = False
            elif item.total is not None:
                computed_items_total_sum += item.total
                computed_items_base_sum += item.total
            else:
                all_items_have_totals = False

        # 5. Subtotal & grand total validation
        amounts = bill.amount_details
        if amounts.grand_total is None:
            warnings.append("Missing amount_details.grand_total.")

        if (
            amounts.subtotal is not None
            and bill.items
            and computed_items_base_sum > Decimal("0")
            and abs(amounts.subtotal - computed_items_base_sum) > FINANCIAL_TOLERANCE
            and abs(amounts.subtotal - computed_items_total_sum) > FINANCIAL_TOLERANCE
        ):
            warnings.append(
                f"Subtotal ({amounts.subtotal}) does not match sum of line items "
                f"({computed_items_base_sum:.2f})."
            )

        if amounts.subtotal is not None and amounts.grand_total is not None:
            expected_grand = (
                amounts.subtotal
                - (amounts.discount or Decimal("0.00"))
                + (amounts.tax_amount or Decimal("0.00"))
                + (amounts.other_charges or Decimal("0.00"))
            )
            if abs(expected_grand - amounts.grand_total) > FINANCIAL_TOLERANCE:
                warnings.append(
                    f"Grand total ({amounts.grand_total}) does not match "
                    f"subtotal - discount + tax + other_charges ({expected_grand:.2f})."
                )

        # 6. Confidence threshold check
        if (
            confidence_score is not None
            and confidence_score < self.CONFIDENCE_THRESHOLD
        ):
            warnings.append(
                f"Low AI extraction confidence ({confidence_score:.2f} < {self.CONFIDENCE_THRESHOLD})."
            )

        extraction_status = (
            ExtractionStatus.PARTIAL.value
            if (not bill.invoice_number or amounts.grand_total is None)
            else ExtractionStatus.COMPLETED.value
        )
        review_status = (
            ReviewStatus.MANUAL_REVIEW.value
            if warnings
            else ReviewStatus.APPROVED.value
        )

        return ValidationResult(
            is_valid=len(warnings) == 0,
            extraction_status=extraction_status,
            review_status=review_status,
            warnings=warnings,
        )
