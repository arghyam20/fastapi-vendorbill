"""Decimal parsing and financial rounding helpers."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
from typing import Any


_NUMERIC_CLEAN_RE = re.compile(r"[^\d.\-]")


def to_decimal(
    value: Any,
    default: Decimal | None = None,
    places: int = 2,
) -> Decimal | None:
    """Safely parse a numeric/currency value into a quantized Decimal."""
    if value is None:
        return default
    if isinstance(value, bool):
        return default

    if isinstance(value, Decimal):
        dec = value
    elif isinstance(value, int):
        dec = Decimal(value)
    elif isinstance(value, float):
        dec = Decimal(str(value))
    else:
        cleaned = _NUMERIC_CLEAN_RE.sub("", str(value).strip())
        if not cleaned or cleaned in {"-", ".", "-."}:
            return default
        try:
            dec = Decimal(cleaned)
        except InvalidOperation:
            return default

    if not dec.is_finite():
        return default

    quant = Decimal("1." + "0" * places) if places > 0 else Decimal("1")
    return dec.quantize(quant, rounding=ROUND_HALF_UP)
