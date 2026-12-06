"""Seed sample vendors into the configured database for local development."""

from app.core.database import SessionLocal
from app.modules.vendors.models import Vendor


SAMPLE_VENDORS = [
    {
        "vendor_name": "Apex Industrial Supplies Pvt Ltd",
        "gst_number": "27AABCA1234F1Z5",
        "email": "billing@apexsupplies.in",
        "phone": "+91-9820011223",
        "address": "Plot 42, MIDC Andheri East, Mumbai 400093",
    },
    {
        "vendor_name": "NovaTech Cloud & IT Services",
        "gst_number": "29AAACN5678G1Z2",
        "email": "accounts@novatech.io",
        "phone": "+91-8041122334",
        "address": "100 Feet Road, Indiranagar, Bengaluru 560038",
    },
    {
        "vendor_name": "GreenLeaf Packaging Co",
        "gst_number": "07AABCG9012H1Z8",
        "email": "invoices@greenleafpack.com",
        "phone": "+91-1145566778",
        "address": "Okhla Industrial Area Phase II, New Delhi 110020",
    },
]


def main() -> None:
    db = SessionLocal()
    try:
        for data in SAMPLE_VENDORS:
            exists = (
                db.query(Vendor)
                .filter(Vendor.gst_number == data["gst_number"])
                .first()
            )
            if not exists:
                db.add(Vendor(**data))
        db.commit()
        print("Sample vendors seeded successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
