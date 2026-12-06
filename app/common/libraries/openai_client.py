"""Reusable OpenAI client wrapper for Vision and structured extraction."""

from openai import OpenAI

from app.core.config import Settings
from app.core.exceptions import ExtractionError


class OpenAIClientWrapper:
    """Thin wrapper around the OpenAI SDK for structured vision/text extraction."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: OpenAI | None = None

    @property
    def is_configured(self) -> bool:
        return bool(
            self._settings.OPENAI_API_KEY
            and self._settings.OPENAI_API_KEY != "your-openai-api-key-here"
        )

    def _get_client(self) -> OpenAI:
        if not self.is_configured:
            raise ExtractionError(
                "OPENAI_API_KEY is not configured. Please set it in your environment."
            )
        if self._client is None:
            self._client = OpenAI(api_key=self._settings.OPENAI_API_KEY)
        return self._client

    def create_structured_completion(
        self,
        *,
        messages: list[dict],
        response_format: type,
        temperature: float = 0.0,
    ) -> tuple[object, str]:
        """Call OpenAI chat completions with Pydantic structured output."""
        client = self._get_client()
        completion = client.chat.completions.parse(
            model=self._settings.OPENAI_MODEL,
            messages=messages,
            response_format=response_format,
            temperature=temperature,
        )
        message = completion.choices[0].message
        raw_content = message.content or ""
        if message.parsed is None:
            raise ExtractionError("AI model did not return a valid structured BillSchema.")
        return message.parsed, raw_content
