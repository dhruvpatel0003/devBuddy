import pytest

from config import Settings
from model_client import GeminiModelClient, ModelClientError


def test_missing_api_key_is_reported_without_constructing_client():
    with pytest.raises(ModelClientError, match="not configured") as error:
        GeminiModelClient(Settings(api_key=None, model="gemini-test"))
    assert error.value.category == "missing_credentials"


def test_missing_model_is_reported_instead_of_assuming_free_tier_availability():
    with pytest.raises(ModelClientError, match="currently eligible Gemini model") as error:
        GeminiModelClient(Settings(api_key="test-key", model=None))
    assert error.value.category == "missing_model"


def test_gemini_request_is_json_and_retries_are_disabled(monkeypatch):
    client = GeminiModelClient(Settings(api_key="test-key", model="gemini-test"))
    assert client._client._api_client._http_options.retry_options.attempts == 1
    monkeypatch.setattr(
        client._client.models,
        "generate_content",
        lambda **kwargs: type("Response", (), {"text": '{"action":"tool_call"}'})(),
    )
    result = client.select_action("system prompt", {"selected_case": "calculator"})
    assert result == {"action": "tool_call"}


@pytest.mark.parametrize(
    "code,category",
    [
        (400, "invalid_request"),
        (401, "credentials"),
        (403, "credentials"),
        (404, "model_not_found"),
        (408, "timeout"),
        (429, "rate_limit"),
        (503, "service_unavailable"),
        (504, "timeout"),
    ],
)
def test_provider_errors_are_mapped_without_exposing_provider_details(monkeypatch, code, category):
    from google.genai import errors

    client = GeminiModelClient(Settings(api_key="test-key", model="gemini-test"))

    def fail(**kwargs):
        raise errors.APIError(code, {"message": "provider-internal-detail"})

    monkeypatch.setattr(client._client.models, "generate_content", fail)
    with pytest.raises(ModelClientError) as error:
        client.select_action("system prompt", {})
    assert error.value.category == category
    assert "provider-internal-detail" not in str(error.value)


def test_malformed_provider_json_is_reported(monkeypatch):
    client = GeminiModelClient(Settings(api_key="test-key", model="gemini-test"))
    monkeypatch.setattr(
        client._client.models,
        "generate_content",
        lambda **kwargs: type("Response", (), {"text": "not-json"})(),
    )
    with pytest.raises(ModelClientError, match="not valid JSON"):
        client.select_action("system prompt", {})
