"""Standardized API response models and builder helpers."""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """Consistent API response envelope."""

    model_config = ConfigDict(from_attributes=True)
    success: bool
    code: int
    message: str
    data: T | None = None


def api_response(
    data: Any = None,
    message: str = "Success",
    code: int = 200,
    success: bool = True,
) -> dict[str, Any]:
    return {
        "success": success,
        "code": code,
        "message": message,
        "data": data,
    }


def api_error_response(
    message: str = "An error occurred",
    code: int = 400,
    data: Any = None,
) -> dict[str, Any]:
    return {
        "success": False,
        "code": code,
        "message": message,
        "data": data,
    }
