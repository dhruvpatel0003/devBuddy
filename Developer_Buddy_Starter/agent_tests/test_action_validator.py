import pytest

from action_validator import ActionValidationError, parse_action


def test_accepts_valid_tool_action():
    action = {
        "action": "tool_call",
        "tool": "inspect_case",
        "arguments": {"case_id": "calculator"},
        "reason": "Read the requirements and source.",
    }
    assert parse_action(action, "calculator")["tool"] == "inspect_case"


@pytest.mark.parametrize(
    "action",
    [
        {"action": "tool_call", "tool": "shell", "arguments": {"case_id": "calculator"}, "reason": "x"},
        {"action": "tool_call", "tool": "run_checks", "arguments": {"case_id": "missing"}, "reason": "x"},
        {"action": "tool_call", "tool": "run_checks", "arguments": {"case_id": "task_counter"}, "reason": "x"},
        {"action": "tool_call", "tool": "run_checks", "arguments": {"case_id": "calculator", "path": "x"}, "reason": "x"},
        {"action": "tool_call", "tool": [], "arguments": {"case_id": "calculator"}, "reason": "x"},
        {"action": "tool_call", "tool": "run_checks", "arguments": {"case_id": []}, "reason": "x"},
        {"action": "not-an-action", "reason": "x"},
    ],
)
def test_rejects_unsafe_or_unsupported_actions(action):
    with pytest.raises(ActionValidationError):
        parse_action(action, "calculator")


def test_rejects_malformed_json():
    with pytest.raises(ActionValidationError, match="valid JSON"):
        parse_action("{bad json", "calculator")
