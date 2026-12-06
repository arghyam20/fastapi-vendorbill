"""Secure file validation and storage helper."""

from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4
import zipfile
import io

from fastapi import UploadFile

from app.common.constants.bill_constants import ALLOWED_EXTENSIONS, DocumentCategory
from app.core.config import Settings
from app.core.exceptions import FileValidationError


@dataclass(frozen=True)
class SavedFileInfo:
    """Metadata for a validated and safely persisted uploaded file."""

    original_filename: str
    stored_filename: str
    file_path: str
    file_type: str
    file_size: int
    extension: str
    category: DocumentCategory


def _detect_signature(header: bytes, extension: str) -> bool:
    """Verify file magic bytes match the declared extension."""
    if extension == ".pdf":
        return header.startswith(b"%PDF-")
    if extension == ".png":
        return header.startswith(b"\x89PNG\r\n\x1a\n")
    if extension in {".jpg", ".jpeg"}:
        return header.startswith(b"\xff\xd8\xff")
    if extension == ".xlsx":
        return header.startswith(b"PK\x03\x04")
    if extension == ".xls":
        return header.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1")
    return False


def _verify_xlsx_structure(content: bytes) -> bool:
    """Ensure an .xlsx file is a valid ZIP archive containing workbook metadata."""
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            names = set(zf.namelist())
            return "[Content_Types].xml" in names
    except zipfile.BadZipFile:
        return False


async def validate_and_save_upload(
    upload_file: UploadFile, settings: Settings
) -> SavedFileInfo:
    """Validate extension, MIME/magic bytes, and size; save with a safe unique name."""
    raw_filename = (upload_file.filename or "").strip()
    if not raw_filename:
        raise FileValidationError("Uploaded file must have a valid filename.")

    # Prevent path traversal by taking only the basename
    safe_original_name = Path(raw_filename).name
    if not safe_original_name or safe_original_name in {".", ".."}:
        raise FileValidationError("Invalid filename.")

    extension = Path(safe_original_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_EXTENSIONS.keys()))
        raise FileValidationError(
            f"Unsupported file extension '{extension}'. Allowed: {allowed}"
        )

    category, canonical_mime = ALLOWED_EXTENSIONS[extension]

    # Read up to max_upload_size_bytes + 1 to enforce size limit safely
    max_bytes = settings.max_upload_size_bytes
    content = await upload_file.read(max_bytes + 1)
    if not content:
        raise FileValidationError("Uploaded file is empty.")
    if len(content) > max_bytes:
        raise FileValidationError(
            f"File exceeds maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB."
        )

    if not _detect_signature(content[:16], extension):
        raise FileValidationError(
            f"File content signature does not match '{extension}' format."
        )

    if extension == ".xlsx" and not _verify_xlsx_structure(content):
        raise FileValidationError("Corrupted or invalid .xlsx workbook.")

    upload_dir = settings.upload_path.resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)

    unique_name = f"{uuid4().hex}{extension}"
    destination = (upload_dir / unique_name).resolve()

    # Defense-in-depth path traversal check
    if destination.parent != upload_dir:
        raise FileValidationError("Invalid storage path resolved.")

    destination.write_bytes(content)

    return SavedFileInfo(
        original_filename=safe_original_name,
        stored_filename=unique_name,
        file_path=str(destination),
        file_type=canonical_mime,
        file_size=len(content),
        extension=extension,
        category=category,
    )
