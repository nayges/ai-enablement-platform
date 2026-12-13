# n8n workflow examples (optional)

`weekly-adoption-snapshot.json` shows how a scheduled n8n workflow could log in as a dedicated service user and post
weekly aggregates to `POST /api/analytics/snapshots`. It is an **importable example that was not run** in the build
environment. Set `ENABLEMENT_API_URL`, `ENABLEMENT_BOT_EMAIL` and `ENABLEMENT_BOT_PASSWORD` as n8n environment variables
(create the user with `python -m app.cli create-user --role lead ...`).
