"""SQLAlchemy DeclarativeBase and shared timestamp column helpers."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, func
from sqlalchemy.orm import DeclarativeBase, mapped_column


def utcnow() -> datetime:
    """Return naive UTC datetime."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    """Base declarative class for all SQLAlchemy entities."""


def created_at_column():
    return mapped_column(
        DateTime,
        default=utcnow,
        server_default=func.current_timestamp(),
        nullable=False,
    )


def updated_at_column():
    return mapped_column(
        DateTime,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.current_timestamp(),
        nullable=False,
    )
