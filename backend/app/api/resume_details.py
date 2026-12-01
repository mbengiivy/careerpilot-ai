from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.candidate import CandidateProfile
from app.models.resume_details import CandidateResumeDetails
from app.schemas.resume_details import (
    ResumeDetailsResponse,
    ResumeDetailsUpsert,
)

router = APIRouter(
    prefix="/candidates",
    tags=["Candidate Resume Details"],
)


@router.get(
    "/{candidate_id}/resume",
    response_model=ResumeDetailsResponse,
)
def get_resume_details(
    candidate_id: int,
    db: Session = Depends(get_db),
):
    candidate = db.get(CandidateProfile, candidate_id)

    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")

    statement = select(CandidateResumeDetails).where(
        CandidateResumeDetails.candidate_id == candidate_id
    )

    details = db.scalars(statement).first()

    if details is None:
        raise HTTPException(
            status_code=404,
            detail="Resume details not found",
        )

    return details


@router.put(
    "/{candidate_id}/resume",
    response_model=ResumeDetailsResponse,
)
def save_resume_details(
    candidate_id: int,
    payload: ResumeDetailsUpsert,
    db: Session = Depends(get_db),
):
    candidate = db.get(CandidateProfile, candidate_id)

    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found")

    statement = select(CandidateResumeDetails).where(
        CandidateResumeDetails.candidate_id == candidate_id
    )

    details = db.scalars(statement).first()

    if details is None:
        details = CandidateResumeDetails(
            candidate_id=candidate_id,
            **payload.model_dump(),
        )
        db.add(details)
    else:
        for field, value in payload.model_dump().items():
            setattr(details, field, value)

    db.commit()
    db.refresh(details)

    return details
