from fastapi import APIRouter, Depends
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
