"""FastAPI application entrypoint for VendorBill AI."""

from fastapi import FastAPI

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.modules.bills.router import router as bills_router


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="VendorBill AI",
        description="Automated multi-format vendor bill OCR and AI extraction system.",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    register_exception_handlers(app)
    app.include_router(bills_router, prefix=settings.API_V1_PREFIX)
    return app


app = create_app()
