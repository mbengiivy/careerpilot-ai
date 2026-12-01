from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.application import Application
from app.models.candidate import CandidateProfile
from app.models.job import Job
from app.models.job_match import JobMatch
from app.schemas.application import ApplicationResponse

router = APIRouter(
    prefix="/applications",
    tags=["Applications"],
)


@router.post(
    "/from-match/{match_id}",
    response_model=ApplicationResponse,
)
def create_application_from_match(
    match_id: int,
    db: Session = Depends(get_db),
):
    match = db.get(JobMatch, match_id)

    if match is None:
        raise HTTPException(
            status_code=404,
            detail="Job match not found",
        )

    candidate = db.get(CandidateProfile, match.candidate_id)
    job = db.get(Job, match.job_id)

    if candidate is None or job is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate or job record not found",
        )

    if job.status != "discovered":
        raise HTTPException(
            status_code=409,
            detail="This job is not currently available for application preparation",
        )

    existing = db.scalar(
        select(Application).where(
            Application.candidate_id == match.candidate_id,
            Application.job_id == match.job_id,
        )
    )

    if existing:
        return existing

    application = Application(
        candidate_id=match.candidate_id,
        job_id=match.job_id,
        status="draft",
    )

    db.add(application)
    db.commit()
    db.refresh(application)

    return application


@router.get(
    "/candidate/{candidate_id}",
    response_model=list[ApplicationResponse],
)
def list_candidate_applications(
    candidate_id: int,
    db: Session = Depends(get_db),
):
    candidate = db.get(CandidateProfile, candidate_id)

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate profile not found",
        )

    statement = (
        select(Application)
        .where(Application.candidate_id == candidate_id)
        .order_by(Application.created_at.desc())
    )

    return db.scalars(statement).all()


@router.get(
    "/{application_id}",
    response_model=ApplicationResponse,
)
def get_application(
    application_id: int,
    db: Session = Depends(get_db),
):
    application = db.get(Application, application_id)

    if application is None:
        raise HTTPException(
            status_code=404,
            detail="Application not found",
        )

    return application
