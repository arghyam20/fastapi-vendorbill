"""Custom application exceptions and global FastAPI exception handlers."""

import logging

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.response import api_error_response

logger = logging.getLogger(__name__)


class AppException(Exception):
    """Base domain/application exception."""

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        error_code: str = "BAD_REQUEST",
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        super().__init__(message)


class FileValidationError(AppException):
    """Raised when an uploaded file fails extension, MIME, size, or integrity checks."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
            error_code="INVALID_FILE",
        )


class NotFoundError(AppException):
    """Raised when a requested resource does not exist."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
            error_code="NOT_FOUND",
        )


class ExtractionError(AppException):
    """Raised when document reading or AI extraction fails irrecoverably."""

    def __init__(self, message: str) -> None:
        super().__init__(
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            error_code="EXTRACTION_FAILED",
        )


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers returning a consistent JSON envelope."""

    @app.exception_handler(AppException)
    async def app_exception_handler(_: Request, exc: AppException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=api_error_response(
                message=exc.message,
                code=exc.status_code,
                data={"error_code": exc.error_code},
            ),
        )

    @app.exception_handler(HTTPException)
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        _: Request, exc: HTTPException | StarletteHTTPException
    ) -> JSONResponse:
        headers = getattr(exc, "headers", None)
        return JSONResponse(
            status_code=exc.status_code,
            content=api_error_response(
                message=str(exc.detail),
                code=exc.status_code,
                data=None,
            ),
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = exc.errors()
        messages = [
            f"{' -> '.join(str(item) for item in err.get('loc', []))}: {err.get('msg', 'invalid')}"
            for err in errors
        ]
        message = "; ".join(messages) if messages else "Request validation failed"
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=api_error_response(
                message=f"Validation error: {message}",
                code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                data={"errors": jsonable_encoder(errors)},
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=api_error_response(
                message="An unexpected internal error occurred",
                code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                data=None,
            ),
        )
