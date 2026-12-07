from pathlib import Path

from streamlit.testing.v1 import AppTest

from agent_controller import DEFAULT_TASK


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def test_app_starts_without_credentials_and_exposes_required_controls():
    app = AppTest.from_file(str(APP_PATH)).run()
    assert not app.exception
    assert any("DevBuddy" in element.value for element in app.markdown)
    assert [element.label for element in app.button[:2]] == ["Run my buddy", "Reset"]
    assert app.selectbox[0].label == "Choose a classroom case"
    assert app.text_area[0].value == DEFAULT_TASK


def test_reset_clears_session_investigation_and_restores_defaults():
    app = AppTest.from_file(str(APP_PATH)).run()
    app.session_state["investigation"] = {"case_id": "task_counter", "report": {"finding": "old"}}
    app.session_state["replay_record"] = {"case_id": "task_counter", "report": {"finding": "saved"}}
    app.session_state["task_request"] = "old request"
    app.session_state["case_selector"] = "task_counter"
    app.run()
    app.button[1].click().run()
    assert not app.exception
    assert "investigation" not in app.session_state
    assert "replay_record" not in app.session_state
    assert app.text_area[0].value == DEFAULT_TASK
    assert app.selectbox[0].value == "calculator"


def test_missing_credentials_show_error_instead_of_fake_success(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    app = AppTest.from_file(str(APP_PATH)).run()
    app.button[0].click().run()
    assert not app.exception
    assert any("Gemini access is not configured" in item.value for item in app.error)
