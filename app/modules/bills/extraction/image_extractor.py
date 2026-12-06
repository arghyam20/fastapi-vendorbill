"""Image extraction using Pillow/OpenCV, base64 encoding, and OCRService."""

import base64
from dataclasses import dataclass
import io
from pathlib import Path

from PIL import Image, UnidentifiedImageError

from app.core.exceptions import ExtractionError
from app.modules.bills.extraction.ocr_service import OCRService


@dataclass
class ImageExtractionOutput:
    text: str
    images_base64: list[str]


class ImageExtractor:
    """Reads JPG/PNG bills (including scanned & handwritten) for OCR and Vision AI."""

    def __init__(self, ocr_service: OCRService) -> None:
        self._ocr_service = ocr_service

    def extract(self, file_path: str) -> ImageExtractionOutput:
        raw_bytes = Path(file_path).read_bytes()
        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                rgb_img = img.convert("RGB")
                buf = io.BytesIO()
                rgb_img.save(buf, format="PNG")
                png_bytes = buf.getvalue()
        except (UnidentifiedImageError, OSError) as exc:
            raise ExtractionError(f"Corrupted or unreadable image file: {exc}") from exc

        ocr_text = self._ocr_service.extract_text(png_bytes)
        encoded = base64.b64encode(png_bytes).decode("ascii")
        return ImageExtractionOutput(text=ocr_text, images_base64=[encoded])
