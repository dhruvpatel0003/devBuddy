# Requirements traceability

| Requirement area | Implementation | Verification |
|---|---|---|
| Streamlit case selector, request, run, reset, trace, evidence, report | `app.py` | `agent_tests/test_app.py`; local server health HTTP 200 |
| Bounded dynamic agent loop and actual observation feedback | `agent_controller.py` | `agent_tests/test_agent_controller.py` |
| Bundled tool allowlist, case/argument validation | `action_validator.py` | `agent_tests/test_action_validator.py` |
| Official Gemini SDK and environment/Secrets configuration | `model_client.py`, `config.py` | `agent_tests/test_model_client.py`; live API check pending |
| Report/test-output evidence validation | `report_validator.py` | `agent_tests/test_report_validator.py` |
| Genuine replay save/load | `replay_manager.py`, `app.py` | `agent_tests/test_replay_manager.py`; UI replay check pending |
| Agent identity, safety, and JSON protocol | `system_prompt.txt` | Human prompt review pending |
| Untouched original classroom examples/tests | `sample_code/`, `tests/`, `tools.py` | Baseline and final: 11 passed, same 2 failures |
| Deployment preparation and secrets guidance | `.streamlit/config.toml`, `.streamlit/secrets.toml.example`, `requirements.txt`, `docs/deployment_guide.md` | Public deployment and signed-out test pending |
| Required assignment evaluation cases | `evidence/evaluation_records.md` | All five actual evaluation records pending |
| Design and limitations | `docs/design_note.md`, `docs/architecture.md` | Student review/personalization pending |
