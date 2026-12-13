from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_session
from ..models import ReadinessAssessment
from ..schemas import ReadinessIn
from ..security import ANY, LEADS, Actor, roles
from ..services import catalog, enablement, scoring

router = APIRouter(prefix="/api/readiness", tags=["readiness"])


def view(a: ReadinessAssessment) -> dict:
    sc = scoring.score_readiness(a.answers)
    return {"id": a.id, "overall": a.overall, "level": a.level, "dimension_scores": a.dimension_scores,
            "recommendations": sc["recommendations"], "assessed_on": a.assessed_on, "notes": a.notes,
            "questionnaire_version": a.questionnaire_version, "answers": a.answers, "created_by": a.created_by}


@router.get("/questionnaire")
def questionnaire(_: Actor = Depends(roles(*ANY))):
    return catalog.questionnaire()


@router.post("/preview")
def preview(body: ReadinessIn, _: Actor = Depends(roles(*ANY))):
    return scoring.score_readiness(body.answers)


@router.post("/assessments", status_code=201)
def create(body: ReadinessIn, actor: Actor = Depends(roles(*LEADS)), session: Session = Depends(get_session)):
    sc = scoring.score_readiness(body.answers)
    a = ReadinessAssessment(org_id=actor.org_id, created_by=actor.id, questionnaire_version=sc["questionnaire_version"],
                            answers=body.answers, dimension_scores=sc["dimension_scores"], overall=sc["overall"],
                            level=sc["level"], notes=body.notes, assessed_on=date.today())
    session.add(a)
    session.flush()
    enablement.audit(session, actor, actor.org_id, "readiness.assessed", "readiness", a.id, overall=a.overall)
    session.commit()
    return view(a)


@router.get("/assessments")
def history(actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    rows = session.scalars(select(ReadinessAssessment).where(ReadinessAssessment.org_id == actor.org_id)
                           .order_by(ReadinessAssessment.assessed_on, ReadinessAssessment.id)).all()
    return [view(a) for a in rows]


@router.get("/latest")
def latest(actor: Actor = Depends(roles(*ANY)), session: Session = Depends(get_session)):
    a = enablement.latest_assessment(session, actor.org_id)
    return view(a) if a else None
