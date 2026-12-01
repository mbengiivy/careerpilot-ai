
import hashlib
from datetime import date, datetime, timezone
from urllib.parse import urlsplit, urlunsplit

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.job import Job
from app.services.job_validation import validate_extracted_job


def canonicalize_url(url: str) -> str:
    parsed = urlsplit(url.strip())

    hostname = (parsed.hostname or "").lower()
    port = parsed.port

    if port and not (
        (parsed.scheme == "https" and port == 443)
        or (parsed.scheme == "http" and port == 80)
    ):
        hostname = f"{hostname}:{port}"

    return urlunsplit((
        parsed.scheme.lower(),
        hostname,
        parsed.path.rstrip("/"),
        parsed.query,
        "",
    ))


def parse_date(value):
    if not value:
        return None

    try:
        parsed_date = date.fromisoformat(str(value)[:10])
        return datetime.combine(
            parsed_date,
            datetime.min.time(),
            tzinfo=timezone.utc,
        )
    except (ValueError, TypeError):
        return None


def ingest_job(db: Session, source_url: str, job_data: dict):
    validation = validate_extracted_job(source_url, job_data)

    if validation["decision"] == "excluded":
        return {
            "result": "excluded",
            "validation": validation,
        }

    title = job_data.get("job_title")
    company = job_data.get("company")

    # The current database model requires both fields.
    if not title or not str(title).strip():
        return {
            "result": "needs_review",
            "saved": False,
            "reason": "Job title is missing and cannot be saved.",
            "validation": validation,
        }

    if not company or not str(company).strip():
        return {
            "result": "needs_review",
            "saved": False,
            "reason": "Company name is missing and cannot be saved.",
            "validation": validation,
        }

    application_url = (
        job_data.get("application_url")
        or source_url
    )

    canonical_url = canonicalize_url(application_url)

    # First check for an existing application URL across sources.
    existing = db.scalar(
        select(Job).where(
            Job.application_url == application_url
        )
    )

    if existing:
        return {
            "result": "duplicate",
            "job_id": existing.id,
            "existing_status": existing.status,
        }

    # Generate a stable identifier for this discovered page.
    external_id = hashlib.sha256(
        canonicalize_url(source_url).encode("utf-8")
    ).hexdigest()

    existing = db.scalar(
        select(Job).where(
            Job.source == "firecrawl",
            Job.external_id == external_id,
        )
    )

    if existing:
        return {
            "result": "duplicate",
            "job_id": existing.id,
            "existing_status": existing.status,
        }

    status = (
        "discovered"
        if validation["decision"] == "eligible"
        else "needs_review"
    )

    raw_data = {
        "source_url": source_url,
        "extracted_job": job_data,
        "validation": validation,
    }

    record = Job(
        source="firecrawl",
        external_id=external_id,
        title=str(title).strip(),
        company=str(company).strip(),
        location=job_data.get("location"),
        workplace_type=job_data.get("workplace_type"),
        employment_type=job_data.get("employment_type"),
        description=job_data.get("description_summary"),
        application_url=application_url,
        posted_at=parse_date(job_data.get("posted_date")),
        expires_at=parse_date(
            job_data.get("application_deadline")
        ),
        status=status,
        raw_data=raw_data,
    )

    try:
        db.add(record)
        db.commit()
        db.refresh(record)

        return {
            "result": "saved",
            "job_id": record.id,
            "status": record.status,
            "validation": validation,
        }

    except Exception:
        db.rollback()
        raise
