# DevBuddy — Inspect. Test. Understand.

DevBuddy is a beginner-friendly, evidence-driven software investigation buddy. Its Bug Detective agent inspects a bundled Python classroom case, runs only that case's supplied tests, and explains what the returned evidence means. It does not execute visitor-provided code or modify classroom examples.

## Features

- Streamlit interface with case selection, editable request, activity trace, evidence viewer, Reset, and saved replay controls.
- One Gemini-powered agent chooses actions dynamically through a bounded JSON action protocol.
- Integrates the supplied `inspect_case(case_id)` and `run_checks(case_id)` tools for `calculator`, `task_counter`, and optional `average`.
- Enforces at most four tool executions and five model calls per investigation. Successful completion requires both inspection and actual test evidence.
- Validates tool actions, selected cases, report fields, authoritative test metadata, and output excerpts.
- Saved replay mode is clearly labeled and does not call the model or tools.

## Architecture

`app.py` provides the interface; `agent_controller.py` runs the model-selected action loop; `model_client.py` calls the official Gemini Developer API SDK; `action_validator.py` validates requested actions; `report_validator.py` classifies actual pytest output and validates reports; `replay_manager.py` stores and loads genuine replay records. `tools.py`, classroom source, requirements, and tests are supplied starter files and are left unchanged.

## Repository structure

- `sample_code/`, `tests/`: original supplied classroom examples and tests.
- `agent_tests/`: separate tests for the DevBuddy application.
- `evidence/`: captured original baseline and a pending evaluation worksheet.
- `docs/`: design, architecture, traceability, deployment, and implementation status.
- `replays/`: created only when a user explicitly saves a completed live run.

## Prerequisites and local installation

Use Python 3.10 or later. The implementation was exercised in Python 3.13.7 with pytest 8.4.2, Streamlit 1.65.0, and google-genai 1.75.0; other Python versions have not been independently verified. From the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Gemini configuration

Set `GEMINI_API_KEY` and `GEMINI_MODEL` in the environment or local `.streamlit/secrets.toml`. An example is in `.streamlit/secrets.toml.example`; never commit an actual secrets file. DevBuddy deliberately assumes no model ID is currently available on the free tier: check the current Gemini Developer API model list and your account eligibility, then configure an eligible `GEMINI_MODEL`. The app does not enable paid billing or silently change providers.

Example environment setup in PowerShell:

```powershell
$env:GEMINI_API_KEY = "your-key"
$env:GEMINI_MODEL = "your-eligible-model-id"
```

The app starts without credentials and gives a clear error when a live run is requested.

## Run locally

```powershell
python -m streamlit run app.py
```

Do not enter private information in investigation requests. Saving a replay is an explicit action and writes its trace and bundled tool observations as JSON under `replays/`.

## Tests

Run the DevBuddy application tests separately:

```powershell
python -m pytest -q agent_tests
```

Run the original classroom tests separately:

```powershell
python -m pytest -q tests
```

The original untouched baseline recorded in `evidence/baseline_results.json` is 11 passed and 2 failed: calculator fractional division and empty-list average. These are starter-program behaviors, not DevBuddy test failures. Do not change supplied classroom source or tests to hide them.

## Deployment

See [docs/deployment_guide.md](docs/deployment_guide.md). Streamlit Community Cloud deployment, a public URL, live model investigation, and signed-out testing have not been performed. The deployment owner must provide server-side Gemini credentials; the instructor and visitors should not need a key or login.

## Saved replay

Only a completed live investigation can be saved, and the user must confirm that it contains no private information and explicitly click **Save this genuine run as a replay**. Replays retain the selected case, model identifier, trace, observations, report, and timestamp; the original request is excluded. Opening a replay is offline display only; it is not evidence of a fresh live run. Community Cloud local storage may be ephemeral; see deployment notes.

## Known limitations

- LLM explanations are not guaranteed semantically correct even when their JSON and evidence references pass structural validation. Review actual tool output and complete the human evaluation worksheet.
- A small supplied test set cannot prove general program correctness.
- A replay stored on a hosted instance is not guaranteed to survive redeployment.
- No live Gemini, public deployment, peer review, or classroom evaluation has been claimed.

## Troubleshooting

- **Missing credentials:** configure `GEMINI_API_KEY` in the environment or Streamlit Secrets.
- **Model unavailable or rate-limited:** verify the current `GEMINI_MODEL` ID and its availability/quota for the configured account; retry later.
- **No replay listed:** a genuine live run must complete and then be explicitly saved.
- **Original tests fail:** compare with the baseline record; the two intentional starter failures are described above.

The required cases are `calculator` and `task_counter`. The `average` case is optional. Model access difficulties must be raised early; do not buy a subscription or claim a simulated/replayed answer is a live model response.
