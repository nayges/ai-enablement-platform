import json
from typing import Literal

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from ..config import Settings, get_settings
from ..db import get_session
from ..schemas import ChatIn, SnapshotIn
from ..security import ANY, LEADS, Actor, roles
from ..services import assistant, enablement as svc

router = APIRouter(prefix="/api", tags=["analytics", "assistant"])


@router.get("/analytics/adoption")
def adoption(weeks: int = 12, actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    return svc.adoption(session, actor.org_id, max(1, min(weeks, 52)))


@router.post("/analytics/snapshots", status_code=201)
def snapshot(body: SnapshotIn, actor: Actor = Depends(roles(*LEADS)), session: Session = Depends(get_session)):
    s = svc.upsert_snapshot(session, actor, body.team_id, body.week_start, body.active_users, body.sessions, body.minutes_saved)
    session.commit()
    return {"id": s.id, "team_id": s.team_id, "week_start": s.week_start, "active_users": s.active_users,
            "sessions": s.sessions, "minutes_saved": s.minutes_saved}


@router.post("/assistant/chat")
def chat(body: ChatIn, actor: Actor = Depends(roles(*ANY)), settings: Settings = Depends(get_settings),
         session: Session = Depends(get_session)):
    out = assistant.ask(session, settings, actor.org_id, body.message)
    svc.audit(session, actor, actor.org_id, "assistant.asked", "assistant", "-", provider=out["provider"],
              fallback=out["fallback"], chars=len(body.message))
    session.commit()
    return out


@router.get("/analytics/executive-brief")
def executive_brief(weeks: int = 12, actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    return svc.executive_brief(session, actor.org_id, weeks)


@router.get("/analytics/executive-brief/export")
def executive_brief_export(format: Literal["json", "csv"] = "json", weeks: int = 12,
                           actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    brief = svc.executive_brief(session, actor.org_id, weeks)
    w = brief["window_weeks"]
    if format == "csv":
        body, media = svc.executive_brief_csv(brief), "text/csv; charset=utf-8"
    else:
        body, media = json.dumps(brief, indent=2, default=str), "application/json"
    svc.audit(session, actor, actor.org_id, "analytics.brief_exported", "analytics", actor.org_id, format=format, weeks=w)
    session.commit()
    return Response(content=body, media_type=media, headers={
        "Content-Disposition": f'attachment; filename="enablement-brief-{actor.org_id}.{format}"',
        "X-Content-Type-Options": "nosniff"})
