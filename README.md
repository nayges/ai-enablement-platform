# AI Enablement Platform

[![CI](https://github.com/nayges/ai-enablement-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/nayges/ai-enablement-platform/actions/workflows/ci.yml)

An enterprise **AI enablement and adoption** platform. One place to answer "how ready are we, what should we build
first, are people skilled up, are teams actually using AI, and are we doing it safely?"

> **Portfolio project.** Every organization, person and number in the demo is **synthetic**. The AI assistant runs on a
> deterministic mock provider by default, and nothing calls a real AI API unless you configure one.

![Overview dashboard](screenshots/01-overview-dashboard.png)

## Features

| Area | What it does |
|---|---|
| **Readiness assessment** | 20 questions across 5 dimensions (data, skills, governance, infrastructure, culture). Scores update live and are shown on a radar chart against the previous assessment. The two weakest dimensions get recommendations, and history is kept. |
| **Use-case intake & prioritization** | Intake form, an impact vs. effort matrix (quick win / strategic bet / fill-in / deprioritize), ROI (annual benefit, first-year ROI, payback), a 0–100 priority score and a ranked backlog. |
| **Guardrail checklists** | Policy checklists (acceptable use, privacy, human oversight, quality, security) attached to each use case based on its risk level. Open items **block** the move to pilot or production, and N/A needs a justification. |
| **Skills & training** | Skill targets per job role, a team × skill **gap heatmap**, learning paths, enrollments and module completion. Finishing a path raises the skills it awards. |
| **Prompt & template library** | Versioned templates with `{{variables}}`, version history, one rating per user (1–5) and server-side rendering that rejects missing variables. |
| **Adoption analytics** | Recharts views of weekly active users, adoption rate, usage by team, hours saved, and the pilot-to-production funnel and rate. |
| **Executive brief & export** | The overview page lists prioritized, rule-based enablement actions drawn from the org's weakest readiness dimensions, use cases blocked for pilot, largest skill gap, adoption rate and pipeline. **Export JSON** and **Export CSV** download the full brief (readiness, portfolio, skills, adoption, actions); CSV values are neutralized against spreadsheet formula injection, and each export is written to the audit log. |
| **AI enablement assistant** | An OpenAI-compatible provider interface. The default mock is deterministic and grounded in the org's own aggregates. If a real provider fails, the assistant falls back to the mock and says so. |
| **Auth & roles** | JWT (HS256) with `admin`, `lead`, `contributor` and `viewer` roles. Data is scoped per organization (tenant isolation is tested). There is a write audit log. |
| **Demo mode** | Three fictional organizations at different maturity levels, with one-click persona sign-in. |
| **n8n (optional)** | An example workflow posting weekly adoption snapshots ([workflows/n8n](workflows/n8n)). |

### Demo organizations (fictional)

| Organization | Industry | Readiness (seeded) | Persona IDs |
|---|---|---|---|
| Maple Crest Health Network | Healthcare | 23.7 · Exploring | `maple-admin`, `maple-lead`, `maple-contributor`, `maple-viewer` |
| Corvid Freight Logistics | Logistics | 46.3 · Experimenting | `corvid-…` |
| Lumora Financial Cooperative | Financial services | 76.2 · Scaling | `lumora-…` |

## Screenshots

All screenshots were captured with Playwright from the running app (`tests/e2e/screenshots.spec.ts`).

| | |
|---|---|
| ![Readiness](screenshots/02-readiness-radar.png) Readiness radar | ![Use cases](screenshots/03-use-case-matrix-and-guardrails.png) Matrix, backlog, guardrails |
| ![Skills](screenshots/04-skills-gap-heatmap.png) Skills-gap heatmap | ![Prompts](screenshots/05-prompt-library.png) Prompt library |
| ![Adoption](screenshots/06-adoption-analytics.png) Adoption analytics | ![Assistant](screenshots/07-ai-assistant.png) AI assistant |
| ![Dark](screenshots/08-overview-dark.png) Dark mode | ![Mobile](screenshots/10-mobile-overview.png) Mobile |

## Stack

- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS 4, Recharts, React Router
- **Backend:** FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 17 (psycopg 3), Pydantic 2, PyJWT
- **Testing:** pytest + pytest-cov against a real Postgres, Playwright end-to-end tests
- **Ops:** Dockerfiles, docker-compose and GitHub Actions (backend, frontend, e2e, gitleaks)

## Quick start (local, no Docker)

```bash
# 1. Postgres 17 with a database + user (example)
createuser enablement -P            # password: enablement_local_dev (local only)
createdb -O enablement enablement

# 2. Backend
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql+psycopg://enablement:enablement_local_dev@localhost:5432/enablement
python -m app.cli migrate
uvicorn app.main:app --port 8240     # demo mode seeds the three fictional orgs on first start

# 3. Frontend
cd ../frontend && npm ci && npm run dev   # http://localhost:5340 (proxies /api to :8240)
```

With Docker: `cp .env.example .env && docker compose up --build`, then open http://localhost:8080.
*(The compose file and Dockerfiles are included, but they were **not run** in the build environment because Docker was not available there.)*

## Tests (real results from the build environment)

| Suite | Command | Result |
|---|---|---|
| Backend (pytest, real PostgreSQL, Alembic schema) | `python -m pytest --cov=backend/app` | **54 passed, 99% line coverage** |
| End-to-end (Playwright, Chromium) | `cd tests/e2e && npx playwright test enablement.spec.ts` | **8 passed** |
| Frontend | `npm run lint && npm run build` | clean |

The screenshot capture spec is opt-in (`CAPTURE_SCREENSHOTS=1`). CI runs all suites plus a gitleaks scan of the full history.

## Configuration

See [.env.example](.env.example). Important settings:

- `APP_MODE`: `demo` or `production`. Production turns off demo login and requires `JWT_SECRET` (32+ characters).
- `AI_PROVIDER`: `mock` or `openai_compatible`, configured with `AI_BASE_URL`, `AI_API_KEY` and `AI_MODEL` (any `/chat/completions`-compatible API).
- Create a real password user with `ENABLEMENT_NEW_PASSWORD=... python -m app.cli create-user --id u1 --org <org> --email ... --name ... --role lead`.

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md): components, data model, scoring formulas
- [docs/API.md](docs/API.md): endpoints and role matrix
- [SECURITY.md](SECURITY.md): auth, tenancy, AI data handling, threat notes
- [CHANGELOG.md](CHANGELOG.md) · [CONTRIBUTING.md](CONTRIBUTING.md)

## Limitations (honest)

- **Docker was not run.** The compose file and Dockerfiles are untested. The app was tested by running the backend and frontend directly against PostgreSQL 17.
- **No real AI provider was called.** The OpenAI-compatible client is tested only against an HTTP mock transport.
- **All data is synthetic** and generated deterministically. Adoption numbers are not real telemetry.
- Rate limiting is in-memory (single instance). JWTs are HS256 with no refresh tokens or revocation list, so deactivating a user takes effect on the next request because the user is re-read from the DB.
- There is no SSO/OIDC, no email notifications and no file uploads.
- Scoring weights and the priority formula are reasonable defaults, not a validated industry methodology.

## Roadmap

- OIDC/SSO sign-in and SCIM user provisioning
- Usage ingestion connectors (Microsoft 365 Copilot, ChatGPT Enterprise, and similar exports)
- Configurable readiness questionnaires and scoring weights per organization
- Evidence attachments for guardrail items, and approval workflows with reviewers
- Redis-backed rate limiting and token revocation
- Run and verify the Docker Compose stack in CI

## License

MIT. See [LICENSE](LICENSE).
