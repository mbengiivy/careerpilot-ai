from fastapi import FastAPI, Depends
from sqlalchemy import select, text

from app.database import Base, SessionLocal, engine

from app.models.candidate import CandidateProfile
from app.models.resume_details import CandidateResumeDetails
from app.models.job import Job
from app.models.job_match import JobMatch
from app.models.application import Application
from app.models.application_document import ApplicationDocument
from app.models.application_status_history import ApplicationStatusHistory
from app.models.user import User

from app.api.auth import (
    router as auth_router,
    bootstrap_auth_users,
)

from app.api.candidates import router as candidates_router
from app.api.resume_details import router as resume_details_router
from app.api.jobs import router as jobs_router
from app.api.matches import router as matches_router
from app.api.sources import router as sources_router

from app.api.greenhouse import router as greenhouse_router
from app.api.lever import router as lever_router
from app.api.internet_discovery import router as internet_discovery_router
from app.api.page_scraping import router as page_scraping_router
from app.api.job_validation import router as job_validation_router
from app.api.job_ingestion import router as job_ingestion_router
from app.api.discovery import router as discovery_router
from app.api.applications import router as applications_router

from app.security import (
    authorize_application_access,
    authorize_candidate_access,
    authorize_discovery_access,
    authorize_job_write,
    get_current_user,
    require_reviewer,
)


# Create new tables without altering existing tables or records.
Base.metadata.create_all(bind=engine)


def backfill_application_status_history():
    """
    Build an initial history for applications created before
    application status tracking was introduced.

    Applications that already have history are left unchanged.
    """
    with SessionLocal() as db:
        applications = db.scalars(select(Application)).all()

        for application in applications:
            existing_history_id = db.scalar(
                select(ApplicationStatusHistory.id)
                .where(
                    ApplicationStatusHistory.application_id == application.id
                )
                .limit(1)
            )

            if existing_history_id is not None:
                continue

            events = []

            if application.created_at:
                events.append(
                    (
                        application.created_at,
                        "draft",
                        "Application created",
                    )
                )

            if application.approval_requested_at:
                events.append(
                    (
                        application.approval_requested_at,
                        "pending_approval",
                        "Approval requested",
                    )
                )

            if application.approved_at:
                events.append(
                    (
                        application.approved_at,
                        "approved",
                        application.approval_note,
                    )
                )

            if application.rejected_at:
                events.append(
                    (
                        application.rejected_at,
                        "rejected",
                        application.approval_note,
                    )
                )

            if application.submitted_at:
                events.append(
                    (
                        application.submitted_at,
                        "submitted",
                        "Submission recorded",
                    )
                )

            events.sort(key=lambda event: event[0])

            previous_status = None
            history_records = []

            for changed_at, new_status, note in events:
                history_records.append(
                    ApplicationStatusHistory(
                        application_id=application.id,
                        from_status=previous_status,
                        to_status=new_status,
                        note=note,
                        changed_at=changed_at,
                    )
                )

                previous_status = new_status

            if previous_status != application.status:
                history_records.append(
                    ApplicationStatusHistory(
                        application_id=application.id,
                        from_status=previous_status,
                        to_status=application.status,
                        note=(
                            "Existing status recorded during "
                            "history initialization"
                        ),
                        changed_at=(
                            application.updated_at or application.created_at
                        ),
                    )
                )

            if history_records:
                db.add_all(history_records)

        db.commit()


# The new users table exists before accounts are provisioned.
bootstrap_auth_users()

backfill_application_status_history()


app = FastAPI(
    title="CareerPilot AI API",
    description="AI-powered job discovery and application assistant",
    version="0.9.0",
)


app.include_router(auth_router)

# Candidate profile endpoints: owner or reviewer.
app.include_router(
    candidates_router,
    dependencies=[Depends(authorize_candidate_access)],
)

# Resume details: owner or reviewer.
app.include_router(
    resume_details_router,
    dependencies=[Depends(authorize_candidate_access)],
)

# Job listings remain readable by authenticated users.
# Job creation and modification require reviewer access.
app.include_router(
    jobs_router,
    dependencies=[Depends(authorize_job_write)],
)

# Candidate matching: owner or reviewer.
app.include_router(
    matches_router,
    dependencies=[Depends(authorize_candidate_access)],
)

# Application endpoints: ownership checks and reviewer-only decisions.
app.include_router(
    applications_router,
    dependencies=[Depends(authorize_application_access)],
)

# Candidate-specific discovery.
app.include_router(
    discovery_router,
    dependencies=[Depends(authorize_discovery_access)],
)

# Administrative integrations and ingestion.
app.include_router(
    sources_router,
    dependencies=[Depends(require_reviewer)],
)

app.include_router(
    greenhouse_router,
    dependencies=[Depends(require_reviewer)],
)

app.include_router(
    lever_router,
    dependencies=[Depends(require_reviewer)],
)

app.include_router(
    internet_discovery_router,
    dependencies=[Depends(require_reviewer)],
)

app.include_router(
    page_scraping_router,
    dependencies=[Depends(require_reviewer)],
)

app.include_router(
    job_validation_router,
    dependencies=[Depends(require_reviewer)],
)

app.include_router(
    job_ingestion_router,
    dependencies=[Depends(require_reviewer)],
)


@app.get("/")
def root():
    return {
        "message": "CareerPilot AI API is running",
        "status": "healthy",
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/db-health")
def database_health():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))

    return {
        "database": "connected",
        "status": "ok",
    }
