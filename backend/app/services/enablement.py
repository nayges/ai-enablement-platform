"""Business logic: use cases + guardrails, training, prompt library, adoption analytics, audit."""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import (AuditEvent, Employee, Enrollment, GuardrailCheck, LearningPath, PromptRating, PromptTemplate,
                      PromptVersion, ReadinessAssessment, Team, UsageSnapshot, UseCase)
from ..security import Actor
from . import catalog, scoring
from .errors import AppError

FLOW = {"intake": {"evaluating", "rejected"}, "evaluating": {"pilot", "rejected", "intake"},
        "pilot": {"production", "rejected", "evaluating"}, "production": {"pilot"}, "rejected": {"intake"}}
VAR_RE = re.compile(r"{{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*}}")


def audit(s: Session, actor: Actor | None, org_id: str, action: str, etype: str, eid, **detail) -> None:
    s.add(AuditEvent(org_id=org_id, actor_id=actor.id if actor else None, action=action, entity_type=etype,
                     entity_id=str(eid), detail=detail))


def get_scoped(s: Session, model, pk, org_id: str):
    obj = s.get(model, pk)
    if obj is None or getattr(obj, "org_id", None) != org_id:
        raise AppError(404, f"{model.__name__} not found")
    return obj


# ---------------- use cases & guardrails ----------------
def sync_checks(uc: UseCase) -> None:
    """Instantiate checklist items required for the use case's risk level (never deletes recorded evidence)."""
    have = {c.item_key for c in uc.checks}
    for p in catalog.policies()["policies"]:
        for item in p["items"]:
            if uc.risk_level in item["risk_levels"] and item["key"] not in have:
                uc.checks.append(GuardrailCheck(policy_key=p["key"], item_key=item["key"], required_for=item["required_for"]))


def blocking_checks(uc: UseCase, target: str) -> list[dict]:
    stages = {"pilot": {"pilot"}, "production": {"pilot", "production"}}.get(target, set())
    texts = {i["key"]: i["text"] for p in catalog.policies()["policies"] for i in p["items"]}
    required = {i["key"] for p in catalog.policies()["policies"] for i in p["items"] if uc.risk_level in i["risk_levels"]}
    return [{"gate": c.policy_key, "detail": texts.get(c.item_key, c.item_key), "item_key": c.item_key}
            for c in uc.checks if c.required_for in stages and c.status == "pending" and c.item_key in required]


def use_case_view(uc: UseCase, team_names: dict[int, str] | None = None) -> dict:
    r = scoring.roi(uc.annual_hours_saved, uc.hourly_cost, uc.implementation_cost, uc.annual_run_cost)
    texts = {i["key"]: i["text"] for p in catalog.policies()["policies"] for i in p["items"]}
    checks = [{"id": c.id, "policy_key": c.policy_key, "item_key": c.item_key, "text": texts.get(c.item_key, c.item_key),
               "required_for": c.required_for, "status": c.status, "note": c.note} for c in uc.checks]
    done = sum(1 for c in uc.checks if c.status != "pending")
    return {"id": uc.id, "title": uc.title, "description": uc.description, "status": uc.status, "impact": uc.impact,
            "effort": uc.effort, "risk_level": uc.risk_level, "team_id": uc.team_id,
            "team": (team_names or {}).get(uc.team_id) if uc.team_id else None, "submitted_by": uc.submitted_by,
            "annual_hours_saved": uc.annual_hours_saved, "hourly_cost": uc.hourly_cost,
            "implementation_cost": uc.implementation_cost, "annual_run_cost": uc.annual_run_cost,
            "roi": r, "quadrant": scoring.quadrant(uc.impact, uc.effort),
            "priority_score": scoring.priority_score(uc.impact, uc.effort, r["roi_pct"]),
            "guardrails": {"total": len(checks), "done": done, "items": checks},
            "created_at": uc.created_at, "updated_at": uc.updated_at}


def team_names(s: Session, org_id: str) -> dict[int, str]:
    return dict(s.execute(select(Team.id, Team.name).where(Team.org_id == org_id)).all())


def create_use_case(s: Session, actor: Actor, data: dict) -> UseCase:
    if data.get("team_id") is not None:
        get_scoped(s, Team, data["team_id"], actor.org_id)
    uc = UseCase(org_id=actor.org_id, submitted_by=actor.id, status="intake", **data)
    sync_checks(uc)
    s.add(uc)
    s.flush()
    audit(s, actor, actor.org_id, "use_case.created", "use_case", uc.id, title=uc.title)
    return uc


def update_use_case(s: Session, actor: Actor, uc: UseCase, data: dict) -> UseCase:
    if actor.role == "contributor" and uc.submitted_by != actor.id:
        raise AppError(403, "Contributors may only edit their own use cases")
    if "team_id" in data and data["team_id"] is not None:
        get_scoped(s, Team, data["team_id"], actor.org_id)
    for k, v in data.items():
        setattr(uc, k, v)
    sync_checks(uc)
    audit(s, actor, actor.org_id, "use_case.updated", "use_case", uc.id, fields=sorted(data))
    return uc


def transition(s: Session, actor: Actor, uc: UseCase, to: str, reason: str | None) -> UseCase:
    if to not in FLOW.get(uc.status, set()):
        raise AppError(409, f"Cannot move a use case from '{uc.status}' to '{to}'")
    if to in ("pilot", "production"):
        blockers = blocking_checks(uc, to)
        if blockers:
            raise AppError(409, f"{len(blockers)} guardrail item(s) must be met before '{to}'", blockers)
    if to == "rejected" and not (reason and reason.strip()):
        raise AppError(422, "A reason is required to reject a use case")
    prev, uc.status = uc.status, to
    audit(s, actor, actor.org_id, "use_case.transition", "use_case", uc.id, from_status=prev, to_status=to, reason=reason)
    return uc


def update_check(s: Session, actor: Actor, check: GuardrailCheck, status: str, note: str | None) -> GuardrailCheck:
    if check.use_case.org_id != actor.org_id:
        raise AppError(404, "GuardrailCheck not found")
    if status == "not_applicable" and not (note and note.strip()):
        raise AppError(422, "Marking an item not applicable needs a justification note")
    check.status, check.note, check.updated_by = status, (note or "").strip(), actor.id
    audit(s, actor, actor.org_id, "guardrail.updated", "guardrail_check", check.id, item=check.item_key, status=status)
    return check


def matrix(s: Session, org_id: str) -> dict:
    names = team_names(s, org_id)
    ucs = s.scalars(select(UseCase).where(UseCase.org_id == org_id).order_by(UseCase.id)).all()
    items = [use_case_view(u, names) for u in ucs]
    active = [i for i in items if i["status"] != "rejected"]
    quad = defaultdict(int)
    for i in active:
        quad[i["quadrant"]] += 1
    return {"items": sorted(items, key=lambda i: -i["priority_score"]), "quadrants": dict(quad),
            "total_annual_benefit": round(sum(i["roi"]["annual_benefit"] for i in active), 2)}


# ---------------- training ----------------
def skills_heatmap(s: Session, org_id: str) -> dict:
    cat = catalog.skills()
    keys = [k["key"] for k in cat["skills"]]
    teams = s.scalars(select(Team).where(Team.org_id == org_id).order_by(Team.name)).all()
    emps = s.scalars(select(Employee).where(Employee.org_id == org_id)).all()
    rows = []
    for t in teams:
        members = [e for e in emps if e.team_id == t.id]
        cells = {}
        for k in keys:
            gaps = [scoring.skill_gap(e.job_role, e.skills).get(k, 0) for e in members]
            cells[k] = round(sum(gaps) / len(gaps), 2) if gaps else 0.0
        rows.append({"team_id": t.id, "team": t.name, "employees": len(members), "gaps": cells})
    org_avg = {k: round(sum(r["gaps"][k] * r["employees"] for r in rows) / max(1, sum(r["employees"] for r in rows)), 2)
               for k in keys}
    return {"skills": cat["skills"], "rows": rows, "org_average_gap": org_avg,
            "largest_gap": max(org_avg, key=lambda k: (org_avg[k], k)) if org_avg else None}


def path_view(p: LearningPath, enrollments: list[Enrollment]) -> dict:
    mine = [e for e in enrollments if e.path_id == p.id]
    done = sum(1 for e in mine if e.status == "completed")
    return {"id": p.id, "title": p.title, "description": p.description, "target_roles": p.target_roles,
            "modules": p.modules, "skill_awards": p.skill_awards, "total_minutes": sum(m["minutes"] for m in p.modules),
            "enrolled": len(mine), "completed": done, "completion_rate": round(done / len(mine) * 100, 1) if mine else 0.0}


def enroll(s: Session, actor: Actor, employee_id: int, path_id: int, today: date) -> Enrollment:
    get_scoped(s, Employee, employee_id, actor.org_id)
    get_scoped(s, LearningPath, path_id, actor.org_id)
    if s.scalar(select(Enrollment).where(Enrollment.employee_id == employee_id, Enrollment.path_id == path_id)):
        raise AppError(409, "Employee is already enrolled in this path")
    e = Enrollment(org_id=actor.org_id, employee_id=employee_id, path_id=path_id, completed_modules=[], enrolled_on=today)
    s.add(e)
    s.flush()
    audit(s, actor, actor.org_id, "training.enrolled", "enrollment", e.id, employee_id=employee_id, path_id=path_id)
    return e


def complete_module(s: Session, actor: Actor, e: Enrollment, module_key: str, today: date) -> Enrollment:
    path = s.get(LearningPath, e.path_id)
    keys = [m["key"] for m in path.modules]
    if module_key not in keys:
        raise AppError(422, f"Unknown module '{module_key}' for this path")
    if module_key in e.completed_modules:
        raise AppError(409, "Module already completed")
    e.completed_modules = [*e.completed_modules, module_key]
    if set(e.completed_modules) >= set(keys):
        e.status, e.completed_on = "completed", today
        emp = s.get(Employee, e.employee_id)  # completing a path raises the awarded skills (never lowers them)
        emp.skills = {**emp.skills, **{k: max(int(emp.skills.get(k, 0)), int(v)) for k, v in path.skill_awards.items()}}
    audit(s, actor, actor.org_id, "training.module_completed", "enrollment", e.id, module=module_key, status=e.status)
    return e


# ---------------- prompt library ----------------
def variables(body: str) -> list[str]:
    seen: list[str] = []
    for v in VAR_RE.findall(body):
        if v not in seen:
            seen.append(v)
    return seen


def prompt_view(t: PromptTemplate, detail: bool = False) -> dict:
    stars = [r.stars for r in t.ratings]
    cur = next((v for v in t.versions if v.version == t.current_version), t.versions[-1] if t.versions else None)
    out = {"id": t.id, "slug": t.slug, "title": t.title, "category": t.category, "created_by": t.created_by,
           "current_version": t.current_version, "versions_count": len(t.versions),
           "rating_avg": round(sum(stars) / len(stars), 2) if stars else None, "rating_count": len(stars),
           "body": cur.body if cur else "", "variables": variables(cur.body) if cur else []}
    if detail:
        out["versions"] = [{"version": v.version, "body": v.body, "changelog": v.changelog, "created_by": v.created_by,
                            "created_at": v.created_at} for v in reversed(t.versions)]
        out["ratings"] = [{"user_id": r.user_id, "stars": r.stars, "comment": r.comment} for r in t.ratings]
    return out


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:80] or "prompt"


def create_prompt(s: Session, actor: Actor, title: str, category: str, body: str, changelog: str) -> PromptTemplate:
    slug = slugify(title)
    if s.scalar(select(PromptTemplate.id).where(PromptTemplate.org_id == actor.org_id, PromptTemplate.slug == slug)):
        raise AppError(409, "A prompt with this title already exists")
    t = PromptTemplate(org_id=actor.org_id, slug=slug, title=title, category=category, created_by=actor.id, current_version=1)
    t.versions.append(PromptVersion(version=1, body=body, changelog=changelog or "Initial version", created_by=actor.id))
    s.add(t)
    s.flush()
    audit(s, actor, actor.org_id, "prompt.created", "prompt", t.id, slug=slug)
    return t


def add_version(s: Session, actor: Actor, t: PromptTemplate, body: str, changelog: str) -> PromptTemplate:
    if actor.role == "contributor" and t.created_by != actor.id:
        raise AppError(403, "Contributors may only version their own prompts")
    if t.versions and t.versions[-1].body == body:
        raise AppError(409, "New version is identical to the current one")
    n = max(v.version for v in t.versions) + 1
    t.versions.append(PromptVersion(version=n, body=body, changelog=changelog, created_by=actor.id))
    t.current_version = n
    audit(s, actor, actor.org_id, "prompt.versioned", "prompt", t.id, version=n)
    return t


def rate(s: Session, actor: Actor, t: PromptTemplate, stars: int, comment: str) -> PromptTemplate:
    r = s.scalar(select(PromptRating).where(PromptRating.template_id == t.id, PromptRating.user_id == actor.id))
    if r:
        r.stars, r.comment = stars, comment
    else:
        t.ratings.append(PromptRating(user_id=actor.id, stars=stars, comment=comment))
    audit(s, actor, actor.org_id, "prompt.rated", "prompt", t.id, stars=stars)
    return t


def render(t: PromptTemplate, values: dict[str, str], version: int | None) -> dict:
    v = next((x for x in t.versions if x.version == (version or t.current_version)), None)
    if v is None:
        raise AppError(404, "Version not found")
    missing = [n for n in variables(v.body) if not str(values.get(n, "")).strip()]
    if missing:
        raise AppError(422, "Missing values for template variables", [{"detail": m} for m in missing])
    text = VAR_RE.sub(lambda m: str(values[m.group(1)]), v.body)
    return {"version": v.version, "text": text}


# ---------------- adoption analytics ----------------
def adoption(s: Session, org_id: str, weeks: int = 12) -> dict:
    teams = s.scalars(select(Team).where(Team.org_id == org_id).order_by(Team.name)).all()
    headcount = sum(t.headcount for t in teams)
    snaps = s.scalars(select(UsageSnapshot).where(UsageSnapshot.org_id == org_id).order_by(UsageSnapshot.week_start)).all()
    weeks_all = sorted({x.week_start for x in snaps})[-weeks:]
    by_week = []
    for w in weeks_all:
        rows = [x for x in snaps if x.week_start == w]
        au = sum(x.active_users for x in rows)
        by_week.append({"week_start": w.isoformat(), "active_users": au, "sessions": sum(x.sessions for x in rows),
                        "hours_saved": round(sum(x.minutes_saved for x in rows) / 60, 1),
                        "adoption_rate": round(au / headcount * 100, 1) if headcount else 0.0})
    recent = set(weeks_all[-4:])
    names = {t.id: t for t in teams}
    by_team = []
    for t in teams:
        rows = [x for x in snaps if x.team_id == t.id and x.week_start in recent]
        last = max((x for x in rows), key=lambda x: x.week_start, default=None)
        by_team.append({"team": t.name, "headcount": t.headcount, "sessions_4w": sum(x.sessions for x in rows),
                        "hours_saved_4w": round(sum(x.minutes_saved for x in rows) / 60, 1),
                        "active_users": last.active_users if last else 0,
                        "adoption_rate": round((last.active_users if last else 0) / t.headcount * 100, 1)})
    statuses = dict(s.execute(select(UseCase.status, func.count()).where(UseCase.org_id == org_id).group_by(UseCase.status)).all())
    funnel = [{"stage": st, "count": int(statuses.get(st, 0))} for st in ("intake", "evaluating", "pilot", "production")]
    reached_pilot = int(statuses.get("pilot", 0)) + int(statuses.get("production", 0))
    _ = names
    return {"headcount": headcount, "weekly": by_week, "by_team": by_team, "funnel": funnel,
            "pilot_to_production_rate": round(int(statuses.get("production", 0)) / reached_pilot * 100, 1) if reached_pilot else None,
            "total_hours_saved": round(sum(w["hours_saved"] for w in by_week), 1),
            "active_users_latest": by_week[-1]["active_users"] if by_week else 0,
            "active_users_change": (by_week[-1]["active_users"] - by_week[-5]["active_users"]) if len(by_week) >= 5 else None}


def upsert_snapshot(s: Session, actor: Actor, team_id: int, week_start: date, active_users: int, sessions: int,
                    minutes_saved: int) -> UsageSnapshot:
    team = get_scoped(s, Team, team_id, actor.org_id)
    if week_start.weekday() != 0:
        raise AppError(422, "week_start must be a Monday")
    if active_users > team.headcount:
        raise AppError(422, "active_users cannot exceed the team headcount")
    snap = s.scalar(select(UsageSnapshot).where(UsageSnapshot.team_id == team_id, UsageSnapshot.week_start == week_start))
    if snap is None:
        snap = UsageSnapshot(org_id=actor.org_id, team_id=team_id, week_start=week_start, active_users=0, sessions=0, minutes_saved=0)
        s.add(snap)
    snap.active_users, snap.sessions, snap.minutes_saved = active_users, sessions, minutes_saved
    s.flush()
    audit(s, actor, actor.org_id, "usage.recorded", "usage_snapshot", snap.id, team_id=team_id, week=week_start.isoformat())
    return snap


# ---------------- overview ----------------
def latest_assessment(s: Session, org_id: str) -> ReadinessAssessment | None:
    return s.scalar(select(ReadinessAssessment).where(ReadinessAssessment.org_id == org_id)
                    .order_by(ReadinessAssessment.assessed_on.desc(), ReadinessAssessment.id.desc()).limit(1))


def training_summary(s: Session, org_id: str) -> dict:
    ens = s.scalars(select(Enrollment).where(Enrollment.org_id == org_id)).all()
    emps = s.scalar(select(func.count()).select_from(Employee).where(Employee.org_id == org_id)) or 0
    done = sum(1 for e in ens if e.status == "completed")
    return {"employees": emps, "enrollments": len(ens), "completed": done,
            "completion_rate": round(done / len(ens) * 100, 1) if ens else 0.0}


def monday(d: date) -> date:
    return d - timedelta(days=d.weekday())
