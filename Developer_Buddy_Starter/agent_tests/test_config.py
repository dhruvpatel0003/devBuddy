from config import DEFAULT_MODEL, MAX_MODEL_CALLS, MAX_TOOL_EXECUTIONS, load_settings


def test_settings_prefers_secrets_then_environment(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "environment-key")
    monkeypatch.setenv("GEMINI_MODEL", "environment-model")
    settings = load_settings({"GEMINI_API_KEY": "secret-key", "GEMINI_MODEL": "secret-model"})
    assert settings.api_key == "secret-key"
    assert settings.model == "secret-model"


def test_settings_default_without_credentials_and_budgets_are_bounded(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    settings = load_settings()
    assert settings.api_key is None
    assert settings.model is None
    assert DEFAULT_MODEL is None
    assert MAX_TOOL_EXECUTIONS == 4
    assert MAX_MODEL_CALLS == 5
