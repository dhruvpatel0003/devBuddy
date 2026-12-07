# Streamlit Community Cloud deployment guide

## Current public app

The user supplied this live app URL: <https://devbuddy.streamlit.app/>. The URL is recorded here as user-provided; signed-out access and current availability still need a separate check before marking those assignment checks complete.

## Deployment and maintenance

For any future deployment or redeployment, use the following steps only with the repository owner's authorization.

1. Push the project to a repository the deployer is authorized to publish. Confirm no real `.streamlit/secrets.toml`, `.env`, or API key is tracked.
2. In Streamlit Community Cloud, create an app from the repository, select the project root and `app.py` entry point, then deploy.
3. In the app's server-side **Secrets** settings, add:

   ```toml
   GEMINI_API_KEY = "YOUR_API_KEY"
   GEMINI_MODEL = "YOUR_ELIGIBLE_MODEL_ID"
   ```

4. Check the current Gemini Developer API model list, free-tier eligibility, and account quota before setting the model. No model ID is assumed to be eligible. This project neither enables paid billing nor falls back to another provider.
5. Test the public app in a signed-out/private browser session. Confirm that a visitor needs no login, installation, instructor key, or local machine.
6. Exercise a genuine live run, service-unavailable handling, Reset, and a saved replay. Record only observed results in `evidence/evaluation_records.md`.
7. Remember that Community Cloud's local filesystem may be ephemeral and can be reset by redeployment. A replay file created by one visitor is not a durable shared database. The app excludes the original request and requires an explicit no-sensitive-content confirmation before saving. If a static verified replay is committed for demo purposes, inspect it for private content first and label it as a replay.
8. Recheck that server-side secrets are not present in logs, screenshots, source, or committed files. Rotate exposed credentials immediately.

## Availability and authentication

The app can start without credentials; live model calls then display a configuration error. The normal public demo is intended not to require instructor authentication or a visitor-supplied key. The public URL above has been supplied by the user; availability and signed-out access should be checked directly before claiming those checks passed.
