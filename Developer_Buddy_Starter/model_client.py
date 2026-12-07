"""Bounded JSON-action client for Google's official Gemini Developer API SDK."""

import json
from typing import Any, Mapping

from config import MAX_MODEL_RESPONSE_LENGTH, Settings


class ModelClientError(RuntimeError):
    """A user-safe model service error with a stable category."""

    def __init__(self, category: str, message: str):
        super().__init__(message)
        self.category = category


class GeminiModelClient:
    def __init__(self, settings: Settings, timeout_seconds: int = 30):
        if not settings.api_key:
            raise ModelClientError(
                "missing_credentials",
                "Gemini access is not configured. Add GEMINI_API_KEY to Streamlit Secrets or the environment.",
            )
        if not settings.model:
            raise ModelClientError(
                "missing_model",
                "Choose a currently eligible Gemini model and set its ID in GEMINI_MODEL.",
            )
        try:
            from google import genai
            from google.genai import types
        except ImportError as exc:
            raise ModelClientError(
                "missing_dependency", "The Gemini SDK is unavailable. Install the listed project dependencies."
            ) from exc
        self._types = types
        self._client = genai.Client(
            api_key=settings.api_key,
            http_options=types.HttpOptions(
                timeout=timeout_seconds * 1000,
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )
        self.model = settings.model

    def select_action(self, system_prompt: str, context: Mapping[str, Any]) -> Any:
        try:
            from google.genai import errors
            import httpx
        except ImportError as exc:
            raise ModelClientError(
                "missing_dependency", "The Gemini SDK dependencies are unavailable."
            ) from exc

        prompt = json.dumps(context, ensure_ascii=True, separators=(",", ":"))
        try:
            response = self._client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=self._types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    temperature=0.2,
                ),
            )
        except errors.APIError as exc:
            status = getattr(exc, "code", None) or getattr(exc, "status_code", None)
            if status == 429:
                raise ModelClientError(
                    "rate_limit", "Gemini is temporarily rate-limited. Please try again later."
                ) from exc
            if status in {401, 403}:
                raise ModelClientError(
                    "credentials", "Gemini rejected the configured credentials or model access."
                ) from exc
            if status == 404:
                raise ModelClientError(
                    "model_not_found",
                    "Gemini could not find or access the configured model. Check GEMINI_MODEL for an exact model ID available to this API key.",
                ) from exc
            if status == 400:
                raise ModelClientError(
                    "invalid_request",
                    "Gemini rejected the request for this model. Verify the model ID and its supported API features.",
                ) from exc
            if status in {408, 504}:
                raise ModelClientError(
                    "timeout", "Gemini did not respond before the request timed out."
                ) from exc
            if isinstance(status, int) and status >= 500:
                raise ModelClientError(
                    "service_unavailable",
                    "Gemini is temporarily unavailable (HTTP {0}). Please try again later.".format(status),
                ) from exc
            if isinstance(status, int):
                raise ModelClientError(
                    "provider_error",
                    "Gemini rejected the request (HTTP {0}). Check the model ID and API configuration.".format(status),
                ) from exc
            raise ModelClientError(
                "service_unavailable", "Gemini could not complete the request. Please try again later."
            ) from exc
        except httpx.TimeoutException as exc:
            raise ModelClientError(
                "timeout", "Gemini did not respond before the request timed out."
            ) from exc
        except httpx.HTTPError as exc:
            raise ModelClientError(
                "service_unavailable", "Gemini is temporarily unavailable. Please try again later."
            ) from exc

        text = getattr(response, "text", None)
        if not isinstance(text, str) or not text.strip():
            raise ModelClientError("malformed_response", "Gemini returned an empty response.")
        if len(text) > MAX_MODEL_RESPONSE_LENGTH:
            raise ModelClientError("malformed_response", "Gemini's response exceeded the size limit.")
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise ModelClientError(
                "malformed_response", "Gemini returned a response that was not valid JSON."
            ) from exc
