
from fastapi import APIRouter, Body, HTTPException

from app.services.job_validation import validate_extracted_job

router = APIRouter(
    prefix="/jobs",
    tags=["Job Validation"],
)


@router.post("/validate")
def validate_job(payload: dict = Body(...)):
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

    return validate_extracted_job(source_url, job)
