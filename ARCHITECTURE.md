# Architecture

```
React SPA (Vite, Tailwind, Recharts)  --/api-->  FastAPI  --SQLAlchemy-->  PostgreSQL 17
  Login · Overview · Readiness ·                  routers/  (system, readiness, usecases, training, prompts, analytics)
  Use cases · Training · Prompts ·                services/ (scoring, enablement, assistant, seed, catalog)
  Adoption · Assistant                            security.py (JWT, roles, PBKDF2, middleware)
                                                       |
                                                       +--> ChatProvider: MockProvider | OpenAICompatibleProvider (httpx)
```

## Backend layers
- **routers/**: HTTP only. They validate input with strict Pydantic schemas (`extra=forbid`) and enforce roles with `roles(...)`.
- **services/scoring.py**: pure functions with no database access, unit-tested directly.
- **services/enablement.py**: the business rules, covering tenant-scoped lookups (`get_scoped` returns 404 across orgs), the use-case state machine and guardrail gates, training and skill awards, prompt versioning, rating and rendering, adoption aggregates, and the audit log.
- **services/assistant.py**: builds an aggregate-only context and calls the configured provider.
- **services/seed.py**: deterministic synthetic data (fixed seeds, anchored at 2026-11-30).
- **Alembic** owns the schema, and tests run against the migrated schema rather than `create_all`.

## Data model
`organizations` 1–n `users`, `teams`, `readiness_assessments`, `use_cases` (1–n `guardrail_checks`), `employees`,
`learning_paths`, `enrollments`, `prompt_templates` (1–n `prompt_versions`, `prompt_ratings`), `usage_snapshots`, `audit_events`.
Check constraints guard enums and ranges, and unique constraints guard one rating per user, one snapshot per team-week and one enrollment per path.

## Formulas
- **Readiness:** dimension = mean(answers)/4 × 100. Overall = weighted mean (equal weights of 0.2). Levels: <40 Exploring, 40–59 Experimenting, 60–79 Scaling, ≥80 Transforming.
- **ROI:** benefit = hours saved × hourly cost. First-year ROI = (benefit − implementation − run) / (implementation + run). Payback = implementation / ((benefit − run)/12).
- **Quadrant:** impact ≥ 3 and effort ≤ 3 is a quick win. Impact ≥ 3 and effort > 3 is a strategic bet. Impact < 3 and effort ≤ 3 is a fill-in. Anything else is deprioritized.
- **Priority (0–100):** (impact/5 × 60 + min(ROI, 300%)/300 × 40) × (0.5 + 0.5 × (6 − effort)/5).
- **Skill gap:** max(0, role target − level), averaged per team × skill.
- **Guardrail gates:** moving to pilot needs every applicable `pilot` item met or N/A. Moving to production also needs every `production` item.
