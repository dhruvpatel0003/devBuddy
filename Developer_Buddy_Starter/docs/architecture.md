# Architecture

```text
Streamlit UI (app.py)
    -> AgentController (agent_controller.py)
        -> GeminiModelClient (model_client.py)
        -> Action validation (action_validator.py)
        -> supplied inspect_case / run_checks (tools.py)
        -> evidence/report validation (report_validator.py)
    -> explicit saved replay loading (replay_manager.py)
```

## Trust boundaries

- Visitor text is limited in size and is sent only as an investigation request to the configured Gemini service. It is not executed.
- The model returns JSON actions. Only the controller can dispatch the two allowlisted tools, and each action must match the selected bundled case.
- Tool calls are bounded at four; model requests, including failed/malformed responses, are bounded at five. The final model slot is reserved when evidence exists.
- The supplied tools resolve paths from their own project root and execute only bundled pytest files. No generated shell command, visitor path, or source-code payload is dispatched.
- Report test status, command, exit code, and output excerpt come from tool observations. Structural checks do not guarantee semantic accuracy.
- Saved replay loads render stored observations and never invoke the model or classroom tools.

## Investigation state

Each call creates its own `InvestigationState`, containing the case, request, model identifier, counters, observations, trace, report, and status (`idle`, `running`, `completed`, `incomplete`, or `failed`). Streamlit keeps the active record in per-session state. Replay display is separately labeled.
