import os
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


# ---------------------------------------------------------
# Configure an isolated test environment BEFORE app imports.
# ---------------------------------------------------------

TEST_DATABASE_PATH = (
    Path(tempfile.gettempdir()) / "careerpilot_ai_pytest.db"
)

if TEST_DATABASE_PATH.exists():
    TEST_DATABASE_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DATABASE_PATH}"
os.environ["JWT_SECRET_KEY"] = (
    "careerpilot-test-only-secret-key-not-for-production"
)
os.environ["JWT_ALGORITHM"] = "HS256"
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "60"
os.environ["AUTOMATION_API_TOKEN"] = "test-automation-token-" + ("x" * 32)
os.environ["AUTOMATION_CANDIDATE_ID"] = "2"

os.environ["AUTH_CANDIDATE_ID"] = "2"
os.environ["AUTH_CANDIDATE_EMAIL"] = "candidate@test.example"
os.environ["AUTH_CANDIDATE_PASSWORD"] = "CandidateTestPassword123!"

os.environ["AUTH_REVIEWER_EMAIL"] = "reviewer@test.example"
os.environ["AUTH_REVIEWER_PASSWORD"] = "ReviewerTestPassword123!"


# Make backend imports available when pytest runs from repository root.
BACKEND_PATH = Path(__file__).resolve().parents[1]

if str(BACKEND_PATH) not in sys.path:
    sys.path.insert(0, str(BACKEND_PATH))


# Import models before creating tables.
from app.database import Base, SessionLocal, engine, get_db
from app.models.candidate import CandidateProfile
from app.models.job import Job
from app.models.job_match import JobMatch
from app.models.application import Application
from app.models.application_document import ApplicationDocument
from app.models.application_status_history import ApplicationStatusHistory
from app.models.resume_details import CandidateResumeDetails
from app.models.user import User
from app.security import create_access_token, hash_password


# main.py creates tables and bootstraps users during import.
# Seed the configured candidate profile first.
Base.metadata.create_all(bind=engine)

with SessionLocal() as db:
    if db.get(CandidateProfile, 2) is None:
        db.add(
            CandidateProfile(
                id=2,
                full_name="Test Candidate",
                location="Nairobi",
                headline="Test Cloud Engineer",
                summary="Candidate used only for automated tests.",
                target_roles=["DevOps Engineer"],
                skills=["AWS", "Linux", "Docker"],
                certifications=["AWS Certified Cloud Practitioner"],
            )
        )
        db.commit()


from app.main import app


@pytest.fixture(scope="session", autouse=True)
def test_database():
    """
    Recreate a clean test schema and seed deterministic test records.

    This database is separate from the user's PostgreSQL database.
    """

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        candidate_one = CandidateProfile(
            id=1,
            full_name="Other Test Candidate",
            location="Nairobi",
            headline="Other Candidate",
            summary="Second test candidate.",
            target_roles=["Cloud Engineer"],
            skills=["Linux"],
            certifications=[],
        )

        candidate_two = CandidateProfile(
            id=2,
            full_name="Test Candidate",
            location="Nairobi",
            headline="Test Cloud Engineer",
            summary="Candidate used only for automated tests.",
            target_roles=["DevOps Engineer"],
            skills=["AWS", "Linux", "Docker"],
            certifications=["AWS Certified Cloud Practitioner"],
        )

        db.add_all([candidate_one, candidate_two])
        db.flush()

        db.add(
            CandidateResumeDetails(
                candidate_id=2,
                experience=[
                    {
                        "role": "Cloud Support Associate Intern",
                        "company": "Example Cloud",
                        "dates": "2026",
                        "achievements": ["Resolved cloud support cases."],
                    }
                ],
                education=[
                    {"qualification": "Bachelor of IT", "institution": "Test University"}
                ],
                projects=[
                    {"name": "Observability Lab", "description": ["Built a monitoring lab."]}
                ],
                professional_links={},
            )
        )

        db.add_all(
            [
                User(
                    id=1,
                    email="candidate@test.example",
                    hashed_password=hash_password(
                        "CandidateTestPassword123!"
                    ),
                    role="candidate",
                    candidate_id=2,
                    is_active=True,
                ),
                User(
                    id=2,
                    email="reviewer@test.example",
                    hashed_password=hash_password(
                        "ReviewerTestPassword123!"
                    ),
                    role="reviewer",
                    candidate_id=None,
                    is_active=False,
                ),
            ]
        )

        job_one = Job(
            id=1,
            source="test_source",
            external_id="test-job-1",
            title="Junior DevOps Engineer",
            company="Test Company One",
            location="Nairobi",
            workplace_type="Remote",
            employment_type="Full-time",
            description="Test job for candidate two.",
            application_url="https://example.org/jobs/1",
            status="discovered",
        )

        job_two = Job(
            id=2,
            source="test_source",
            external_id="test-job-2",
            title="Cloud Engineer",
            company="Test Company Two",
            location="Nairobi",
            workplace_type="Remote",
            employment_type="Full-time",
            description="Test job for candidate one.",
            application_url="https://example.org/jobs/2",
            status="discovered",
        )

        db.add_all([job_one, job_two])
        db.flush()

        application_one = Application(
            id=1,
            candidate_id=2,
            job_id=1,
            status="draft",
        )

        application_two = Application(
            id=2,
            candidate_id=1,
            job_id=2,
            status="draft",
        )

        db.add_all([application_one, application_two])
        db.flush()

        db.add_all(
            [
                ApplicationDocument(
                    id=1,
                    application_id=1,
                    document_type="tailored_cv",
                    filename="candidate-two-cv.docx",
                    file_path="/tmp/careerpilot-test-cv.docx",
                    content_sha256="a" * 64,
                    file_size_bytes=100,
                    validation_report={},
                ),
                ApplicationDocument(
                    id=2,
                    application_id=2,
                    document_type="tailored_cv",
                    filename="candidate-one-cv.docx",
                    file_path="/tmp/careerpilot-test-other-cv.docx",
                    content_sha256="b" * 64,
                    file_size_bytes=100,
                    validation_report={},
                ),
            ]
        )

        db.add_all(
            [
                ApplicationStatusHistory(
                    application_id=1,
                    from_status=None,
                    to_status="draft",
                    note="Test application created",
                ),
                ApplicationStatusHistory(
                    application_id=2,
                    from_status=None,
                    to_status="draft",
                    note="Other test application created",
                ),
            ]
        )

        db.add_all(
            [
                JobMatch(
                    id=1,
                    candidate_id=2,
                    job_id=1,
                    score=90,
                    matched_skills=["AWS", "Linux"],
                    missing_skills=[],
                    breakdown={"eligibility": "eligible"},
                    rationale="Test match for candidate two.",
                ),
                JobMatch(
                    id=2,
                    candidate_id=1,
                    job_id=2,
                    score=80,
                    matched_skills=["Linux"],
                    missing_skills=[],
                    breakdown={"eligibility": "eligible"},
                    rationale="Test match for candidate one.",
                ),
            ]
        )

        db.commit()

    yield

    app.dependency_overrides.clear()


@pytest.fixture
def client(test_database):
    def override_get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def candidate_token(client):
    response = client.post(
        "/auth/login",
        json={
            "email": "candidate@test.example",
            "password": "CandidateTestPassword123!",
        },
    )

    assert response.status_code == 200

    return response.json()["access_token"]


@pytest.fixture
def reviewer_token(test_database):
    # Simulate a previously issued reviewer token. The account is inactive,
    # so protected endpoints must reject it even if a token already exists.
    with SessionLocal() as db:
        reviewer = db.get(User, 2)
        return create_access_token(reviewer)


@pytest.fixture
def candidate_headers(candidate_token):
    return {"Authorization": f"Bearer {candidate_token}"}


@pytest.fixture
def reviewer_headers(reviewer_token):
    return {"Authorization": f"Bearer {reviewer_token}"}
