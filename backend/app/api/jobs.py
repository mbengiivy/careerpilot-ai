from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.job import Job
from app.schemas.job import JobCreate, JobResponse

router = APIRouter(
    prefix="/jobs",
    tags=["Jobs"],
)


@router.post(
    "/",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_job(
    job_data: JobCreate,
    db: Session = Depends(get_db),
):
    job = Job(**job_data.model_dump())

    db.add(job)

    try:
        db.commit()
        db.refresh(job)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This job already exists for this source.",
        )

    return job


@router.get("/", response_model=list[JobResponse])
def list_jobs(
    q: str | None = None,
    location: str | None = None,
    workplace_type: str | None = None,
    source: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    statement = select(Job).where(Job.status == "discovered")

    if q:
        search_term = f"%{q}%"
        statement = statement.where(
            or_(
                Job.title.ilike(search_term),
                Job.company.ilike(search_term),
                Job.description.ilike(search_term),
            )
        )

    if location:
        statement = statement.where(
            Job.location.ilike(f"%{location}%")
        )

    if workplace_type:
        statement = statement.where(
            Job.workplace_type.ilike(f"%{workplace_type}%")
        )

    if source:
        statement = statement.where(
            Job.source.ilike(f"%{source}%")
        )

    statement = statement.order_by(Job.created_at.desc()).limit(limit)

    return db.scalars(statement).all()


@router.get("/{job_id}", response_model=JobResponse)
def get_job(
    job_id: int,
    db: Session = Depends(get_db),
):
    job = db.get(Job, job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found",
        )

    return job
