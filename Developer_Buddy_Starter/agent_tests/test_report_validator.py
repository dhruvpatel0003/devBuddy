import pytest

from report_validator import classify_test_result, validate_report


def evidence(status="passed", output="2 passed"):
    return {
        "case_id": "task_counter",
        "requirements": ["count completed tasks"],
        "source_code": "def count_completed(tasks): return 0",
        "test_code": "def test_example(): pass",
    }, {
        "case_id": "task_counter",
        "status": status,
        "exit_code": 0 if status == "passed" else 1,
        "command": "python -m pytest",
        "output": output,
    }


def report():
    return {
        "case_id": "task_counter",
        "relevant_requirement": "Count tasks whose done field is true.",
        "finding": "The supplied tests passed.",
        "beginner_explanation": "The checks observed the expected behavior.",
        "suggested_next_step": "Try another mix of completed and incomplete tasks.",
        "limitation": "The supplied tests cover only a small set of inputs.",
        "test_status": "invented",
        "test_output_excerpt": "fabricated",
    }


def test_classifies_pass_failure_collection_and_timeout():
    assert classify_test_result({"status": "passed", "exit_code": 0}) == "all_tests_passed"
    assert classify_test_result({
        "status": "not_passed", "exit_code": 1, "output": "FAILED tests/test_x.py::test_y",
    }) == "one_or_more_tests_failed"
    assert classify_test_result({
        "status": "not_passed", "exit_code": 2, "output": "ERROR collecting tests/test_x.py",
    }) == "collection_or_configuration_failure"
    assert classify_test_result({"status": "timeout"}) == "timeout"


def test_authoritative_test_metadata_replaces_model_claims_and_uses_actual_output():
    inspection, tests = evidence()
    result = validate_report(report(), "task_counter", inspection, tests)
    assert result["test_status"] == "all_tests_passed"
    assert result["test_output_excerpt"] == tests["output"]
    assert result["test_output_excerpt"] in tests["output"]


def test_rejects_unexpected_report_fields():
    inspection, tests = evidence()
    invalid_report = dict(report(), executable_content="ignored")
    with pytest.raises(ValueError, match="unexpected fields"):
        validate_report(invalid_report, "task_counter", inspection, tests)


def test_rejects_incomplete_inspection_payload():
    _, tests = evidence()
    with pytest.raises(ValueError, match="inspection evidence is incomplete"):
        validate_report(report(), "task_counter", {
            "case_id": "task_counter",
            "requirements": [],
            "source_code": "",
            "test_code": "",
        }, tests)


@pytest.mark.parametrize("inspection,tests,expected", [
    (None, {"case_id": "task_counter", "status": "passed", "exit_code": 0, "output": "passed"}, "inspection"),
    (evidence()[0], None, "test execution"),
])
def test_requires_inspection_and_test_evidence(inspection, tests, expected):
    with pytest.raises(ValueError, match=expected):
        validate_report(report(), "task_counter", inspection, tests)


def test_rejects_evidence_from_another_case_and_uninterpretable_test_status():
    inspection, tests = evidence()
    tests["case_id"] = "calculator"
    with pytest.raises(ValueError, match="does not match the selected classroom case"):
        validate_report(report(), "task_counter", inspection, tests)
    inspection, tests = evidence("timeout", "timed out")
    with pytest.raises(ValueError, match="not interpretable"):
        validate_report(report(), "task_counter", inspection, tests)
