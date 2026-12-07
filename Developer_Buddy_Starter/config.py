"""Application configuration loaded from Streamlit Secrets or environment variables."""

import os
from dataclasses import dataclass
from typing import Mapping, Optional


DEFAULT_MODEL: Optional[str] = None
MAX_TOOL_EXECUTIONS = 4
MAX_MODEL_CALLS = 5
MAX_TASK_LENGTH = 2000
MAX_MODEL_RESPONSE_LENGTH = 20000


@dataclass(frozen=True)
class Settings:
    api_key: Optional[str]
    model: Optional[str]


def load_settings(secrets: Optional[Mapping[str, object]] = None) -> Settings:
    """Prefer explicitly supplied Streamlit secrets, then environment values."""
    secrets = secrets or {}
    api_key = secrets.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")
    model = secrets.get("GEMINI_MODEL") or os.getenv("GEMINI_MODEL") or DEFAULT_MODEL
    return Settings(
        api_key=str(api_key).strip() if api_key else None,
        model=str(model).strip() if model else None,
    )
