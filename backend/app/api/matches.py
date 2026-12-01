from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.candidate import CandidateProfile
from app.models.job import Job
from app.models.job_match import JobMatch
from app.schemas.match import JobMatchResponse
from app.services.matching import calculate_match

router = APIRouter(
    prefix="/matches",
    tags=["Job Matching"],
)


@router.post("/{candidate_id}", response_model=list[JobMatchResponse])
def calculate_candidate_matches(
    candidate_id: int,
    db: Session = Depends(get_db),
):
    candidate = db.get(CandidateProfile, candidate_id)

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate profile not found",
        )

    jobs = db.scalars(
    select(Job).where(
        Job.status == "discovered",
        Job.source != "manual_test",
        ~Job.application_url.ilike("%example.com%"),
    )
).all()
    results = []

    for job in jobs:
        result = calculate_match(candidate, job)

        existing = db.scalar(
            select(JobMatch).where(
                JobMatch.candidate_id == candidate_id,
                JobMatch.job_id == job.id,
            )
        )

        if existing:
            for key, value in result.items():
                setattr(existing, key, value)
            match = existing
        else:
            match = JobMatch(
                candidate_id=candidate_id,
                job_id=job.id,
                **result,
            )
            db.add(match)

        results.append(match)

    db.commit()

    for match in results:
        db.refresh(match)

    return sorted(results, key=lambda item: item.score, reverse=True)


@router.get("/{candidate_id}", response_model=list[JobMatchResponse])
def get_candidate_matches(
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
    select(JobMatch)
    .join(Job, Job.id == JobMatch.job_id)
    .where(
        JobMatch.candidate_id == candidate_id,
        Job.status == "discovered",
        Job.source != "manual_test",
        ~Job.application_url.ilike("%example.com%"),
	JobMatch.breakdown["role_alignment"].as_float() > 0,
    )
    .order_by(JobMatch.score.desc())
)

    return db.scalars(statement).all()
