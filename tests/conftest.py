"""Pytest fixtures and synthetic multi-format vendor invoice generators."""

import io
from pathlib import Path
from typing import Callable

import pymupdf
from fastapi.testclient import TestClient
from openpyxl import Workbook
from PIL import Image, ImageDraw
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.database.base import Base
from app.database.session import get_db
from app.main import create_app
from app.modules.bills.extraction.ai_extractor import AIExtractedBill
from app.modules.vendors.vendor_entity import Vendor


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def seeded_vendors(db_session: Session) -> list[Vendor]:
    vendors = [
        Vendor(
            id=1,
            vendor_name="Apex Industrial Supplies Pvt Ltd",
            gst_number="27AABCA1234F1Z5",
            email="billing@apexsupplies.in",
            phone="+91-9820011223",
            address="Mumbai",
        ),
        Vendor(
            id=2,
            vendor_name="NovaTech Cloud Services",
            gst_number="29AAACN5678G1Z2",
            email="accounts@novatech.io",
            phone="+91-8041122334",
            address="Bengaluru",
        ),
        Vendor(
            id=3,
            vendor_name="GreenLeaf Packaging Co",
            gst_number="07AABCG9012H1Z8",
            email="invoices@greenleafpack.com",
            phone="+91-1145566778",
            address="New Delhi",
        ),
    ]
    db_session.add_all(vendors)
    db_session.commit()
    return vendors


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    return Settings(
        DATABASE_URL="sqlite://",
        OPENAI_API_KEY="test-key",
        UPLOAD_DIR=str(upload_dir),
        MAX_UPLOAD_SIZE_MB=5,
    )


@pytest.fixture()
def client(
    db_session: Session,
    seeded_vendors: list[Vendor],
    test_settings: Settings,
) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_settings] = lambda: test_settings
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def make_pdf_bytes(text_lines: list[str]) -> bytes:
    """Create a real digital PDF containing invoice text."""
    doc = pymupdf.open()
    page = doc.new_page()
    y = 72
    for line in text_lines:
        page.insert_text((72, y), line, fontsize=11)
        y += 18
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def make_scanned_pdf_bytes(text_lines: list[str]) -> bytes:
    """Create a scanned-style PDF with an embedded PNG image and zero text layer."""
    png_bytes = make_image_bytes(text_lines, fmt="PNG")
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_image(page.rect, stream=png_bytes)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def make_image_bytes(text_lines: list[str], fmt: str = "PNG") -> bytes:
    """Create a real PNG or JPEG invoice image."""
    img = Image.new("RGB", (800, 600), color="white")
    draw = ImageDraw.Draw(img)
    y = 30
    for line in text_lines:
        draw.text((30, y), line, fill="black")
        y += 28
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def make_excel_bytes(rows: list[list[object]]) -> bytes:
    """Create a real .xlsx invoice workbook."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Invoice"
    for row in rows:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def make_mock_openai_factory(
    ai_bill: AIExtractedBill,
    captured_calls: list[dict] | None = None,
) -> Callable:
    """Return a replacement for OpenAIClientWrapper.create_structured_completion."""

    def _fake_completion(self, *, messages, response_format, temperature=0.0):
        if captured_calls is not None:
            captured_calls.append(
                {
                    "messages": messages,
                    "response_format": response_format,
                    "temperature": temperature,
                }
            )
        return ai_bill, ai_bill.model_dump_json()

    return _fake_completion
