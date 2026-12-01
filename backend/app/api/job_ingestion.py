
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.job_ingestion import ingest_job

router = APIRouter(
    prefix="/jobs",
    tags=["Job Ingestion"],
)


@router.post("/ingest")
def ingest_job_endpoint(
    payload: dict,
    db: Session = Depends(get_db),
):
    source_url = payload.get("source_url")
    job = payload.get("job")

    if not source_url:
        raise HTTPException(
            status_code=400,
            detail="source_url is required.",
        )

    if not isinstance(job, dict):
        raise HTTPException(
            status_code=400,
            detail="job must contain an extracted job object.",
        )

    try:
        return ingest_job(db, source_url, job)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Job ingestion failed. The database transaction was rolled back.",
        )

