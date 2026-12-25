# API

All routes are under `/api`. Send `Authorization: Bearer <token>` except on health, meta and auth. Interactive docs are at `/docs`.

| Method & path | Roles | Purpose |
|---|---|---|
| GET /health, GET /meta | public | Liveness check. Mode, provider and (in demo) personas |
| POST /auth/login | public | Email + password, returns a JWT |
| POST /auth/demo-login | public (demo only) | Persona user_id, returns a JWT |
| GET /auth/me | any | Current user + org |
| GET /dashboard | any | Overview KPIs |
| GET /readiness/questionnaire · POST /readiness/preview | any | Questionnaire, live scoring |
| POST /readiness/assessments | admin, lead | Save an assessment |
| GET /readiness/assessments · /readiness/latest | any | History / latest |
| GET /teams · GET /policies | any | Teams, guardrail policy catalog |
| GET /use-cases[?status] · /use-cases/matrix · /use-cases/{id} | any | Backlog, matrix, detail |
| POST /use-cases · PATCH /use-cases/{id} | admin, lead, contributor (contributors edit their own) | Intake / edit |
| POST /use-cases/{id}/transition | admin, lead | State change (gated by guardrails; reject needs a reason) |
| PATCH /guardrail-checks/{id} | admin, lead | met / pending / not_applicable (N/A needs a note) |
| GET /training/skills-gap · /paths · /employees · /enrollments · /summary | any | Training views |
| POST /training/paths | admin, lead | New learning path |
| POST /training/enrollments · /enrollments/{id}/complete-module | admin, lead, contributor | Enroll, progress |
| GET /prompts[?q&category] · /prompts/{id} | any | Library |
| POST /prompts · /prompts/{id}/versions | admin, lead, contributor (contributors version their own) | Create / version |
| POST /prompts/{id}/rate · /prompts/{id}/render | any | Rate 1–5 (one per user), fill variables |
| GET /analytics/adoption[?weeks] | any | Adoption analytics |
| GET /analytics/executive-brief[?weeks] | any | Executive brief: readiness, portfolio and pilot blockers, skills gaps, adoption, recommended actions (`weeks` 1–52, default 12) |
| GET /analytics/executive-brief/export[?format=json\|csv&weeks] | any | Download the brief as JSON or CSV (CSV cells are neutralized against formula injection); audited as `analytics.brief_exported` |
| POST /analytics/snapshots | admin, lead | Upsert weekly team aggregate (Monday, ≤ headcount) |
| POST /assistant/chat | any | Ask the enablement assistant |
| GET /audit | admin, lead | Org audit log |

Errors use `{"detail": "...", "issues": [...]}`. Guardrail blocks return 409 and list the blocking items.
