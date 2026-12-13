from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import Employee, Enrollment, LearningPath, Team
from ..schemas import EnrollIn, ModuleIn, PathIn
from ..security import ANY, LEADS, WRITERS, Actor, roles
from ..services import catalog, enablement as svc
from ..services.errors import AppError

router = APIRouter(prefix="/api/training", tags=["training"])


@router.get("/skills-gap")
def heatmap(actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    return svc.skills_heatmap(session, actor.org_id)


@router.get("/summary")
def summary(actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    return svc.training_summary(session, actor.org_id)


@router.get("/paths")
def paths(actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    ps = session.scalars(select(LearningPath).where(LearningPath.org_id == actor.org_id).order_by(LearningPath.id)).all()
    ens = session.scalars(select(Enrollment).where(Enrollment.org_id == actor.org_id)).all()
    return [svc.path_view(p, ens) for p in ps]


@router.post("/paths", status_code=201)
def create_path(body: PathIn, actor: Actor = Depends(roles(*LEADS)), session: Session = Depends(get_session)):
    skills = {s["key"] for s in catalog.skills()["skills"]}
    bad = [k for k, v in body.skill_awards.items() if k not in skills or not 0 <= v <= 4]
    mods = []
    for m in body.modules:
        if not isinstance(m.get("key"), str) or not isinstance(m.get("title"), str) or not isinstance(m.get("minutes"), int) or m["minutes"] <= 0:
            raise AppError(422, "Each module needs key (str), title (str) and minutes (positive int)")
        mods.append({"key": m["key"][:60], "title": m["title"][:160], "minutes": m["minutes"]})
    if len({m["key"] for m in mods}) != len(mods):
        raise AppError(422, "Module keys must be unique")
    if bad:
        raise AppError(422, "Unknown skill or level out of range", [{"detail": b} for b in bad])
    p = LearningPath(org_id=actor.org_id, title=body.title, description=body.description, target_roles=body.target_roles,
                     modules=mods, skill_awards=body.skill_awards)
    session.add(p)
    session.flush()
    svc.audit(session, actor, actor.org_id, "training.path_created", "learning_path", p.id, title=p.title)
    session.commit()
    return svc.path_view(p, [])


@router.get("/employees")
def employees(actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    names = dict(session.execute(select(Team.id, Team.name).where(Team.org_id == actor.org_id)).all())
    rows = session.scalars(select(Employee).where(Employee.org_id == actor.org_id).order_by(Employee.name, Employee.id)).all()
    from ..services.scoring import skill_gap
    return [{"id": e.id, "name": e.name, "team": names.get(e.team_id), "job_role": e.job_role, "skills": e.skills,
             "total_gap": sum(skill_gap(e.job_role, e.skills).values())} for e in rows]


@router.get("/enrollments")
def enrollments(actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    rows = session.execute(select(Enrollment, Employee.name, LearningPath.title, LearningPath.modules)
                           .join(Employee, Employee.id == Enrollment.employee_id)
                           .join(LearningPath, LearningPath.id == Enrollment.path_id)
                           .where(Enrollment.org_id == actor.org_id).order_by(Enrollment.id)).all()
    return [{"id": e.id, "employee_id": e.employee_id, "employee": n, "path_id": e.path_id, "path": t,
             "status": e.status, "completed_modules": e.completed_modules, "total_modules": len(mods),
             "progress": round(len(e.completed_modules) / len(mods) * 100), "enrolled_on": e.enrolled_on,
             "completed_on": e.completed_on} for e, n, t, mods in rows]


@router.post("/enrollments", status_code=201)
def enroll(body: EnrollIn, actor: Actor = Depends(roles(*WRITERS)), session: Session = Depends(get_session)):
    e = svc.enroll(session, actor, body.employee_id, body.path_id, date.today())
    session.commit()
    return {"id": e.id, "status": e.status, "completed_modules": e.completed_modules}


@router.post("/enrollments/{enrollment_id}/complete-module")
def complete(enrollment_id: int, body: ModuleIn, actor: Actor = Depends(roles(*WRITERS)), session: Session = Depends(get_session)):
    e = svc.get_scoped(session, Enrollment, enrollment_id, actor.org_id)
    svc.complete_module(session, actor, e, body.module_key, date.today())
    session.commit()
    emp = session.get(Employee, e.employee_id)
    return {"id": e.id, "status": e.status, "completed_modules": e.completed_modules, "employee_skills": emp.skills}
