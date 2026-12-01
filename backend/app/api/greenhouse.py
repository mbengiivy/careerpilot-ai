import httpx

from fastapi import APIRouter, Depends, HTTPException, Path
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.job import Job
from app.services.greenhouse import (
    fetch_board,
    fetch_jobs,
    is_relevant_job,
    normalize_job,
)

router = APIRouter(prefix="/sources", tags=["Job Sources"])


@router.post("/greenhouse/{board_token}/sync")
def sync_greenhouse(
    board_token: str = Path(min_length=1, max_length=100),
    db: Session = Depends(get_db),
):
    try:
        board = fetch_board(board_token)
        external_jobs = fetch_jobs(board_token)

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except httpx.HTTPStatusError as error:
        status = error.response.status_code

        if status == 404:
            raise HTTPException(
                status_code=404,
                detail="Greenhouse board not found. Check the board token.",
            )

        raise HTTPException(
            status_code=502,
            detail=f"Greenhouse returned HTTP {status}.",
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to the Greenhouse API.",
        )

    company_name = board.get("name") or board_token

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
            board_token,
            company_name,
        )

        if not normalized["application_url"]:
            skipped += 1
            continue

        existing = db.scalar(
            select(Job).where(
                Job.source == "greenhouse",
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
        "source": "Greenhouse",
        "company": company_name,
        "board_token": board_token,
        "jobs_received": len(external_jobs),
        "jobs_discovered": discovered,
        "jobs_updated": updated,
        "jobs_skipped": skipped,
        "message": "Greenhouse synchronization completed.",
    }
