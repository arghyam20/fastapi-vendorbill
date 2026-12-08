"""Initial schema for vendors, bills, bill_items, bill_documents, extraction_logs.

Revision ID: 20261206_0001
Revises:
Create Date: 2026-12-06 00:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20261206_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "vendors",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("vendor_name", sa.String(length=255), nullable=False),
        sa.Column("gst_number", sa.String(length=32), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=32), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("gst_number"),
    )
    op.create_index("ix_vendors_vendor_name", "vendors", ["vendor_name"])
    op.create_index("ix_vendors_gst_number", "vendors", ["gst_number"])
    op.create_index("ix_vendors_email", "vendors", ["email"])

    op.create_table(
        "bills",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("vendor_id", sa.Integer(), nullable=False),
        sa.Column("invoice_number", sa.String(length=100), nullable=True),
        sa.Column("invoice_date", sa.Date(), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("po_number", sa.String(length=100), nullable=True),
        sa.Column("subtotal", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column(
            "discount",
            sa.Numeric(precision=14, scale=2),
            nullable=False,
            server_default="0.00",
        ),
        sa.Column("tax_amount", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column(
            "other_charges",
            sa.Numeric(precision=14, scale=2),
            nullable=False,
            server_default="0.00",
        ),
        sa.Column("grand_total", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column(
            "currency",
            sa.String(length=10),
            nullable=False,
            server_default="INR",
        ),
        sa.Column("normalized_data", sa.JSON(), nullable=False),
        sa.Column(
            "extraction_status",
            sa.String(length=32),
            nullable=False,
            server_default="completed",
        ),
        sa.Column(
            "review_status",
            sa.String(length=32),
            nullable=False,
            server_default="pending_review",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["vendor_id"], ["vendors.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bills_vendor_id", "bills", ["vendor_id"])
    op.create_index("ix_bills_invoice_number", "bills", ["invoice_number"])
    op.create_index("ix_bills_invoice_date", "bills", ["invoice_date"])
    op.create_index("ix_bills_extraction_status", "bills", ["extraction_status"])
    op.create_index("ix_bills_review_status", "bills", ["review_status"])
    op.create_index(
        "ix_bills_vendor_invoice", "bills", ["vendor_id", "invoice_number"]
    )

    op.create_table(
        "bill_items",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bill_id", sa.Integer(), nullable=False),
        sa.Column("item_name", sa.String(length=255), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("quantity", sa.Numeric(precision=12, scale=3), nullable=True),
        sa.Column("unit", sa.String(length=50), nullable=True),
        sa.Column("rate", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("tax_percentage", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("tax_amount", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column(
            "discount",
            sa.Numeric(precision=14, scale=2),
            nullable=False,
            server_default="0.00",
        ),
        sa.Column("total", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.ForeignKeyConstraint(["bill_id"], ["bills.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_bill_items_bill_id", "bill_items", ["bill_id"])

    op.create_table(
        "bill_documents",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bill_id", sa.Integer(), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("file_path", sa.String(length=500), nullable=False),
        sa.Column("file_type", sa.String(length=100), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["bill_id"], ["bills.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("file_path"),
    )
    op.create_index("ix_bill_documents_bill_id", "bill_documents", ["bill_id"])

    op.create_table(
        "extraction_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bill_id", sa.Integer(), nullable=False),
        sa.Column("extraction_method", sa.String(length=100), nullable=False),
        sa.Column("extracted_text", sa.Text(), nullable=True),
        sa.Column("raw_ai_response", sa.Text(), nullable=True),
        sa.Column("confidence_score", sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["bill_id"], ["bills.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_extraction_logs_bill_id", "extraction_logs", ["bill_id"])


def downgrade() -> None:
    op.drop_index("ix_extraction_logs_bill_id", table_name="extraction_logs")
    op.drop_table("extraction_logs")

    op.drop_index("ix_bill_documents_bill_id", table_name="bill_documents")
    op.drop_table("bill_documents")

    op.drop_index("ix_bill_items_bill_id", table_name="bill_items")
    op.drop_table("bill_items")

    op.drop_index("ix_bills_vendor_invoice", table_name="bills")
    op.drop_index("ix_bills_review_status", table_name="bills")
    op.drop_index("ix_bills_extraction_status", table_name="bills")
    op.drop_index("ix_bills_invoice_date", table_name="bills")
    op.drop_index("ix_bills_invoice_number", table_name="bills")
    op.drop_index("ix_bills_vendor_id", table_name="bills")
    op.drop_table("bills")

    op.drop_index("ix_vendors_email", table_name="vendors")
    op.drop_index("ix_vendors_gst_number", table_name="vendors")
    op.drop_index("ix_vendors_vendor_name", table_name="vendors")
    op.drop_table("vendors")
