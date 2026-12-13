"""Deterministic FICTIONAL demo data: three organizations at different enablement maturity levels."""
from __future__ import annotations

import random
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import (Employee, Enrollment, LearningPath, Organization, PromptRating, PromptTemplate, PromptVersion,
                      ReadinessAssessment, Team, UsageSnapshot, UseCase, User)
from . import catalog, enablement, scoring

ANCHOR = date(2026, 11, 30)  # a Monday; demo history is anchored here so screenshots and tests are reproducible

ORGS = [
    {"id": "maple-crest", "name": "Maple Crest Health Network", "industry": "Healthcare", "employees": 1800,
     "description": "Regional hospital network starting its AI journey.", "maturity": 0.9,
     "teams": [("Clinical Operations", 60), ("Patient Services", 45), ("Finance", 25), ("IT", 30)],
     "people": [("Dana Whitfield", "admin", "Chief Digital Officer"), ("Omar Haddad", "lead", "AI Enablement Lead"),
                ("Grace Lin", "contributor", "Operations Analyst"), ("Felix Moreau", "viewer", "Board Liaison")]},
    {"id": "corvid-freight", "name": "Corvid Freight Logistics", "industry": "Logistics", "employees": 950,
     "description": "Freight forwarder running several AI pilots.", "maturity": 1.9,
     "teams": [("Dispatch", 40), ("Customer Success", 35), ("Warehouse Ops", 50), ("Data & Platform", 20)],
     "people": [("Priya Raman", "admin", "VP Operations Excellence"), ("Marcus Bell", "lead", "Automation Lead"),
                ("Sofia Alvarez", "contributor", "Dispatch Planner"), ("Ken Okafor", "viewer", "CFO")]},
    {"id": "lumora-financial", "name": "Lumora Financial Cooperative", "industry": "Financial services", "employees": 2400,
     "description": "Credit union scaling AI across member services.", "maturity": 2.9,
     "teams": [("Member Services", 70), ("Lending", 40), ("Risk & Compliance", 25), ("Engineering", 35), ("Marketing", 20)],
     "people": [("Avery Chen", "admin", "Chief Data & AI Officer"), ("Nadia Petrova", "lead", "Head of AI Enablement"),
                ("Tomás Ruiz", "contributor", "Lending Analyst"), ("Helen Brooks", "viewer", "Internal Auditor")]},
]
USE_CASES = [
    ("Meeting notes summarizer", "Summarize internal meetings into decisions and actions.", 3, 1, "low", 900, 55, 4000, 2400),
    ("Customer email triage", "Classify and route inbound emails with a suggested reply.", 4, 2, "medium", 2600, 42, 18000, 6000),
    ("Invoice data extraction", "Extract fields from supplier invoices into the ERP.", 4, 3, "medium", 3100, 38, 30000, 9000),
    ("Policy Q&A assistant", "Answer staff questions from the internal policy handbook.", 3, 2, "low", 1500, 50, 12000, 4800),
    ("Demand forecasting", "Forecast weekly demand to plan staffing.", 5, 4, "medium", 4200, 60, 85000, 20000),
    ("Document intake for decisions", "Pre-screen applications before a human decision.", 5, 5, "high", 5200, 48, 140000, 30000),
    ("Marketing copy drafts", "Draft campaign copy for human editing.", 2, 1, "low", 400, 45, 2500, 1800),
    ("Legacy report rewrite", "Rewrite legacy reports with AI assistance.", 2, 4, "low", 300, 50, 25000, 3000),
]
PROMPTS = [
    ("Meeting summary", "summarization", ["Summarize the meeting notes below into decisions and action items.\n\n{{notes}}",
     "Summarize the notes for {{audience}}. Return: 1) decisions 2) action items with owners 3) open questions.\n\nNotes:\n{{notes}}"]),
    ("Customer reply draft", "customer", ["Draft a polite reply to this customer message: {{message}}",
     "You are a {{company}} support agent. Draft a reply under 120 words to: {{message}}. Do not promise refunds."]),
    ("SQL explainer", "data", ["Explain what this SQL query does in plain language for a {{role}}:\n{{sql}}"]),
    ("Policy checker", "governance", ["Check whether this proposed AI use follows our acceptable-use policy. Use case: {{use_case}}. List any concerns."]),
]
SKILL_KEYS = ["prompting", "data_literacy", "ai_ethics", "automation", "evaluation", "tool_fluency"]
JOB_ROLES = ["Analyst", "Engineer", "Manager", "Specialist"]
FIRST = ["Alex", "Sam", "Jordan", "Taylor", "Morgan", "Riley", "Casey", "Jamie", "Avery", "Quinn", "Reese", "Drew"]
LAST = ["Nguyen", "Smith", "Garcia", "Kowalski", "Patel", "Dubois", "Kim", "Silva", "Novak", "Haddad", "Tremblay", "Ito"]
PATHS = [
    ("AI Foundations", "Core literacy for everyone.", ["Analyst", "Engineer", "Manager", "Specialist"],
     [("intro", "What generative AI can and cannot do", 30), ("prompting", "Prompting basics", 45), ("safe", "Safe and responsible use", 30)],
     {"prompting": 2, "ai_ethics": 2, "tool_fluency": 2}),
    ("Prompt Engineering Practitioner", "Structured prompting and evaluation.", ["Analyst", "Engineer"],
     [("patterns", "Prompt patterns", 60), ("eval", "Evaluating outputs", 60), ("lab", "Hands-on lab", 90)],
     {"prompting": 3, "evaluation": 2}),
    ("Automation Builder", "Build workflow automations with AI steps.", ["Engineer", "Analyst"],
     [("n8n", "Workflow automation basics", 60), ("apis", "Calling AI APIs", 75), ("ops", "Monitoring and costs", 45)],
     {"automation": 3, "tool_fluency": 3}),
    ("Leading AI Change", "For managers sponsoring AI adoption.", ["Manager"],
     [("value", "Finding value", 45), ("risk", "Risk and governance", 45), ("change", "Change management", 45)],
     {"ai_ethics": 3, "data_literacy": 2}),
]


def ensure_demo(s: Session) -> bool:
    """Create the demo dataset when no organization exists. Returns True when data was created."""
    if s.scalar(select(Organization.id).limit(1)):
        return False
    seed_demo(s)
    return True


def _answers(rng: random.Random, maturity: float) -> dict[str, int]:
    out = {}
    for d in catalog.questionnaire()["dimensions"]:
        bias = {"data": -0.3, "skills": 0.0, "governance": -0.5, "infrastructure": 0.4, "culture": 0.2}[d["key"]]
        for item in d["questions"]:
            out[item["key"]] = max(0, min(4, round(maturity + bias + rng.uniform(-0.8, 0.8))))
    return out


def seed_demo(s: Session) -> dict:
    counts = {"organizations": 0, "users": 0, "use_cases": 0, "employees": 0, "snapshots": 0}
    for oi, spec in enumerate(ORGS):
        rng = random.Random(1000 + oi)
        m = spec["maturity"]
        org = Organization(id=spec["id"], name=spec["name"], industry=spec["industry"], employees=spec["employees"],
                           description=spec["description"], is_demo=True)
        s.add(org)
        s.flush()
        users = []
        for ui, (name, role, title) in enumerate(spec["people"]):
            uid = f"{spec['id'].split('-')[0]}-{role}"
            users.append(User(id=uid, org_id=org.id, email=f"{name.split()[0].lower()}@{spec['id']}.example",
                              name=name, title=title, role=role, password_hash=None))
        s.add_all(users)
        teams = [Team(org_id=org.id, name=n, headcount=h) for n, h in spec["teams"]]
        s.add_all(teams)
        s.flush()
        # readiness history: two assessments a quarter apart, showing progress
        for back, delta in ((91, -0.5), (0, 0.0)):
            ans = _answers(rng, m + delta)
            sc = scoring.score_readiness(ans)
            s.add(ReadinessAssessment(org_id=org.id, created_by=users[1].id, questionnaire_version=sc["questionnaire_version"],
                                      answers=ans, dimension_scores=sc["dimension_scores"], overall=sc["overall"],
                                      level=sc["level"], assessed_on=ANCHOR - timedelta(days=back)))
        # use cases: more mature orgs have more in pilot / production
        stage_plan = [["production", "pilot", "evaluating", "evaluating", "intake", "intake", "intake", "rejected"],
                      ["production", "production", "pilot", "pilot", "evaluating", "evaluating", "intake", "rejected"],
                      ["production", "production", "production", "pilot", "pilot", "evaluating", "intake", "rejected"]][oi]
        for ui, (title, desc, imp, eff, risk, hrs, rate, impl, run) in enumerate(USE_CASES):
            k = 0.6 + 0.2 * oi
            uc = UseCase(org_id=org.id, team_id=teams[ui % len(teams)].id, submitted_by=users[2].id, title=title,
                         description=desc, impact=imp, effort=eff, risk_level=risk, annual_hours_saved=round(hrs * k),
                         hourly_cost=rate, implementation_cost=impl, annual_run_cost=run, status="intake")
            enablement.sync_checks(uc)
            status = stage_plan[ui]
            for c in uc.checks:  # anything at or past a gate has its items met
                needed = (status == "production") or (status == "pilot" and c.required_for == "pilot")
                if needed or rng.random() < 0.25:
                    c.status, c.updated_by = "met", users[1].id
            uc.status = status
            s.add(uc)
            counts["use_cases"] += 1
        # employees and skills
        emps = []
        for t in teams:
            for j in range(5):
                role = JOB_ROLES[(j + t.id) % len(JOB_ROLES)]
                skills = {k: max(0, min(4, round(m * 0.7 + rng.uniform(-1, 1)))) for k in SKILL_KEYS}
                emps.append(Employee(org_id=org.id, team_id=t.id, job_role=role, skills=skills,
                                     name=f"{rng.choice(FIRST)} {rng.choice(LAST)}"))
        s.add_all(emps)
        paths = [LearningPath(org_id=org.id, title=t, description=d, target_roles=r,
                              modules=[{"key": k, "title": n, "minutes": mi} for k, n, mi in mods], skill_awards=aw)
                 for t, d, r, mods, aw in PATHS]
        s.add_all(paths)
        s.flush()
        for e in emps:
            for p in paths:
                if e.job_role in p.target_roles and rng.random() < 0.35 + 0.15 * oi:
                    keys = [x["key"] for x in p.modules]
                    n = min(len(keys), int(rng.random() * (len(keys) + 1 + oi)))
                    en = Enrollment(org_id=org.id, employee_id=e.id, path_id=p.id, completed_modules=keys[:n],
                                    enrolled_on=ANCHOR - timedelta(days=rng.randint(10, 120)))
                    if n == len(keys):
                        en.status, en.completed_on = "completed", ANCHOR - timedelta(days=rng.randint(0, 9))
                    s.add(en)
        counts["employees"] += len(emps)
        # prompt library
        for pi, (title, cat, bodies) in enumerate(PROMPTS):
            t = PromptTemplate(org_id=org.id, slug=enablement.slugify(title), title=title, category=cat,
                               created_by=users[(pi % 2) + 1].id, current_version=len(bodies))
            for vi, body in enumerate(bodies, start=1):
                t.versions.append(PromptVersion(version=vi, body=body, changelog="Initial version" if vi == 1 else "Added audience and output structure",
                                                created_by=t.created_by))
            for r in range(3 + oi):
                t.ratings.append(PromptRating(user_id=f"rater-{r}", stars=max(1, min(5, round(3 + m / 2 + rng.uniform(-1.2, 0.8))))))
            s.add(t)
        # 12 weeks of usage per team, growing with maturity
        for t in teams:
            base = t.headcount * (0.08 + 0.12 * oi)
            for w in range(12):
                week = ANCHOR - timedelta(weeks=11 - w)
                au = min(t.headcount, int(base * (1 + w * (0.04 + 0.02 * oi)) + rng.randint(0, 3)))
                s.add(UsageSnapshot(org_id=org.id, team_id=t.id, week_start=week, active_users=au,
                                    sessions=au * rng.randint(3, 6), minutes_saved=au * rng.randint(18, 40)))
                counts["snapshots"] += 1
        counts["organizations"] += 1
        counts["users"] += len(users)
    s.commit()
    return counts
