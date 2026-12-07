# Implementation status

## Completed implementation work

- Added a Streamlit interface and a single bounded Gemini-driven controller.
- Added JSON action/case validation and deterministic report/test-result validation.
- Integrated the starter `inspect_case` and `run_checks` functions without changing them.
- Added explicit genuine replay save/load and replay labeling.
- Added isolated application tests and deployment/design documentation.

## Actual test commands and results

- Original starter baseline: `python -m pytest -q tests` — 11 passed, 2 failed before application changes. See `evidence/baseline_results.json`.
- Application tests: `python -m pytest -q agent_tests` — 39 passed.
- Final classroom tests: `python -m pytest -q tests` — 11 passed, 2 failed, identical to baseline.
- Syntax/dependency checks: `python -m compileall -q ...` and `python -m pip check` — passed.
- Streamlit `AppTest` controls, reset, and missing-credential handling — passed; local server health endpoint returned HTTP 200 without credentials.
- Live Gemini request: not run.

## Known limitations and unverified features

- LLM semantic correctness requires human review.
- A manual browser review, real Gemini access, replay round-trip in the UI, and current model eligibility have not been verified.
- Public deployment and signed-out availability have not been verified.
- Original classroom failures are intentionally preserved.

## Remaining human actions

- Choose a currently eligible `GEMINI_MODEL` and configure server-side `GEMINI_API_KEY`.
- Run and review genuine live investigations for both required cases.
- Complete all five evaluation records, peer feedback, and student-authored reflection.
- Deploy only with repository-owner authorization; test signed out and add the public URL.
- Create and verify any required backup video and submission materials.
