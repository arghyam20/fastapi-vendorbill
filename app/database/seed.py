"""Seed sample vendors into the configured database for local development."""

from sqlalchemy.orm import sessionmaker

from app.database.session import get_engine
from app.modules.vendors.vendor_entity import Vendor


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


def seed_vendors() -> None:
    with sessionmaker(bind=get_engine(), expire_on_commit=False)() as db:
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


if __name__ == "__main__":
    seed_vendors()
