"""OCR service with OpenCV preprocessing and Tesseract/PaddleOCR support."""

import io
import logging

import cv2
import numpy as np
from PIL import Image
import pytesseract

from app.core.config import Settings

logger = logging.getLogger(__name__)


class OCRService:
    """Extracts text from images using preprocessing + Tesseract (or PaddleOCR)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        if settings.TESSERACT_CMD:
            pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD

    def preprocess_image(self, image_bytes: bytes) -> Image.Image:
        """Apply grayscale, denoising, and adaptive thresholding for cleaner OCR."""
        np_arr = np.frombuffer(image_bytes, dtype=np.uint8)
        img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if img is None:
            # Fallback to Pillow if OpenCV cannot decode
            return Image.open(io.BytesIO(image_bytes)).convert("L")

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        denoised = cv2.fastNlMeansDenoising(gray, h=10)
        thresh = cv2.adaptiveThreshold(
            denoised,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            31,
            11,
        )
        return Image.fromarray(thresh)

    def extract_text(self, image_bytes: bytes) -> str:
        """Run OCR on image bytes; returns empty string if OCR binary is unavailable."""
        try:
            processed = self.preprocess_image(image_bytes)
            text = pytesseract.image_to_string(
                processed,
                lang=self._settings.OCR_LANGUAGE,
            )
            return text.strip()
        except pytesseract.TesseractNotFoundError:
            logger.warning(
                "Tesseract binary not found; falling back to Vision AI extraction only."
            )
            return ""
        except Exception as exc:
            logger.warning("OCR extraction failed: %s", exc)
            return ""
