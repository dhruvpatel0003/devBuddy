"""Evidence-based test classification and deterministic report validation."""

import re
from typing import Any, Dict, Mapping, Optional


REQUIRED_REPORT_FIELDS = (
    "relevant_requirement",
    "finding",
    "beginner_explanation",
    "suggested_next_step",
    "limitation",
)
MAX_REPORT_FIELD_LENGTH = 3000


def has_valid_inspection(inspection: Mapping[str, Any]) -> bool:
    requirements = inspection.get("requirements")
    source_code = inspection.get("source_code")
    test_code = inspection.get("test_code")
    return (
        isinstance(requirements, list)
        and bool(requirements)
        and all(isinstance(item, str) and item.strip() for item in requirements)
        and isinstance(source_code, str)
        and bool(source_code.strip())
        and isinstance(test_code, str)
        and bool(test_code.strip())
    )


def classify_test_result(observation: Mapping[str, Any]) -> str:
    status = observation.get("status")
    output = str(observation.get("output", ""))
    if status == "timeout":
        return "timeout"
    if status == "execution_error":
        return "tool_execution_failure"
    if status not in {"passed", "not_passed"}:
        return "status_unavailable"
    if status == "passed" and observation.get("exit_code") == 0:
        return "all_tests_passed"
    if status == "not_passed":
        collection_markers = (
            "ERROR collecting",
            "error during collection",
            "ImportError while loading conftest",
            "no tests ran",
            "pytest: error:",
        )
        if any(marker.lower() in output.lower() for marker in collection_markers):
            return "collection_or_configuration_failure"
        if re.search(r"={2,}\s+\d+\s+failed", output) or re.search(
            r"FAILED\s+\S+::", output
        ):
            return "one_or_more_tests_failed"
        return "test_status_unavailable"
    return "test_status_unavailable"


def validate_report(
    report: Mapping[str, Any],
    selected_case: str,
    inspection: Optional[Mapping[str, Any]],
    test_observation: Optional[Mapping[str, Any]],
) -> Dict[str, Any]:
    if inspection is None:
        raise ValueError("A source inspection is required before completing a report.")
    if test_observation is None:
        raise ValueError("Actual test execution evidence is required before completing a report.")
    if not has_valid_inspection(inspection):
        raise ValueError("The source inspection evidence is incomplete.")
    if inspection.get("case_id") != selected_case or test_observation.get("case_id") != selected_case:
        raise ValueError("The evidence does not match the selected classroom case.")
    classification = classify_test_result(test_observation)
    if classification in {"status_unavailable", "test_status_unavailable", "tool_execution_failure", "timeout"}:
        raise ValueError("The test result is not interpretable enough for a completed report.")

    result = dict(report)
    if result.get("case_id") != selected_case:
        raise ValueError("The report does not match the selected classroom case.")
    allowed_fields = {
        "case_id",
        *REQUIRED_REPORT_FIELDS,
        "test_status",
        "test_output_excerpt",
    }
    if set(result) - allowed_fields:
        raise ValueError("The report contains unexpected fields.")
    for field in REQUIRED_REPORT_FIELDS:
        value = result.get(field)
        if not isinstance(value, str) or not value.strip() or len(value) > MAX_REPORT_FIELD_LENGTH:
            raise ValueError("The report is missing a required, reasonably sized text field.")

    output = str(test_observation.get("output", ""))
    excerpt = output[-1200:]
    result.update(
        {
            "case_id": selected_case,
            "test_status": classification,
            "test_command": test_observation.get("command"),
            "test_exit_code": test_observation.get("exit_code"),
            "test_output_excerpt": excerpt,
        }
    )
    if result["test_output_excerpt"] not in output:
        raise ValueError("The test-output excerpt is not present in the actual tool output.")
    return result
