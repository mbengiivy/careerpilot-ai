from fastapi import FastAPI
from sqlalchemy import text

from app.database import Base, engine

from app.models.candidate import CandidateProfile
from app.models.resume_details import CandidateResumeDetails
from app.models.job import Job
from app.models.job_match import JobMatch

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
from app.models.application import Application
from app.models.application_document import ApplicationDocument
from app.models.application import Application
from app.api.applications import router as applications_router


Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="CareerPilot AI API",
    description="AI-powered job discovery and application assistant",
    version="0.7.0",
)

app.include_router(candidates_router)
app.include_router(resume_details_router)
app.include_router(jobs_router)
app.include_router(matches_router)
app.include_router(sources_router)
app.include_router(greenhouse_router)
app.include_router(lever_router)
app.include_router(internet_discovery_router)
app.include_router(page_scraping_router)
app.include_router(job_validation_router)
app.include_router(job_ingestion_router)
app.include_router(discovery_router)
app.include_router(applications_router)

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
