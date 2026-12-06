"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Any
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "vendor-bill-ai"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "mysql+pymysql://root:password@localhost:3306/vendor_bill_ai"

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"

    UPLOAD_DIR: str = "storage/original_bills"
    MAX_UPLOAD_SIZE_MB: int = 20

    OCR_ENGINE: str = "tesseract"
    TESSERACT_CMD: str = ""
    OCR_LANGUAGE: str = "eng"

    @field_validator("DEBUG", mode="before")
    @classmethod
    def _parse_debug_flag(cls, value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in {"1", "true", "yes", "on"}:
                return True
            if lowered in {"0", "false", "no", "off"}:
                return False
            return False
        return bool(value)

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        if not path.is_absolute():
            path = Path(__file__).resolve().parents[2] / path
        return path


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
