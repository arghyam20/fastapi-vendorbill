"""Reusable AI extraction service using OpenAI Vision & structured outputs."""

from dataclasses import dataclass
from decimal import Decimal

from pydantic import BaseModel, Field

from app.common.libraries.openai_client import OpenAIClientWrapper
from app.core.exceptions import ExtractionError
from app.modules.bills.extraction.document_reader import DocumentContent


class AIVendorDetails(BaseModel):
    vendor_name: str | None = None
    gst_number: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None


class AIBillItem(BaseModel):
    item_name: str | None = None
    description: str | None = None
    quantity: float | None = None
    unit: str | None = None
    rate: float | None = None
    tax_percentage: float | None = None
    tax_amount: float | None = None
    discount: float | None = 0.0
    total: float | None = None


class AIAmountDetails(BaseModel):
    subtotal: float | None = None
    discount: float | None = 0.0
    tax_amount: float | None = None
    other_charges: float | None = 0.0
    grand_total: float | None = None
    currency: str | None = "INR"


class AIExtractedBill(BaseModel):
    """Structured output schema for OpenAI Vision extraction."""

    vendor_details: AIVendorDetails = Field(default_factory=AIVendorDetails)
    invoice_number: str | None = None
    invoice_date: str | None = None
    due_date: str | None = None
    po_number: str | None = None
    items: list[AIBillItem] = Field(default_factory=list)
    amount_details: AIAmountDetails = Field(default_factory=AIAmountDetails)
    notes: str | None = None
    confidence_score: float = Field(default=0.85, ge=0.0, le=1.0)


@dataclass
class AIExtractionResult:
    """Output of the AI extraction step."""

    parsed_data: dict
    raw_ai_response: str
    confidence_score: Decimal


_SYSTEM_PROMPT = """You are an expert invoice and vendor bill data extraction engine.
Your job is to extract structured billing data into the exact provided JSON schema.

Strict rules:
1. Extract ONLY information actually present in the document text or images.
2. NEVER hallucinate, guess, or invent missing fields. Use null for any missing field.
3. Preserve ALL line items from the invoice without merging or dropping rows.
4. Do NOT alter or recalculate numbers to force totals to match; extract exact values shown.
5. Normalize dates to YYYY-MM-DD when clearly readable; otherwise preserve the raw date string.
6. Set confidence_score between 0.0 and 1.0 reflecting legibility and extraction certainty (lower for blurry scans or unclear handwriting).
"""


class AIExtractor:
    """Extracts structured invoice fields from text and images via OpenAI Vision API."""

    def __init__(self, openai_client: OpenAIClientWrapper) -> None:
        self._openai_client = openai_client

    def extract(self, document: DocumentContent) -> AIExtractionResult:
        if not document.extracted_text and not document.images_base64:
            raise ExtractionError("Document contains neither readable text nor images.")

        user_content: list[dict] = []
        prompt_text = (
            "Extract all vendor details, invoice metadata, line items, taxes, "
            "discounts, other charges, grand total, currency, and notes from this bill."
        )
        if document.extracted_text:
            prompt_text += f"\n\nExtracted Document Text:\n{document.extracted_text}"
        user_content.append({"type": "text", "text": prompt_text})

        for img_b64 in document.images_base64:
            user_content.append(
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{img_b64}",
                        "detail": "high",
                    },
                }
            )

        messages = [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ]

        parsed, raw_response = self._openai_client.create_structured_completion(
            messages=messages,
            response_format=AIExtractedBill,
            temperature=0.0,
        )
        parsed_model: AIExtractedBill = parsed  # type: ignore[assignment]
        confidence = Decimal(str(round(parsed_model.confidence_score, 4)))
        raw_dict = parsed_model.model_dump(exclude={"confidence_score"})

        return AIExtractionResult(
            parsed_data=raw_dict,
            raw_ai_response=raw_response or parsed_model.model_dump_json(),
            confidence_score=confidence,
        )
