from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import GuardrailCheck, Team, UseCase
from ..schemas import CheckIn, TransitionIn, UseCaseIn, UseCasePatch
from ..security import ANY, LEADS, WRITERS, Actor, roles
from ..services import catalog, enablement as svc
from ..services.errors import AppError

router = APIRouter(prefix="/api", tags=["use-cases"])


@router.get("/teams")
def teams(actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    rows = session.scalars(select(Team).where(Team.org_id == actor.org_id).order_by(Team.name)).all()
    return [{"id": t.id, "name": t.name, "headcount": t.headcount} for t in rows]


@router.get("/policies")
def policies(_: Actor = Depends(roles(*ANY))):
    return catalog.policies()


@router.get("/use-cases")
def list_use_cases(status: str | None = None, actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    items = svc.matrix(session, actor.org_id)["items"]
    return [i for i in items if not status or i["status"] == status]


@router.get("/use-cases/matrix")
def matrix(actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    return svc.matrix(session, actor.org_id)


@router.post("/use-cases", status_code=201)
def create(body: UseCaseIn, actor: Actor = Depends(roles(*WRITERS)), session: Session = Depends(get_session)):
    uc = svc.create_use_case(session, actor, body.model_dump())
    session.commit()
    return svc.use_case_view(uc, svc.team_names(session, actor.org_id))


@router.get("/use-cases/{uc_id}")
def get(uc_id: int, actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    return svc.use_case_view(svc.get_scoped(session, UseCase, uc_id, actor.org_id), svc.team_names(session, actor.org_id))


@router.patch("/use-cases/{uc_id}")
def patch(uc_id: int, body: UseCasePatch, actor: Actor = Depends(roles(*WRITERS)), session: Session = Depends(get_session)):
    uc = svc.get_scoped(session, UseCase, uc_id, actor.org_id)
    svc.update_use_case(session, actor, uc, body.model_dump(exclude_unset=True))
    session.commit()
    return svc.use_case_view(uc, svc.team_names(session, actor.org_id))


@router.post("/use-cases/{uc_id}/transition")
def transition(uc_id: int, body: TransitionIn, actor: Actor = Depends(roles(*LEADS)), session: Session = Depends(get_session)):
    uc = svc.get_scoped(session, UseCase, uc_id, actor.org_id)
    svc.transition(session, actor, uc, body.to, body.reason)
    session.commit()
    return svc.use_case_view(uc, svc.team_names(session, actor.org_id))


@router.patch("/guardrail-checks/{check_id}")
def update_check(check_id: int, body: CheckIn, actor: Actor = Depends(roles(*LEADS)), session: Session = Depends(get_session)):
    check = session.get(GuardrailCheck, check_id)
    if check is None:
        raise AppError(404, "GuardrailCheck not found")
    svc.update_check(session, actor, check, body.status, body.note)
    session.commit()
    return svc.use_case_view(check.use_case, svc.team_names(session, actor.org_id))
