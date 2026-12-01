from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.job import Job
from app.services.remotive import (
    fetch_jobs,
    is_relevant_job,
    normalize_job,
)

router = APIRouter(
    prefix="/sources",
    tags=["Job Sources"],
)


@router.post("/remotive/sync")
def sync_remotive(
    limit: int = Query(default=300, ge=1, le=500),
    db: Session = Depends(get_db),
):
    try:
        external_jobs = fetch_jobs(limit)

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Remotive request failed: {str(error)}",
        )

    discovered = 0
    updated = 0
    skipped = 0

    for external_job in external_jobs:

        if not external_job.get("id"):
            skipped += 1
            continue

        if not is_relevant_job(external_job):
            skipped += 1
            continue

        normalized = normalize_job(external_job)

        if not normalized["application_url"]:
            skipped += 1
            continue

        existing = db.scalar(
            select(Job).where(
                Job.source == "remotive",
                Job.external_id == normalized["external_id"],
            )
        )

        if existing:
            # Update listing information without
            # changing its application status.
            for field, value in normalized.items():
                if field not in ("source", "external_id"):
                    setattr(existing, field, value)

            updated += 1

        else:
            db.add(Job(**normalized))
            discovered += 1

    db.commit()

    return {
        "source": "Remotive",
        "source_url": "https://remotive.com",
        "jobs_received": len(external_jobs),
        "jobs_discovered": discovered,
        "jobs_updated": updated,
        "jobs_skipped": skipped,
        "message": "Remotive synchronization completed.",
    }
