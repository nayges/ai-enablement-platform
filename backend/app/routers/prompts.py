from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import PromptTemplate
from ..schemas import PromptIn, RatingIn, RenderIn, VersionIn
from ..security import ANY, WRITERS, Actor, roles
from ..services import enablement as svc

router = APIRouter(prefix="/api/prompts", tags=["prompts"])


@router.get("")
def list_prompts(q: str | None = None, category: str | None = None, actor: Actor = Depends(roles(*ANY)),
                 session: Session = Depends(get_session)):
    rows = session.scalars(select(PromptTemplate).where(PromptTemplate.org_id == actor.org_id).order_by(PromptTemplate.title)).all()
    out = [svc.prompt_view(t) for t in rows]
    if category:
        out = [p for p in out if p["category"] == category]
    if q:
        ql = q.lower()
        out = [p for p in out if ql in p["title"].lower() or ql in p["body"].lower()]
    return out


@router.post("", status_code=201)
def create(body: PromptIn, actor: Actor = Depends(roles(*WRITERS)), session: Session = Depends(get_session)):
    t = svc.create_prompt(session, actor, body.title, body.category, body.body, body.changelog)
    session.commit()
    return svc.prompt_view(t, detail=True)


@router.get("/{pid}")
def get(pid: int, actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    return svc.prompt_view(svc.get_scoped(session, PromptTemplate, pid, actor.org_id), detail=True)


@router.post("/{pid}/versions", status_code=201)
def version(pid: int, body: VersionIn, actor: Actor = Depends(roles(*WRITERS)), session: Session = Depends(get_session)):
    t = svc.add_version(session, actor, svc.get_scoped(session, PromptTemplate, pid, actor.org_id), body.body, body.changelog)
    session.commit()
    return svc.prompt_view(t, detail=True)


@router.post("/{pid}/rate")
def rate(pid: int, body: RatingIn, actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    t = svc.rate(session, actor, svc.get_scoped(session, PromptTemplate, pid, actor.org_id), body.stars, body.comment)
    session.commit()
    session.refresh(t)
    return svc.prompt_view(t, detail=True)


@router.post("/{pid}/render")
def render(pid: int, body: RenderIn, actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    return svc.render(svc.get_scoped(session, PromptTemplate, pid, actor.org_id), body.values, body.version)
