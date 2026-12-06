"""Comprehensive tests for VendorBill AI upload, extraction, validation, and listing."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.common.libraries.openai_client import OpenAIClientWrapper
from app.modules.bills.extraction.ai_extractor import (
    AIAmountDetails,
    AIBillItem,
    AIExtractedBill,
    AIVendorDetails,
)
from app.modules.bills.models import Bill, BillDocument, BillItem, ExtractionLog
from tests.conftest import (
    make_excel_bytes,
    make_image_bytes,
    make_mock_openai_factory,
    make_pdf_bytes,
    make_scanned_pdf_bytes,
)


def test_swagger_docs_and_only_two_apis(client: TestClient) -> None:
    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200

    openapi_resp = client.get("/openapi.json")
    assert openapi_resp.status_code == 200
    paths = openapi_resp.json()["paths"]
    assert set(paths.keys()) == {"/api/v1/bills/upload", "/api/v1/bills"}
    assert "post" in paths["/api/v1/bills/upload"]
    assert "get" in paths["/api/v1/bills"]


def test_upload_digital_pdf_invoice_and_db_persistence(
    client: TestClient, db_session: Session, monkeypatch
) -> None:
    ai_bill = AIExtractedBill(
        vendor_details=AIVendorDetails(
            vendor_name="Apex Industrial Supplies Pvt Ltd",
            gst_number="27AABCA1234F1Z5",
            phone="+91-9820011223",
            email="billing@apexsupplies.in",
            address="Mumbai",
        ),
        invoice_number="APEX-2026-001",
        invoice_date="15/03/2026",
        due_date="30/03/2026",
        po_number="PO-889",
        items=[
            AIBillItem(
                item_name="Steel Bolts M10",
                description="High tensile",
                quantity=10,
                unit="PCS",
                rate=100,
                tax_percentage=18,
                tax_amount=180,
                discount=0,
                total=1180,
            )
        ],
        amount_details=AIAmountDetails(
            subtotal=1000,
            discount=0,
            tax_amount=180,
            other_charges=0,
            grand_total=1180,
            currency="INR",
        ),
        notes="Net 15 days",
        confidence_score=0.95,
    )
    monkeypatch.setattr(
        OpenAIClientWrapper,
        "create_structured_completion",
        make_mock_openai_factory(ai_bill),
    )

    pdf_bytes = make_pdf_bytes(
        [
            "Apex Industrial Supplies Pvt Ltd",
            "Invoice No: APEX-2026-001",
            "Date: 15/03/2026",
            "Steel Bolts M10 | Qty: 10 | Rate: 100 | Tax: 180 | Total: 1180",
        ]
    )
    resp = client.post(
        "/api/v1/bills/upload",
        data={"vendor_id": "1"},
        files={"bill_file": ("apex_invoice.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["success"] is True
    data = body["data"]
    assert data["invoice_number"] == "APEX-2026-001"
    assert data["invoice_date"] == "2026-03-15"
    assert data["due_date"] == "2026-03-30"
    assert data["extraction_status"] == "completed"
    assert data["review_status"] == "approved"
    assert data["amount_details"]["grand_total"] == 1180
    assert "file_path" not in data

    # Verify DB storage across all 4 tables
    bill_id = data["bill_id"]
    assert db_session.query(Bill).filter(Bill.id == bill_id).count() == 1
    assert db_session.query(BillItem).filter(BillItem.bill_id == bill_id).count() == 1
    doc = db_session.query(BillDocument).filter(BillDocument.bill_id == bill_id).one()
    assert doc.original_filename == "apex_invoice.pdf"
    log = db_session.query(ExtractionLog).filter(ExtractionLog.bill_id == bill_id).one()
    assert "APEX-2026-001" in (log.extracted_text or "")
    assert log.raw_ai_response is not None


def test_upload_image_and_handwritten_bill_uses_vision(
    client: TestClient, monkeypatch
) -> None:
    captured: list[dict] = []
    ai_bill = AIExtractedBill(
        vendor_details=AIVendorDetails(vendor_name="NovaTech Cloud Services"),
        invoice_number="HW-501",
        invoice_date="2026-04-01",
        items=[
            AIBillItem(
                item_name="On-site cabling",
                quantity=2,
                rate=500,
                tax_amount=0,
                discount=0,
                total=1000,
            )
        ],
        amount_details=AIAmountDetails(
            subtotal=1000,
            discount=0,
            tax_amount=0,
            other_charges=0,
            grand_total=1000,
            currency="INR",
        ),
        confidence_score=0.82,
    )
    monkeypatch.setattr(
        OpenAIClientWrapper,
        "create_structured_completion",
        make_mock_openai_factory(ai_bill, captured),
    )

    jpg_bytes = make_image_bytes(
        ["Handwritten Bill #HW-501", "On-site cabling x2 = 1000"], fmt="JPEG"
    )
    resp = client.post(
        "/api/v1/bills/upload",
        data={"vendor_id": "2"},
        files={"bill_file": ("handwritten_bill.jpg", jpg_bytes, "image/jpeg")},
    )
    assert resp.status_code == 201
    assert resp.json()["data"]["invoice_number"] == "HW-501"

    # Verify Vision image payload was sent to OpenAI
    user_parts = captured[0]["messages"][1]["content"]
    assert any(part.get("type") == "image_url" for part in user_parts)


def test_upload_scanned_pdf_invoice(client: TestClient, monkeypatch) -> None:
    captured: list[dict] = []
    ai_bill = AIExtractedBill(
        vendor_details=AIVendorDetails(vendor_name="GreenLeaf Packaging Co"),
        invoice_number="GL-SCAN-77",
        invoice_date="05-05-2026",
        items=[
            AIBillItem(
                item_name="Corrugated Boxes",
                quantity=50,
                rate=20,
                tax_percentage=12,
                tax_amount=120,
                discount=0,
                total=1120,
            )
        ],
        amount_details=AIAmountDetails(
            subtotal=1000,
            discount=0,
            tax_amount=120,
            other_charges=0,
            grand_total=1120,
            currency="INR",
        ),
        confidence_score=0.88,
    )
    monkeypatch.setattr(
        OpenAIClientWrapper,
        "create_structured_completion",
        make_mock_openai_factory(ai_bill, captured),
    )

    scanned_pdf = make_scanned_pdf_bytes(
        ["GreenLeaf Packaging Co", "Invoice GL-SCAN-77", "Total 1120"]
    )
    resp = client.post(
        "/api/v1/bills/upload",
        data={"vendor_id": "3"},
        files={"bill_file": ("scanned.pdf", scanned_pdf, "application/pdf")},
    )
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["invoice_number"] == "GL-SCAN-77"
    assert data["invoice_date"] == "2026-05-05"
    user_parts = captured[0]["messages"][1]["content"]
    assert any(part.get("type") == "image_url" for part in user_parts)


def test_upload_excel_invoice(client: TestClient, monkeypatch) -> None:
    ai_bill = AIExtractedBill(
        vendor_details=AIVendorDetails(vendor_name="NovaTech Cloud Services"),
        invoice_number="XLS-900",
        invoice_date="2026-06-10",
        items=[
            AIBillItem(
                item_name="Cloud VM",
                quantity=1,
                rate=2000,
                tax_percentage=18,
                tax_amount=360,
                discount=0,
                total=2360,
            )
        ],
        amount_details=AIAmountDetails(
            subtotal=2000,
            discount=0,
            tax_amount=360,
            other_charges=0,
            grand_total=2360,
            currency="INR",
        ),
        confidence_score=0.98,
    )
    monkeypatch.setattr(
        OpenAIClientWrapper,
        "create_structured_completion",
        make_mock_openai_factory(ai_bill),
    )

    xlsx_bytes = make_excel_bytes(
        [
            ["Vendor", "NovaTech Cloud Services"],
            ["Invoice No", "XLS-900"],
            ["Item", "Qty", "Rate", "Tax", "Total"],
            ["Cloud VM", 1, 2000, 360, 2360],
        ]
    )
    resp = client.post(
        "/api/v1/bills/upload",
        data={"vendor_id": "2"},
        files={
            "bill_file": (
                "novatech.xlsx",
                xlsx_bytes,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert resp.status_code == 201
    assert resp.json()["data"]["invoice_number"] == "XLS-900"
    assert resp.json()["data"]["review_status"] == "approved"


def test_missing_fields_and_incorrect_calculations_flagged_for_manual_review(
    client: TestClient, monkeypatch
) -> None:
    # Missing invoice_number, missing invoice_date, and grand_total mismatch (500 != 1180)
    ai_bill = AIExtractedBill(
        vendor_details=AIVendorDetails(vendor_name="Apex Industrial Supplies Pvt Ltd"),
        invoice_number=None,
        invoice_date=None,
        items=[
            AIBillItem(
                item_name="Valve",
                quantity=10,
                rate=100,
                tax_amount=180,
                discount=0,
                total=1180,
            )
        ],
        amount_details=AIAmountDetails(
            subtotal=1000,
            discount=0,
            tax_amount=180,
            other_charges=0,
            grand_total=500,  # Intentionally wrong; must NOT be silently modified
            currency="INR",
        ),
        confidence_score=0.65,
    )
    monkeypatch.setattr(
        OpenAIClientWrapper,
        "create_structured_completion",
        make_mock_openai_factory(ai_bill),
    )

    pdf_bytes = make_pdf_bytes(["Partial Invoice", "Valve 10 x 100"])
    resp = client.post(
        "/api/v1/bills/upload",
        data={"vendor_id": "1"},
        files={"bill_file": ("partial.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp.status_code == 201
    data = resp.json()["data"]
    assert data["invoice_number"] is None
    assert data["amount_details"]["grand_total"] == 500  # Not silently altered
    assert data["extraction_status"] == "partial"
    assert data["review_status"] == "manual_review"
    assert len(data["validation_warnings"]) >= 3


def test_duplicate_invoice_flagged_for_manual_review(
    client: TestClient, monkeypatch
) -> None:
    ai_bill = AIExtractedBill(
        vendor_details=AIVendorDetails(vendor_name="Apex Industrial Supplies Pvt Ltd"),
        invoice_number="DUP-101",
        invoice_date="2026-07-01",
        items=[
            AIBillItem(
                item_name="Pipe",
                quantity=1,
                rate=100,
                tax_amount=0,
                discount=0,
                total=100,
            )
        ],
        amount_details=AIAmountDetails(
            subtotal=100,
            discount=0,
            tax_amount=0,
            other_charges=0,
            grand_total=100,
            currency="INR",
        ),
        confidence_score=0.95,
    )
    monkeypatch.setattr(
        OpenAIClientWrapper,
        "create_structured_completion",
        make_mock_openai_factory(ai_bill),
    )

    pdf_bytes = make_pdf_bytes(["Invoice DUP-101", "Pipe 100"])
    first = client.post(
        "/api/v1/bills/upload",
        data={"vendor_id": "1"},
        files={"bill_file": ("dup1.pdf", pdf_bytes, "application/pdf")},
    )
    assert first.status_code == 201
    assert first.json()["data"]["review_status"] == "approved"

    second = client.post(
        "/api/v1/bills/upload",
        data={"vendor_id": "1"},
        files={"bill_file": ("dup2.pdf", pdf_bytes, "application/pdf")},
    )
    assert second.status_code == 201
    second_data = second.json()["data"]
    assert second_data["review_status"] == "manual_review"
    assert any("Duplicate" in w for w in second_data["validation_warnings"])


def test_file_validation_and_security_checks(client: TestClient) -> None:
    # 1. Disallowed file extension
    resp = client.post(
        "/api/v1/bills/upload",
        data={"vendor_id": "1"},
        files={"bill_file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert resp.status_code == 400
    assert resp.json()["success"] is False

    # 2. Spoofed PDF magic bytes
    resp2 = client.post(
        "/api/v1/bills/upload",
        data={"vendor_id": "1"},
        files={"bill_file": ("fake.pdf", b"not-a-pdf-header", "application/pdf")},
    )
    assert resp2.status_code == 400

    # 3. Non-existent vendor
    pdf_bytes = make_pdf_bytes(["Hello"])
    resp3 = client.post(
        "/api/v1/bills/upload",
        data={"vendor_id": "9999"},
        files={"bill_file": ("ok.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp3.status_code == 404


def test_list_bills_pagination_search_and_filters(
    client: TestClient, monkeypatch
) -> None:
    bills_to_upload = [
        ("1", "INV-A1", "2026-01-10", "Apex Industrial Supplies Pvt Ltd", 0.95),
        ("2", "INV-B2", "2026-02-15", "NovaTech Cloud Services", 0.95),
        ("3", "INV-C3", "2026-03-20", "GreenLeaf Packaging Co", 0.50),  # manual_review
    ]
    for vendor_id, inv_no, inv_date, v_name, conf in bills_to_upload:
        ai_bill = AIExtractedBill(
            vendor_details=AIVendorDetails(vendor_name=v_name),
            invoice_number=inv_no,
            invoice_date=inv_date,
            items=[
                AIBillItem(
                    item_name="Service",
                    quantity=1,
                    rate=100,
                    tax_amount=0,
                    discount=0,
                    total=100,
                )
            ],
            amount_details=AIAmountDetails(
                subtotal=100,
                discount=0,
                tax_amount=0,
                other_charges=0,
                grand_total=100,
                currency="INR",
            ),
            confidence_score=conf,
        )
        monkeypatch.setattr(
            OpenAIClientWrapper,
            "create_structured_completion",
            make_mock_openai_factory(ai_bill),
        )
        pdf = make_pdf_bytes([v_name, inv_no, inv_date])
        r = client.post(
            "/api/v1/bills/upload",
            data={"vendor_id": vendor_id},
            files={"bill_file": (f"{inv_no}.pdf", pdf, "application/pdf")},
        )
        assert r.status_code == 201

    # Pagination
    p1 = client.get("/api/v1/bills?page=1&page_size=2").json()
    assert p1["success"] is True
    assert len(p1["data"]["items"]) == 2
    assert p1["data"]["pagination"]["total_items"] == 3
    assert p1["data"]["pagination"]["total_pages"] == 2

    # Search by invoice_number
    by_inv = client.get("/api/v1/bills?invoice_number=INV-B2").json()
    assert len(by_inv["data"]["items"]) == 1
    assert by_inv["data"]["items"][0]["invoice_number"] == "INV-B2"

    # Search by vendor_name
    by_vname = client.get("/api/v1/bills?vendor_name=GreenLeaf").json()
    assert len(by_vname["data"]["items"]) == 1
    assert by_vname["data"]["items"][0]["invoice_number"] == "INV-C3"

    # Filter by vendor_id
    by_vid = client.get("/api/v1/bills?vendor_id=1").json()
    assert len(by_vid["data"]["items"]) == 1
    assert by_vid["data"]["items"][0]["vendor_id"] == 1

    # Filter by processing_status
    by_status = client.get("/api/v1/bills?processing_status=manual_review").json()
    assert len(by_status["data"]["items"]) == 1
    assert by_status["data"]["items"][0]["invoice_number"] == "INV-C3"

    # Filter by invoice_date range
    by_date = client.get(
        "/api/v1/bills?invoice_date_from=2026-02-01&invoice_date_to=2026-02-28"
    ).json()
    assert len(by_date["data"]["items"]) == 1
    assert by_date["data"]["items"][0]["invoice_number"] == "INV-B2"
