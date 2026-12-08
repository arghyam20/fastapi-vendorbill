"""FastAPI application entrypoint for VendorBill AI."""

from fastapi import FastAPI

from app.app_module import router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers


def create_app() -> FastAPI:
    settings = get_settings()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    app = FastAPI(
        title=settings.APP_NAME,
        description="Automated multi-format vendor bill OCR and AI extraction system.",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    register_exception_handlers(app)
    app.include_router(router)
    return app


app = create_app()
