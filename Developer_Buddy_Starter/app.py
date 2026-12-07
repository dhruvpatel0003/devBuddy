"""Streamlit entry point for DevBuddy."""

from pathlib import Path
from typing import Any, Mapping

import streamlit as st

from agent_controller import AgentController, DEFAULT_TASK
from config import MAX_MODEL_CALLS, MAX_TOOL_EXECUTIONS, load_settings
from model_client import GeminiModelClient, ModelClientError
from replay_manager import load_replays, save_replay
from report_validator import classify_test_result
from tools import CASES


ROOT = Path(__file__).resolve().parent

st.set_page_config(page_title="DevBuddy | Bug Detective", page_icon="🔎", layout="wide")

st.markdown(
    """
    <style>
    .main { background: #f7f8fc; }
    .block-container { max-width: 1120px; padding-top: 2rem; }
    .hero { padding: 1.4rem 1.6rem; border-radius: 16px; background: #172554; color: white; }
    .hero h1, .hero p { color: white; margin-bottom: .35rem; }
    .replay-banner { padding: 1rem; border-radius: 10px; background: #fff3cd; color: #664d03; font-weight: 700; }
    </style>
    """,
    unsafe_allow_html=True,
)


def _read_streamlit_secrets() -> Mapping[str, Any]:
    try:
        return {
            "GEMINI_API_KEY": st.secrets.get("GEMINI_API_KEY"),
            "GEMINI_MODEL": st.secrets.get("GEMINI_MODEL"),
        }
    except (FileNotFoundError, st.errors.StreamlitSecretNotFoundError):
        return {}


def _reset_state() -> None:
    for key in (
        "investigation",
        "replay_record",
        "run_error",
        "task_request",
        "case_selector",
        "replay_selector",
    ):
        st.session_state.pop(key, None)
    st.session_state["pending_reset"] = False


if st.session_state.get("pending_reset"):
    _reset_state()

st.session_state.setdefault("case_selector", "calculator")
st.session_state.setdefault("task_request", DEFAULT_TASK)

st.markdown(
    """
    <div class="hero">
      <h1>🔎 DevBuddy</h1>
      <p><strong>Inspect. Test. Understand.</strong> &nbsp;|&nbsp; Bug Detective</p>
      <p>DevBuddy investigates a small, selected Python classroom example using its real requirements and supplied tests.
      It explains what the evidence shows in beginner-friendly language without changing or running visitor-provided code.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
st.write("")

case_ids = list(CASES)
selected_case = st.selectbox(
    "Choose a classroom case",
    case_ids,
    format_func=lambda case_id: case_id.replace("_", " ").title(),
    key="case_selector",
)
rules = CASES[selected_case]["rules"]
st.caption("**Selected case:** " + selected_case.replace("_", " ").title() + " — " + rules[0])

task = st.text_area(
    "What should your buddy investigate?",
    max_chars=2000,
    key="task_request",
    help="Ask for a beginner explanation, a requirement comparison, or a suggested next test.",
)

button_col, reset_col = st.columns([1, 1])
run_clicked = button_col.button("Run my buddy", type="primary", use_container_width=True)
reset_clicked = reset_col.button("Reset", use_container_width=True)
if reset_clicked:
    st.session_state["pending_reset"] = True
    st.rerun()

if run_clicked:
    st.session_state.pop("replay_record", None)
    st.session_state.pop("investigation", None)
    st.session_state.pop("run_error", None)
    try:
        settings = load_settings(_read_streamlit_secrets())
        client = GeminiModelClient(settings)
        controller = AgentController(client, settings.model)
        state = controller.investigate(selected_case, task)
        st.session_state["investigation"] = state
    except ModelClientError as exc:
        st.session_state["run_error"] = str(exc)
    except ValueError as exc:
        st.session_state["run_error"] = str(exc)

if "run_error" in st.session_state:
    st.error(st.session_state.pop("run_error"))

records = load_replays()
if records:
    replay_options = {record["investigation_id"]: record for record in records}
    replay_ids = list(replay_options)
    selected_replay_id = st.selectbox(
        "Replay a saved run",
        replay_ids,
        format_func=lambda replay_id: (
            replay_options[replay_id]["case_id"]
            + " — "
            + replay_options[replay_id].get("started_at_utc", replay_options[replay_id]["recorded_at"])[:19]
        ),
        key="replay_selector",
    )
    if st.button("Replay selected saved run"):
        st.session_state["investigation"] = None
        st.session_state["replay_record"] = replay_options[selected_replay_id]
        st.rerun()
else:
    st.info("No genuine saved runs are available yet. A replay is created only after a live investigation completes.")

def _render_investigation(record: Any, is_replay: bool) -> None:
    get_value = record.get if isinstance(record, dict) else lambda key, default=None: getattr(record, key, default)
    case_id = get_value("case_id")
    status = get_value("status", "replay" if is_replay else "idle")
    model_id = get_value("model_id", "unknown")
    tool_count = get_value("tool_executions", 0)
    model_count = get_value("model_calls", 0)
    mode = "Saved replay" if is_replay else "Live"
    status_label = "SAVED REPLAY" if is_replay else status.upper()

    st.subheader("Investigation overview")
    overview = st.columns(5)
    overview[0].metric("Status", status_label)
    overview[1].metric("Case", case_id)
    overview[2].metric("Tool executions", str(tool_count) + "/" + str(MAX_TOOL_EXECUTIONS))
    overview[3].metric("Model calls", str(model_count) + "/" + str(MAX_MODEL_CALLS))
    overview[4].metric("Mode", mode)
    st.caption("Model: " + str(model_id) + " · Elapsed: " + str(get_value("elapsed_seconds", 0)) + " seconds")

    error = get_value("error")
    if error:
        if status == "failed":
            st.error(error)
        else:
            st.warning(error)

    trace = get_value("trace", []) or []
    st.subheader("Activity trace")
    if not trace:
        st.info("No agent actions were recorded.")
    for entry in trace:
        with st.expander(
            "Step {step}: {action} — {status}".format(
                step=entry.get("step", "?"),
                action=entry.get("action", "Action"),
                status=entry.get("status", "unknown"),
            ),
            expanded=False,
        ):
            st.write("**Why this action:** " + str(entry.get("reason", "No rationale recorded.")))
            st.write("**Tool / case:** " + str(entry.get("tool", "none")) + " / " + str(entry.get("case_id", case_id)))
            st.write("**Observation:**")
            st.code(str(entry.get("summary", "")))
            st.caption("Elapsed: " + str(entry.get("elapsed_seconds", 0)) + " seconds")
            if entry.get("raw_observation") is not None:
                st.json(entry["raw_observation"])

    inspection = get_value("inspection")
    test_observation = get_value("test_observation")
    if inspection:
        st.subheader("Evidence")
        with st.expander("Written requirements"):
            for requirement in inspection.get("requirements", []):
                st.write("- " + str(requirement))
        with st.expander("Inspected source code"):
            st.code(inspection.get("source_code", ""), language="python")
        with st.expander("Supplied tests"):
            st.code(inspection.get("test_code", ""), language="python")
    if test_observation:
        classification = classify_test_result(test_observation)
        st.markdown("**Observed test status:** `" + classification + "`")
        if test_observation.get("command"):
            st.code(test_observation["command"], language="text")
        if "exit_code" in test_observation:
            st.write("**Exit code:** " + str(test_observation["exit_code"]))
        with st.expander("Actual pytest output"):
            st.code(test_observation.get("output", "Test output unavailable."), language="text")

    report = get_value("report")
    if report:
        st.subheader("Investigation report")
        st.markdown("**Relevant requirement**")
        st.write(report["relevant_requirement"])
        st.markdown("**Observed evidence and test status**")
        st.write(report.get("test_status", "See actual test observation above."))
        st.code(report.get("test_output_excerpt", ""), language="text")
        st.markdown("**Finding**")
        st.write(report["finding"])
        st.markdown("**Beginner explanation**")
        st.write(report["beginner_explanation"])
        st.markdown("**Suggested next step**")
        st.write(report["suggested_next_step"])
        st.markdown("**Limitation**")
        st.write(report["limitation"])

    if not is_replay and status == "completed":
        st.caption("Saving stores this run's trace and bundled evidence in the app's replays folder. The original request is excluded. Do not save runs whose trace or report contains private information.")
        confirm_save = st.checkbox(
            "I confirm this run contains no private or sensitive information.",
            key="confirm_replay_" + str(get_value("investigation_id")),
        )
        if st.button(
            "Save this genuine run as a replay",
            key="save_replay_" + str(get_value("investigation_id")),
            disabled=not confirm_save,
        ):
            try:
                replay_path = save_replay(record.to_record())
                st.success("Saved genuine replay: " + replay_path.name)
            except (OSError, ValueError) as exc:
                st.error("The replay could not be saved: " + str(exc))


replay_record = st.session_state.get("replay_record")
live_state = st.session_state.get("investigation")
if replay_record:
    st.markdown(
        '<div class="replay-banner">SAVED REPLAY — this is a previously recorded investigation, not a fresh live run.</div>',
        unsafe_allow_html=True,
    )
    _render_investigation(replay_record, is_replay=True)
elif live_state and live_state.case_id == selected_case and live_state.task == task.strip():
    _render_investigation(live_state, is_replay=False)
elif live_state:
    st.info("The case or request changed. Run a new investigation to collect evidence for the current selection.")

