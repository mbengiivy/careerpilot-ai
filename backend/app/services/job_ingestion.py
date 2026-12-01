
import hashlib
from datetime import date, datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.job import Job
from app.services.job_validation import validate_extracted_job


TRACKING_PARAMS = {
    "fbclid",
    "gclid",
    "dclid",
    "msclkid",
    "ref",
    "source",
}

def canonicalize_url(url: str) -> str:
    parsed = urlsplit(url.strip())

    hostname = (parsed.hostname or "").lower()
    port = parsed.port

    if port and not (
        (parsed.scheme.lower() == "https" and port == 443)
        or (parsed.scheme.lower() == "http" and port == 80)
    ):
        hostname = f"{hostname}:{port}"

    query_params = [
        (key, value)
        for key, value in parse_qsl(
            parsed.query,
            keep_blank_values=True,
        )
        if not (
            key.lower() in TRACKING_PARAMS
            or key.lower().startswith("utm_")
        )
    ]

    query_params.sort()

    return urlunsplit((
        parsed.scheme.lower(),
        hostname,
        parsed.path.rstrip("/") or "/",
        urlencode(query_params),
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


def find_duplicate_by_url(db: Session, canonical_url: str):
    """
    Compare canonical application URLs across all job sources.

    Suitable for the current MVP database size. For larger datasets,
    store canonical URLs in a dedicated indexed database column.
    """
    existing_jobs = db.execute(
        select(Job.id, Job.application_url, Job.status)
    ).all()

    for job_id, application_url, status in existing_jobs:
        if canonicalize_url(application_url) == canonical_url:
            return {
                "job_id": job_id,
                "status": status,
            }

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

    canonical_application_url = canonicalize_url(application_url)
    canonical_source_url = canonicalize_url(source_url)

    # Check application URLs across all sources.
    duplicate = find_duplicate_by_url(
        db,
        canonical_application_url,
    )

    if duplicate:
        return {
            "result": "duplicate",
            "job_id": duplicate["job_id"],
            "existing_status": duplicate["status"],
        }

    # Generate a stable identifier for the Firecrawl source page.
    external_id = hashlib.sha256(
        canonical_source_url.encode("utf-8")
    ).hexdigest()

    # External IDs are source-specific.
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

