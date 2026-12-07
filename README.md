**Live application:** https://devbuddy.streamlit.app/

Select a classroom case, enter an investigation request, and click **Run my buddy**.

# DevBuddy — Inspect. Test. Understand.

DevBuddy is a beginner-friendly, evidence-driven software investigation buddy. Its Bug Detective agent inspects a bundled Python classroom case, runs its supplied tests, and explains the returned evidence. It does not execute visitor-provided code or modify classroom examples.

## Features

- Streamlit interface with case selection, editable request, activity trace, evidence viewer, Reset, and saved replay controls.
- One Gemini-powered agent selects actions dynamically using a bounded JSON action protocol.
- Direct integration with the supplied `inspect_case(case_id)` and `run_checks(case_id)` tools.
- Required cases: `calculator` and `task_counter`; optional case: `average`.
- Maximum four tool executions and five model calls per investigation.
- Normal completion requires inspection and actual test evidence.
- Validation of actions, case IDs, report fields, authoritative test metadata, and output excerpts.
- Clearly labeled saved replay mode that does not invoke the model or tools.

## Architecture

| Component | Responsibility |
|---|---|
| `app.py` | Streamlit interface and investigation controls |
| `agent_controller.py` | Model-selected action loop and execution limits |
| `model_client.py` | Official Gemini Developer API SDK integration |
| `action_validator.py` | Tool action and case validation |
| `report_validator.py` | Pytest result classification and report validation |
| `replay_manager.py` | Genuine saved investigation records |
| `tools.py` | Original supplied inspection and testing tools |
| `system_prompt.txt` | Agent instructions and evidence requirements |

The supplied classroom programs, written requirements, tools, and tests are preserved. The application executes the tools; the model selects actions and interprets observations.

### Agent investigation workflow

```mermaid
flowchart TD
    A[Select case and enter request] --> B[Agent controller]
    B --> C{Model-call budget available?}
    C -->|No| X[Incomplete investigation or error]
    C -->|Yes| D[Gemini selects action using current observations]
    D -->|Tool request| E{Valid action and tool budget?}
    E -->|Yes| F[Execute original supplied tool]
    F --> G[Record actual observation]
    G --> C
    E -->|No| H[Reject action and record feedback]
    H --> C
    D -->|Final answer| I{Required evidence and report valid?}
    I -->|Yes| J[Display evidence-based report]
    I -->|No| H
    D -->|Service failure| X
```

This diagram describes the intended bounded workflow, not a fixed sequence of model decisions.

## Repository structure

- `sample_code/`, `tests/`: original classroom examples and tests.
- `agent_tests/`: separate DevBuddy application tests.
- `evidence/`: original baseline and evaluation worksheet.
- `docs/`: design, architecture, traceability, deployment, and implementation status.
- `replays/`: genuine saved investigation records, created through explicit saving.

## Prerequisites and local installation

Use Python 3.10 or later. The project owner's recorded environment is Python 3.13.7, pytest 8.4.2, Streamlit 1.65.0, and google-genai 1.75.0.

From the application directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Gemini configuration

Set `GEMINI_API_KEY` and `GEMINI_MODEL` using environment variables or `.streamlit/secrets.toml`. See `.streamlit/secrets.toml.example` for the configuration format. Never commit actual credentials.

```powershell
$env:GEMINI_API_KEY = "your-key"
$env:GEMINI_MODEL = "your-eligible-model-id"
```

Check the [official model documentation](https://ai.google.dev/gemini-api/docs/models) and [pricing](https://ai.google.dev/gemini-api/docs/pricing) for current free-tier eligibility.

Record the exact model identifier used in successful live investigations in the evaluation worksheet. The app starts without credentials and reports a helpful error when live execution is requested.

## Run locally

```powershell
python -m streamlit run app.py
```

Choose a case, enter a request, and click **Run my buddy**. Review the activity trace, actual tool output, and final report. Use **Reset** before a fresh investigation. Do not enter private information.

## Testing and verification

Run the application tests separately:

```powershell
python -m pytest -q agent_tests
```

Run the original classroom tests separately:

```powershell
python -m pytest -q tests
```

### Original classroom baseline

The recorded baseline in `evidence/baseline_results.json` is 11 passed and 2 failed. The intentional failures concern calculator fractional division and empty-list average. These are starter-program behaviors, not DevBuddy application failures. Do not change the original programs or tests to hide them.

### Application verification

Record the actual application test summary, test date, and model identifier in the evaluation evidence. No unverified test count is asserted here.

| Evaluation scenario | Expected behavior |
|---|---|
| Calculator | Explain the actual failed requirement using inspection and test evidence. |
| Task counter | Report passing supplied checks without inventing a defect. |
| Changed request | Adapt the explanation while preserving actual evidence. |
| Fresh session and Reset | Prevent previous case evidence from appearing in a new run. |
| Service unavailable | Show a helpful error and an honestly labeled saved replay, not fabricated live success. |

Record input/request, expected behavior, observed behavior, evidence, and pass/fail for each scenario. Assess one suggestion or explain a real limitation using the requirements. Complete peer feedback and document one resulting improvement.

## Deployment

Public application: <https://devbuddy.streamlit.app/>

See `docs/deployment_guide.md` within the application directory for deployment details. The project owner reports that the live app works; signed-out public access has not been independently verified.

Deploy `app.py` using Streamlit Community Cloud and configure Gemini credentials in server-side Secrets. Select a compatible Python version and make the application public. Verify a fresh investigation, Reset, and replay in a signed-out/private browser. The instructor should not need a login, API key, or local installation.

Free hosting may sleep. Keep the app available through grading and for at least seven days after the due date, or until the instructor confirms grading is complete.

## Saved replay

Only a completed genuine live investigation can be saved. The user must confirm that it contains no private information and explicitly click **Save this genuine run as a replay**. The replay retains the case, model identifier, trace, observations, report, and timestamp; the original request is excluded.

Replay mode is offline display only and must never be presented as a fresh live run. Hosted local storage may be ephemeral. For submission, save a genuine sanitized replay, bundle its JSON in the repository, and verify that the deployed app can load it after redeployment. This persistence check remains to be confirmed.

## Known limitations

- Structural validation does not guarantee semantic correctness of model explanations. Review the actual evidence.
- Passing a small supplied test suite does not prove general program correctness.
- Free-tier model availability and quota can change.
- Hosted replay files may not survive redeployment unless bundled or stored durably.
- Public access, final application test counts, peer feedback, and classroom evaluation must be confirmed by actual checks.

## Troubleshooting

- **Missing credentials:** configure `GEMINI_API_KEY` and `GEMINI_MODEL` in environment variables or Streamlit Secrets.
- **Model unavailable or rate-limited:** verify the model identifier, account eligibility, and quota; retry later without exceeding the investigation budget.
- **No replay listed:** complete and explicitly save a genuine live run, or verify the bundled replay location.
- **Original tests fail:** compare with the recorded baseline; intentional starter failures should remain visible.

## Submission evidence

The final submission includes the public application URL, source repository, a report of no more than three pages, five evaluation records, model/version, an observation-based trace, classmate feedback and improvement, limitations and individual contributions, a two-minute backup recording, and a saved replay accessible in the deployed app.

Do not submit credentials or claim that simulated or replayed output is a fresh live model response.
