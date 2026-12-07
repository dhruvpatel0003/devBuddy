# DevBuddy design note template

Complete and personalize this note yourself before submission.

- **Buddy name:** DevBuddy
- **Intended user:** Beginner programmers and software engineering students investigating small Python examples.
- **Main identity:** Bug Detective.
- **Purpose:** Inspect only a selected bundled case, execute its supplied tests, and explain what the actual evidence supports.
- **Available tools:** `inspect_case(case_id)` returns requirements, source, and tests. `run_checks(case_id)` returns the actual test command, status, exit code, and output.
- **Prompt location:** `system_prompt.txt`.
- **Numbered workflow:**
  1. User selects a bundled case and enters an explanation request.
  2. Gemini selects a tool action through the JSON protocol.
  3. The controller validates the action and selected case, then executes the supplied tool.
  4. Actual observations return to Gemini for its next decision.
  5. The controller validates a final report against inspection and pytest evidence.
- **Human decision responsibilities:** Select a currently eligible Gemini model, review semantic accuracy and evidence, decide whether to save/share a replay, and complete assignment reflection and deployment checks.
- **Personality and evidence accuracy:** Friendly and educational, but must distinguish observation from suggestion, state limitations, and never invent actions or test results.

## Design and validation limitations

Structural validation checks action shape, case identity, required report fields, test status, and that displayed test output comes from the actual observation. It cannot prove the semantic correctness of every LLM conclusion. Human review remains necessary.
