"""Validation for model-selected actions before any bundled tool is run."""

import json
from typing import Any, Dict, Mapping

from config import MAX_MODEL_RESPONSE_LENGTH
from tools import CASES, TOOL_DESCRIPTIONS


class ActionValidationError(ValueError):
    """Raised when an LLM response is not a permitted agent action."""


ALLOWED_TOOLS = {item["name"] for item in TOOL_DESCRIPTIONS}


def parse_action(response: Any, selected_case: str) -> Dict[str, Any]:
    if isinstance(response, str):
        if len(response) > MAX_MODEL_RESPONSE_LENGTH:
            raise ActionValidationError("The model response was too large.")
        try:
            response = json.loads(response)
        except json.JSONDecodeError as exc:
            raise ActionValidationError("The model response was not valid JSON.") from exc
    if not isinstance(response, Mapping):
        raise ActionValidationError("The model response must be a JSON object.")

    action_type = response.get("action")
    reason = response.get("reason", "")
    if not isinstance(reason, str) or len(reason) > 400:
        raise ActionValidationError("The action rationale must be a short string.")

    if action_type == "tool_call":
        if set(response) - {"action", "tool", "arguments", "reason"}:
            raise ActionValidationError("The tool action contains unexpected fields.")
        tool_name = response.get("tool")
        if not isinstance(tool_name, str) or tool_name not in ALLOWED_TOOLS:
            raise ActionValidationError("That tool is not available.")
        arguments = response.get("arguments")
        if not isinstance(arguments, Mapping) or set(arguments) != {"case_id"}:
            raise ActionValidationError("Tool arguments must contain only case_id.")
        case_id = arguments.get("case_id")
        if not isinstance(case_id, str) or case_id not in CASES:
            raise ActionValidationError("That classroom case is not supported.")
        if case_id != selected_case:
            raise ActionValidationError("The requested case does not match the selected case.")
        return {
            "action": action_type,
            "tool": tool_name,
            "arguments": {"case_id": case_id},
            "reason": reason,
        }

    if action_type == "final_answer":
        if set(response) - {"action", "report", "reason"}:
            raise ActionValidationError("The final action contains unexpected fields.")
        report = response.get("report")
        if not isinstance(report, Mapping):
            raise ActionValidationError("The final report must be a JSON object.")
        if report.get("case_id") != selected_case:
            raise ActionValidationError("The final report case does not match the selection.")
        return {
            "action": action_type,
            "report": dict(report),
            "reason": reason,
        }

    raise ActionValidationError("The model selected an unsupported action.")
