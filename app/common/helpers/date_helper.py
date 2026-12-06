"""Date parsing and normalization helpers (YYYY-MM-DD)."""

from datetime import date, datetime
import re
from dateutil import parser as dateutil_parser


_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def normalize_date_str(value: str | date | datetime | None) -> str | None:
    """Normalize various date formats into YYYY-MM-DD, or return None if invalid."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()

    raw = str(value).strip()
    if not raw:
        return None

    if _ISO_DATE_RE.match(raw):
        try:
            return date.fromisoformat(raw).isoformat()
        except ValueError:
            return None

    # Try explicit common formats first (day-first for Indian/international invoices)
    explicit_formats = (
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%d.%m.%Y",
        "%d/%m/%y",
        "%d-%m-%y",
        "%Y/%m/%d",
        "%d %b %Y",
        "%d-%b-%Y",
        "%d %B %Y",
        "%b %d, %Y",
        "%B %d, %Y",
        "%m/%d/%Y",
    )
    for fmt in explicit_formats:
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            continue

    try:
        parsed = dateutil_parser.parse(raw, dayfirst=True, fuzzy=False)
        return parsed.date().isoformat()
    except (ValueError, TypeError, OverflowError):
        return None


def parse_iso_date(value: str | date | None) -> date | None:
    """Convert a normalized YYYY-MM-DD string or date into a Python date object."""
    if value is None:
        return None
    if isinstance(value, date):
        return value
    normalized = normalize_date_str(value)
    if not normalized:
        return None
    return date.fromisoformat(normalized)
