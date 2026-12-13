# Sample data

All files here are **synthetic reference data** written for this portfolio project. The three demo organizations
(Maple Crest Health Network, Corvid Freight Logistics, Lumora Financial Cooperative) and every person in them are fictional.
The demo dataset itself is generated deterministically by `backend/app/services/seed.py` (fixed random seed).

- `readiness_questionnaire.json` – 5 dimensions x 4 questions, 0–4 maturity scale, level bands, recommendations
- `guardrail_policies.json` – policy checklists; each item says which risk levels need it and whether it gates pilot or production
- `skills_catalog.json` – skills, levels and per-job-role target levels used for the skills-gap heatmap
