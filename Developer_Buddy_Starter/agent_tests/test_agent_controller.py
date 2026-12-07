from agent_controller import AgentController
from model_client import ModelClientError


def inspection(case_id):
    return {
        "case_id": case_id,
        "requirements": ["The case works as specified."],
        "source_code": "def example(): return True",
        "test_code": "def test_example(): assert example()",
    }


def fake_test_observation(case_id):
    return {
        "case_id": case_id,
        "status": "passed",
        "exit_code": 0,
        "command": "python -m pytest -q",
        "output": "3 passed in 0.01s",
    }


def final(case_id="task_counter"):
    return {
        "action": "final_answer",
        "reason": "Both tools returned evidence.",
        "report": {
            "case_id": case_id,
            "relevant_requirement": "The selected case follows its requirements.",
            "finding": "The supplied checks passed.",
            "beginner_explanation": "The observed checks agree with the requirement.",
            "suggested_next_step": "Try another input.",
            "limitation": "The supplied test set is small.",
        },
    }


class FakeModel:
    def __init__(self, actions):
        self.actions = list(actions)
        self.contexts = []

    def select_action(self, system_prompt, context):
        self.contexts.append(context)
        return self.actions.pop(0)


def run(actions, tools=None):
    model = FakeModel(actions)
    controller = AgentController(model, "fake-test-model", tools=tools)
    state = controller.investigate("task_counter", "Explain the result simply.")
    return state, model


def test_returns_observations_to_model_and_completes_after_dynamic_actions():
    state, model = run([
        {
            "action": "tool_call",
            "tool": "run_checks",
            "arguments": {"case_id": "task_counter"},
            "reason": "Run the actual supplied tests.",
        },
        {
            "action": "tool_call",
            "tool": "inspect_case",
            "arguments": {"case_id": "task_counter"},
            "reason": "Read the written requirements.",
        },
        final(),
    ], {
        "inspect_case": inspection,
        "run_checks": fake_test_observation,
    })
    assert state.status == "completed"
    assert state.model_calls == 3
    assert state.tool_executions == 2
    assert model.contexts[1]["observations"][0]["result"]["output"] == "3 passed in 0.01s"
    assert state.report["test_status"] == "all_tests_passed"


def test_rejects_premature_final_and_requests_missing_evidence():
    state, model = run([
        final(),
        {
            "action": "tool_call",
            "tool": "inspect_case",
            "arguments": {"case_id": "task_counter"},
            "reason": "Inspect the selected case.",
        },
        {
            "action": "tool_call",
            "tool": "run_checks",
            "arguments": {"case_id": "task_counter"},
            "reason": "Collect test evidence.",
        },
        final(),
    ], {"inspect_case": inspection, "run_checks": fake_test_observation})
    assert state.status == "completed"
    assert "rejected" in model.contexts[1]["controller_feedback"]
    assert state.report is not None


def test_tool_execution_budget_is_enforced():
    actions = [{
        "action": "tool_call",
        "tool": "inspect_case",
        "arguments": {"case_id": "task_counter"},
        "reason": "Inspect evidence.",
    }] * 5
    state, _ = run(actions, {"inspect_case": inspection, "run_checks": fake_test_observation})
    assert state.tool_executions == 4
    assert state.model_calls <= 5
    assert state.status == "incomplete"


def test_model_call_budget_is_enforced_and_final_slot_is_reserved():
    actions = [
        {"action": "tool_call", "tool": "inspect_case", "arguments": {"case_id": "task_counter"}, "reason": "Inspect."},
        {"action": "tool_call", "tool": "run_checks", "arguments": {"case_id": "task_counter"}, "reason": "Test."},
        "{malformed",
        {"action": "unsupported"},
        final(),
    ]
    state, _ = run(actions, {"inspect_case": inspection, "run_checks": fake_test_observation})
    assert state.status == "completed"
    assert state.model_calls == 5
    assert state.model_calls <= 5


def test_tool_failure_and_missing_test_evidence_never_create_completed_report():
    state, _ = run([
        {
            "action": "tool_call",
            "tool": "inspect_case",
            "arguments": {"case_id": "task_counter"},
            "reason": "Inspect.",
        },
        final(),
        final(),
        final(),
    ], {"inspect_case": inspection, "run_checks": fake_test_observation})
    assert state.status == "incomplete"
    assert state.report is None


def test_tool_timeout_is_captured_as_actual_evidence_but_not_completed():
    def timeout(case_id):
        return {"case_id": case_id, "status": "timeout", "output": "Test run timed out."}

    state, _ = run([
        {
            "action": "tool_call",
            "tool": "inspect_case",
            "arguments": {"case_id": "task_counter"},
            "reason": "Inspect.",
        },
        {
            "action": "tool_call",
            "tool": "run_checks",
            "arguments": {"case_id": "task_counter"},
            "reason": "Run supplied checks.",
        },
        final(),
        final(),
        final(),
    ], {"inspect_case": inspection, "run_checks": timeout})
    assert state.status == "incomplete"
    assert state.test_observation["status"] == "timeout"


def test_separate_investigations_do_not_reuse_evidence_between_cases():
    first, _ = run([
        {
            "action": "tool_call",
            "tool": "inspect_case",
            "arguments": {"case_id": "task_counter"},
            "reason": "Inspect this case.",
        },
        {
            "action": "tool_call",
            "tool": "run_checks",
            "arguments": {"case_id": "task_counter"},
            "reason": "Run this case's tests.",
        },
        final(),
    ], {"inspect_case": inspection, "run_checks": fake_test_observation})

    calculator_model = FakeModel([
        {
            "action": "tool_call",
            "tool": "inspect_case",
            "arguments": {"case_id": "calculator"},
            "reason": "Inspect the calculator separately.",
        },
        {
            "action": "tool_call",
            "tool": "run_checks",
            "arguments": {"case_id": "calculator"},
            "reason": "Run the calculator's tests.",
        },
        final("calculator"),
    ])
    calculator_controller = AgentController(
        calculator_model,
        "fake-test-model",
        tools={"inspect_case": inspection, "run_checks": fake_test_observation},
    )
    second = calculator_controller.investigate("calculator", "Explain calculator evidence.")
    assert first.case_id == "task_counter"
    assert second.case_id == "calculator"
    assert all(item["result"]["case_id"] == "calculator" for item in second.observations)


def test_model_service_failure_is_counted_and_reported_without_retry():
    class UnavailableModel:
        def select_action(self, system_prompt, context):
            raise ModelClientError("service_unavailable", "The model service is unavailable.")

    controller = AgentController(UnavailableModel(), "fake-test-model")
    state = controller.investigate("task_counter", "Explain the result.")
    assert state.status == "failed"
    assert state.model_calls == 1
    assert "unavailable" in state.error
    assert state.trace[0]["elapsed_seconds"] >= 0
