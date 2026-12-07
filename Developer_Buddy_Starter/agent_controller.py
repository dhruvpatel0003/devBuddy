"""Small, bounded controller for model-selected bundled-tool investigations."""

import subprocess
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Mapping, Optional

from action_validator import ActionValidationError, parse_action
from config import MAX_MODEL_CALLS, MAX_TASK_LENGTH, MAX_TOOL_EXECUTIONS
from model_client import ModelClientError
from report_validator import has_valid_inspection, validate_report
from tools import CASES, inspect_case, run_checks


DEFAULT_TASK = "Investigate this program and explain the most important result to a beginner."
DEFAULT_PROMPT_PATH = Path(__file__).resolve().parent / "system_prompt.txt"


@dataclass
class InvestigationState:
    investigation_id: str
    case_id: str
    task: str
    model_id: str
    started_at_utc: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    status: str = "idle"
    mode: str = "live"
    model_calls: int = 0
    tool_executions: int = 0
    started_at: Optional[float] = None
    elapsed_seconds: float = 0.0
    messages: List[Dict[str, Any]] = field(default_factory=list)
    observations: List[Dict[str, Any]] = field(default_factory=list)
    trace: List[Dict[str, Any]] = field(default_factory=list)
    inspection: Optional[Dict[str, Any]] = None
    test_observation: Optional[Dict[str, Any]] = None
    report: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

    def to_record(self) -> Dict[str, Any]:
        record = asdict(self)
        record.pop("started_at", None)
        return record


class AgentController:
    def __init__(
        self,
        model_client: Any,
        model_id: str,
        tools: Optional[Mapping[str, Callable[[str], Mapping[str, Any]]]] = None,
        prompt_path: Path = DEFAULT_PROMPT_PATH,
    ):
        self.model_client = model_client
        self.model_id = model_id
        self.tools = tools if tools is not None else {
            "inspect_case": inspect_case,
            "run_checks": run_checks,
        }
        self.system_prompt = prompt_path.read_text(encoding="utf-8")

    def investigate(self, case_id: str, task: str) -> InvestigationState:
        if case_id not in CASES:
            raise ValueError("Choose one of the bundled classroom cases.")
        if not isinstance(task, str) or not task.strip() or len(task) > MAX_TASK_LENGTH:
            raise ValueError("Enter a task between 1 and 2,000 characters.")

        state = InvestigationState(
            investigation_id=uuid.uuid4().hex,
            case_id=case_id,
            task=task.strip(),
            model_id=self.model_id,
            status="running",
            started_at=time.monotonic(),
        )
        feedback = None

        while state.model_calls < MAX_MODEL_CALLS:
            has_all_evidence = state.inspection is not None and state.test_observation is not None
            final_only = state.model_calls == MAX_MODEL_CALLS - 1
            if final_only and not has_all_evidence:
                state.status = "incomplete"
                state.error = "The model-call budget is reserved for a final evidence-based report, but required evidence is missing."
                break

            context = {
                "selected_case": state.case_id,
                "user_task": state.task,
                "available_tools": ["inspect_case", "run_checks"],
                "inspection_available": state.inspection is not None,
                "test_execution_available": state.test_observation is not None,
                "tool_executions_used": state.tool_executions,
                "tool_execution_limit": MAX_TOOL_EXECUTIONS,
                "model_calls_used_including_this_request": state.model_calls + 1,
                "model_call_limit": MAX_MODEL_CALLS,
                "final_answer_only": final_only,
                "observations": state.observations,
                "recent_activity": [
                    {
                        "action": item["action"],
                        "reason": item["reason"],
                        "status": item["status"],
                    }
                    for item in state.trace[-8:]
                ],
                "controller_feedback": feedback,
            }
            state.model_calls += 1
            model_started = time.monotonic()
            try:
                raw_action = self.model_client.select_action(self.system_prompt, context)
            except ModelClientError as exc:
                model_elapsed = time.monotonic() - model_started
                state.error = str(exc)
                state.status = "failed"
                state.trace.append(
                    self._trace_entry(
                        state, "model_request", "Select next action", "model",
                        "failed", state.error, model_elapsed,
                    )
                )
                break

            try:
                action = parse_action(raw_action, state.case_id)
            except ActionValidationError as exc:
                feedback = "Action rejected: " + str(exc)
                state.trace.append(
                    self._trace_entry(
                        state, "rejected_action", "Validate model action", "none",
                        "rejected", feedback, 0.0,
                    )
                )
                if final_only:
                    state.status = "incomplete"
                    state.error = "The final model response was invalid; evidence is preserved, but no report was completed."
                    break
                continue

            state.messages.append({"role": "assistant", "action": action})
            if action["action"] == "tool_call":
                if final_only or state.tool_executions >= MAX_TOOL_EXECUTIONS:
                    feedback = "Tool action rejected because the tool budget is exhausted or reserved for the final report."
                    state.trace.append(
                        self._trace_entry(
                            state, action["tool"], action["reason"], action["tool"],
                            "rejected", feedback, 0.0,
                        )
                    )
                    state.status = "incomplete"
                    state.error = feedback
                    break
                tool = self.tools.get(action["tool"])
                if tool is None:
                    feedback = "Tool action rejected: that tool is not configured."
                    state.trace.append(
                        self._trace_entry(
                            state, action["tool"], action["reason"], action["tool"],
                            "rejected", feedback, 0.0,
                        )
                    )
                    continue
                state.tool_executions += 1
                started = time.monotonic()
                try:
                    observation = dict(tool(state.case_id))
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    observation = {
                        "case_id": state.case_id,
                        "status": "execution_error",
                        "output": "The bundled classroom tool could not complete its operation.",
                        "error_type": type(exc).__name__,
                    }
                elapsed = time.monotonic() - started
                if observation.get("case_id") != state.case_id:
                    observation = {
                        "case_id": state.case_id,
                        "status": "execution_error",
                        "output": "The tool returned evidence for a different classroom case.",
                    }
                state.observations.append(
                    {"tool": action["tool"], "result": observation}
                )
                state.messages.append(
                    {"role": "tool", "name": action["tool"], "observation": observation}
                )
                if action["tool"] == "inspect_case":
                    if has_valid_inspection(observation) and observation.get("status") != "execution_error":
                        state.inspection = observation
                else:
                    state.test_observation = observation
                status = str(observation.get("status", "completed"))
                summary = self._observation_summary(action["tool"], observation)
                state.trace.append(
                    self._trace_entry(
                        state, action["tool"], action["reason"], action["tool"],
                        status, summary, elapsed, observation,
                    )
                )
                feedback = None
                continue

            try:
                state.report = validate_report(
                    action["report"], state.case_id, state.inspection, state.test_observation
                )
            except ValueError as exc:
                feedback = "Final report rejected: " + str(exc)
                state.trace.append(
                    self._trace_entry(
                        state, "final_answer", action["reason"], "none",
                        "rejected", feedback, 0.0,
                    )
                )
                if final_only:
                    state.status = "incomplete"
                    state.error = "The final report did not satisfy evidence checks."
                    break
                continue

            state.trace.append(
                self._trace_entry(
                    state, "final_answer", action["reason"], "none",
                    "completed", "Evidence-checked report generated.", 0.0,
                )
            )
            state.status = "completed"
            break
        else:
            state.status = "incomplete"
            state.error = "The model-call limit was reached before a valid final report."

        state.elapsed_seconds = round(time.monotonic() - (state.started_at or time.monotonic()), 3)
        if state.status == "running":
            state.status = "incomplete"
            state.error = "The investigation ended without a completed evidence-based report."
        return state

    @staticmethod
    def _observation_summary(tool_name: str, observation: Mapping[str, Any]) -> str:
        if tool_name == "inspect_case":
            return "Read requirements, source code, and supplied tests." if observation.get("source_code") else "Inspection evidence is incomplete."
        output = str(observation.get("output", ""))
        return output[-500:] or str(observation.get("status", "Test status unavailable."))

    @staticmethod
    def _trace_entry(
        state: InvestigationState,
        action: str,
        reason: str,
        tool: str,
        status: str,
        summary: str,
        elapsed: float,
        observation: Optional[Mapping[str, Any]] = None,
    ) -> Dict[str, Any]:
        entry = {
            "step": len(state.trace) + 1,
            "action": action,
            "reason": reason,
            "tool": tool,
            "case_id": state.case_id,
            "status": status,
            "summary": summary,
            "elapsed_seconds": round(elapsed, 3),
            "raw_observation": dict(observation) if observation is not None else None,
        }
        return entry
