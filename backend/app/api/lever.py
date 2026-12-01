
import httpx

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.job import Job
from app.services.lever import (
    fetch_jobs,
    is_relevant_job,
    normalize_job,
)

router = APIRouter(prefix="/sources", tags=["Job Sources"])


@router.post("/lever/{site}/sync")
def sync_lever(
    site: str = Path(min_length=1, max_length=100),
    company_name: str = Query(default=None, max_length=200),
    limit: int = Query(default=500, ge=1, le=500),
    db: Session = Depends(get_db),
):
    try:
        external_jobs = fetch_jobs(site, limit)

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except httpx.HTTPStatusError as error:
        status = error.response.status_code

        if status == 404:
            raise HTTPException(
                status_code=404,
                detail="Lever career site not found. Check the site identifier.",
            )

        raise HTTPException(
            status_code=502,
            detail=f"Lever returned HTTP {status}.",
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to the Lever API.",
        )

    resolved_company = company_name or site.replace("-", " ").replace("_", " ").title()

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

        normalized = normalize_job(
            external_job,
            site,
            resolved_company,
        )

        if not normalized["application_url"]:
            skipped += 1
            continue

        existing = db.scalar(
            select(Job).where(
                Job.source == "lever",
                Job.external_id == normalized["external_id"],
            )
        )

        if existing:
            for field, value in normalized.items():
                if field not in ("source", "external_id"):
                    setattr(existing, field, value)

            updated += 1

        else:
            db.add(Job(**normalized))
            discovered += 1

    db.commit()

    return {
        "source": "Lever",
        "company": resolved_company,
        "site": site,
        "jobs_received": len(external_jobs),
        "jobs_discovered": discovered,
        "jobs_updated": updated,
        "jobs_skipped": skipped,
        "message": "Lever synchronization completed.",
    }
