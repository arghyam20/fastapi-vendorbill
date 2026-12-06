"""Normalizes raw AI-extracted data into the common BillSchema."""

from decimal import Decimal
from typing import Any

from app.common.constants.bill_constants import DEFAULT_CURRENCY
from app.common.helpers.date_helper import normalize_date_str
from app.common.helpers.decimal_helper import to_decimal
from app.modules.bills.schemas import (
    AmountDetailsSchema,
    BillItemSchema,
    BillSchema,
    VendorDetailsSchema,
)


def _clean_str(value: Any) -> str | None:
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned if cleaned else None


class BillNormalizer:
    """Converts raw extracted dicts into a validated, standardized BillSchema."""

    def normalize(self, raw_data: dict[str, Any]) -> BillSchema:
        vendor_raw = raw_data.get("vendor_details") or {}
        vendor_details = VendorDetailsSchema(
            vendor_name=_clean_str(vendor_raw.get("vendor_name")),
            gst_number=_clean_str(vendor_raw.get("gst_number")),
            phone=_clean_str(vendor_raw.get("phone")),
            email=_clean_str(vendor_raw.get("email")),
            address=_clean_str(vendor_raw.get("address")),
        )

        items: list[BillItemSchema] = []
        for row in raw_data.get("items") or []:
            if not isinstance(row, dict):
                continue
            items.append(
                BillItemSchema(
                    item_name=_clean_str(row.get("item_name")),
                    description=_clean_str(row.get("description")),
                    quantity=to_decimal(row.get("quantity"), default=None, places=3),
                    unit=_clean_str(row.get("unit")),
                    rate=to_decimal(row.get("rate"), default=None, places=2),
                    tax_percentage=to_decimal(
                        row.get("tax_percentage"), default=None, places=2
                    ),
                    tax_amount=to_decimal(row.get("tax_amount"), default=None, places=2),
                    discount=to_decimal(
                        row.get("discount"), default=Decimal("0.00"), places=2
                    )
                    or Decimal("0.00"),
                    total=to_decimal(row.get("total"), default=None, places=2),
                )
            )

        amount_raw = raw_data.get("amount_details") or {}
        currency = _clean_str(amount_raw.get("currency")) or DEFAULT_CURRENCY
        amount_details = AmountDetailsSchema(
            subtotal=to_decimal(amount_raw.get("subtotal"), default=None, places=2),
            discount=to_decimal(
                amount_raw.get("discount"), default=Decimal("0.00"), places=2
            )
            or Decimal("0.00"),
            tax_amount=to_decimal(amount_raw.get("tax_amount"), default=None, places=2),
            other_charges=to_decimal(
                amount_raw.get("other_charges"), default=Decimal("0.00"), places=2
            )
            or Decimal("0.00"),
            grand_total=to_decimal(amount_raw.get("grand_total"), default=None, places=2),
            currency=currency.upper(),
        )

        return BillSchema(
            vendor_details=vendor_details,
            invoice_number=_clean_str(raw_data.get("invoice_number")),
            invoice_date=normalize_date_str(raw_data.get("invoice_date")),
            due_date=normalize_date_str(raw_data.get("due_date")),
            po_number=_clean_str(raw_data.get("po_number")),
            items=items,
            amount_details=amount_details,
            notes=_clean_str(raw_data.get("notes")),
        )
