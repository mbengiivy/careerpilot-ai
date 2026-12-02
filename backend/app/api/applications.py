
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.application import Application
from app.models.application_document import ApplicationDocument
from app.models.application_status_history import ApplicationStatusHistory
from app.models.candidate import CandidateProfile
from app.models.job import Job
from app.models.job_match import JobMatch
from app.models.resume_details import CandidateResumeDetails
from app.schemas.application import (
    ApplicationDecisionRequest,
    ApplicationResponse,
    ApplicationStatusHistoryResponse,
    ApplicationSubmissionRequest,
)
from app.services.cover_letter_generator import generate_cover_letter
from app.services.resume_generator import generate_tailored_cv


router = APIRouter(
    prefix="/applications",
    tags=["Applications"],
)


def _record_status_change(
    db: Session,
    application: Application,
    new_status: str,
    note: str | None = None,
) -> None:
    """Update an application's status and record the transition."""
    previous_status = application.status

    application.status = new_status

    db.add(
        ApplicationStatusHistory(
            application_id=application.id,
            from_status=previous_status,
            to_status=new_status,
            note=note,
        )
    )


@router.post(
    "/from-match/{match_id}",
    response_model=ApplicationResponse,
)
def create_application_from_match(
    match_id: int,
    db: Session = Depends(get_db),
):
    match = db.get(JobMatch, match_id)

    if match is None:
        raise HTTPException(status_code=404, detail="Job match not found")

    candidate = db.get(CandidateProfile, match.candidate_id)
    job = db.get(Job, match.job_id)

    if candidate is None or job is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate or job record not found",
        )

    if job.status != "discovered":
        raise HTTPException(
            status_code=409,
            detail="This job is not currently available for application preparation",
        )

    existing = db.scalar(
        select(Application).where(
            Application.candidate_id == match.candidate_id,
            Application.job_id == match.job_id,
        )
    )

    if existing:
        return existing

    application = Application(
        candidate_id=match.candidate_id,
        job_id=match.job_id,
        status="draft",
    )

    db.add(application)
    db.flush()

    db.add(
        ApplicationStatusHistory(
            application_id=application.id,
            from_status=None,
            to_status="draft",
            note="Application created",
        )
    )

    db.commit()
    db.refresh(application)

    return application


@router.post(
    "/{application_id}/approve",
    response_model=ApplicationResponse,
)
def approve_application(
    application_id: int,
    payload: ApplicationDecisionRequest,
    db: Session = Depends(get_db),
):
    application = db.get(Application, application_id)

    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")

    if application.status != "pending_approval":
        raise HTTPException(
            status_code=409,
            detail="Only applications pending approval can be approved",
        )

    application.approved_at = datetime.now(timezone.utc)
    application.approval_note = payload.approval_note

    _record_status_change(
        db,
        application,
        "approved",
        payload.approval_note,
    )

    db.commit()
    db.refresh(application)

    return application


@router.post(
    "/{application_id}/reject",
    response_model=ApplicationResponse,
)
def reject_application(
    application_id: int,
    payload: ApplicationDecisionRequest,
    db: Session = Depends(get_db),
):
    application = db.get(Application, application_id)

    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")

    if application.status != "pending_approval":
        raise HTTPException(
            status_code=409,
            detail="Only applications pending approval can be rejected",
        )

    application.rejected_at = datetime.now(timezone.utc)
    application.approval_note = payload.approval_note

    _record_status_change(
        db,
        application,
        "rejected",
        payload.approval_note,
    )

    db.commit()
    db.refresh(application)

    return application


@router.get(
    "/candidate/{candidate_id}",
    response_model=list[ApplicationResponse],
)
def list_candidate_applications(
    candidate_id: int,
    db: Session = Depends(get_db),
):
    candidate = db.get(CandidateProfile, candidate_id)

    if candidate is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate profile not found",
        )

    statement = (
        select(Application)
        .where(Application.candidate_id == candidate_id)
        .order_by(Application.created_at.desc())
    )

    return db.scalars(statement).all()


@router.post("/{application_id}/generate-cv")
def generate_application_cv(
    application_id: int,
    db: Session = Depends(get_db),
):
    application = db.get(Application, application_id)

    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")

    if application.status != "draft":
        raise HTTPException(
            status_code=409,
            detail="CV generation is only allowed for draft applications",
        )

    existing = db.scalar(
        select(ApplicationDocument).where(
            ApplicationDocument.application_id == application_id,
            ApplicationDocument.document_type == "tailored_cv",
        )
    )

    candidate = db.get(CandidateProfile, application.candidate_id)
    job = db.get(Job, application.job_id)

    if candidate is None or job is None:
        raise HTTPException(status_code=404, detail="Candidate or job not found")

    if job.status != "discovered":
        raise HTTPException(status_code=409, detail="Job is no longer available")

    match = db.scalar(
        select(JobMatch)
        .where(
            JobMatch.candidate_id == application.candidate_id,
            JobMatch.job_id == application.job_id,
        )
        .order_by(JobMatch.created_at.desc())
    )

    if match is None:
        raise HTTPException(status_code=404, detail="Job match not found")

    breakdown = match.breakdown or {}
    eligibility = breakdown.get("eligibility")

    if eligibility not in {"eligible", "likely_eligible"}:
        raise HTTPException(
            status_code=409,
            detail=f"CV generation blocked: match eligibility is {eligibility}",
        )

    if breakdown.get("priority") == "Do Not Apply":
        raise HTTPException(
            status_code=409,
            detail="CV generation blocked: match is marked Do Not Apply",
        )

    resume_details = db.scalar(
        select(CandidateResumeDetails).where(
            CandidateResumeDetails.candidate_id == candidate.id
        )
    )

    if resume_details is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate resume details not found",
        )

    try:
        generated = generate_tailored_cv(
            candidate=candidate,
            job=job,
            resume_details=resume_details,
            application_id=application_id,
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=500,
            detail=f"CV generation failed: {exc}",
        ) from exc

    if existing:
        document = existing
        document.filename = generated["filename"]
        document.file_path = generated["file_path"]
        document.content_sha256 = generated["content_sha256"]
        document.file_size_bytes = generated["file_size_bytes"]
        document.validation_report = generated["validation_report"]
    else:
        document = ApplicationDocument(
            application_id=application_id,
            document_type="tailored_cv",
            filename=generated["filename"],
            file_path=generated["file_path"],
            content_sha256=generated["content_sha256"],
            file_size_bytes=generated["file_size_bytes"],
            validation_report=generated["validation_report"],
        )
        db.add(document)

    db.commit()
    db.refresh(document)

    return {
        "id": document.id,
        "application_id": document.application_id,
        "document_type": document.document_type,
        "filename": document.filename,
        "file_path": document.file_path,
        "content_sha256": document.content_sha256,
        "file_size_bytes": document.file_size_bytes,
        "validation_report": document.validation_report,
    }


@router.post("/{application_id}/generate-cover-letter")
def generate_application_cover_letter(
    application_id: int,
    db: Session = Depends(get_db),
):
    application = db.get(Application, application_id)

    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")

    if application.status != "draft":
        raise HTTPException(
            status_code=409,
            detail="Only draft applications can generate documents",
        )

    candidate = db.get(CandidateProfile, application.candidate_id)
    job = db.get(Job, application.job_id)

    if candidate is None or job is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate or job record not found",
        )

    if job.status != "discovered":
        raise HTTPException(status_code=409, detail="Job is no longer available")

    match = db.scalar(
        select(JobMatch)
        .where(
            JobMatch.candidate_id == application.candidate_id,
            JobMatch.job_id == application.job_id,
        )
        .order_by(JobMatch.created_at.desc())
    )

    if match is None:
        raise HTTPException(status_code=404, detail="Job match not found")

    breakdown = match.breakdown or {}

    if breakdown.get("eligibility") not in {"eligible", "likely_eligible"}:
        raise HTTPException(
            status_code=409,
            detail="Application does not meet eligibility requirements",
        )

    if breakdown.get("priority") == "Do Not Apply":
        raise HTTPException(
            status_code=409,
            detail="This job is marked Do Not Apply",
        )

    resume_details = db.scalar(
        select(CandidateResumeDetails).where(
            CandidateResumeDetails.candidate_id == candidate.id
        )
    )

    if resume_details is None:
        raise HTTPException(
            status_code=404,
            detail="Candidate resume details not found",
        )

    try:
        generated = generate_cover_letter(
            candidate=candidate,
            job=job,
            resume_details=resume_details,
            application_id=application_id,
        )
    except (OSError, ValueError) as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Cover letter generation failed: {exc}",
        ) from exc

    document = db.scalar(
        select(ApplicationDocument).where(
            ApplicationDocument.application_id == application_id,
            ApplicationDocument.document_type == "tailored_cover_letter",
        )
    )

    if document is None:
        document = ApplicationDocument(
            application_id=application_id,
            document_type="tailored_cover_letter",
            filename=generated["filename"],
            file_path=generated["file_path"],
            content_sha256=generated["content_sha256"],
            file_size_bytes=generated["file_size_bytes"],
            validation_report=generated["validation_report"],
        )
        db.add(document)
    else:
        document.filename = generated["filename"]
        document.file_path = generated["file_path"]
        document.content_sha256 = generated["content_sha256"]
        document.file_size_bytes = generated["file_size_bytes"]
        document.validation_report = generated["validation_report"]

    db.commit()
    db.refresh(document)

    return {
        "id": document.id,
        "application_id": document.application_id,
        "document_type": document.document_type,
        "filename": document.filename,
        "file_path": document.file_path,
        "content_sha256": document.content_sha256,
        "file_size_bytes": document.file_size_bytes,
        "validation_report": document.validation_report,
    }


@router.get("/{application_id}/documents/{document_id}/download")
def download_application_document(
    application_id: int,
    document_id: int,
    db: Session = Depends(get_db),
):
    application = db.get(Application, application_id)

    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")

    document = db.scalar(
        select(ApplicationDocument).where(
            ApplicationDocument.id == document_id,
            ApplicationDocument.application_id == application_id,
        )
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Application document not found",
        )

    generated_dir = Path("/app/documents/generated").resolve()
    file_path = Path(document.file_path).resolve()

    try:
        file_path.relative_to(generated_dir)
    except ValueError as exc:
        raise HTTPException(
            status_code=403,
            detail="Document path is not permitted",
        ) from exc

    if not file_path.is_file() or file_path.suffix.lower() != ".docx":
        raise HTTPException(status_code=404, detail="Document file not found")

    return FileResponse(
        path=file_path,
        filename=document.filename,
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "wordprocessingml.document"
        ),
    )


@router.get("/{application_id}/documents")
def list_application_documents(
    application_id: int,
    db: Session = Depends(get_db),
):
    application = db.get(Application, application_id)

    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")

    documents = db.scalars(
        select(ApplicationDocument)
        .where(ApplicationDocument.application_id == application_id)
        .order_by(ApplicationDocument.created_at.asc())
    ).all()

    return [
        {
            "id": document.id,
            "application_id": document.application_id,
            "document_type": document.document_type,
            "filename": document.filename,
            "content_sha256": document.content_sha256,
            "file_size_bytes": document.file_size_bytes,
            "validation_report": document.validation_report,
            "created_at": document.created_at,
        }
        for document in documents
    ]


@router.post(
    "/{application_id}/request-approval",
    response_model=ApplicationResponse,
)
def request_application_approval(
    application_id: int,
    db: Session = Depends(get_db),
):
    application = db.get(Application, application_id)

    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")

    if application.status != "draft":
        raise HTTPException(
            status_code=409,
            detail="Only draft applications can request approval",
        )

    documents = db.scalars(
        select(ApplicationDocument).where(
            ApplicationDocument.application_id == application_id
        )
    ).all()

    documents_by_type = {
        document.document_type: document
        for document in documents
    }

    required_types = {
        "tailored_cv",
        "tailored_cover_letter",
    }

    missing = required_types - documents_by_type.keys()

    if missing:
        raise HTTPException(
            status_code=409,
            detail=f"Required documents missing: {', '.join(sorted(missing))}",
        )

    for document_type in required_types:
        report = documents_by_type[document_type].validation_report or {}

        if not report or not all(
            value is True
            for key, value in report.items()
            if key in {
                "docx_readable",
                "required_sections_present",
                "source_cv_preserved",
                "required_content_present",
            }
        ):
            raise HTTPException(
                status_code=409,
                detail=f"{document_type} has not passed validation",
            )

        if not any(
            report.get(key) is True
            for key in {
                "required_sections_present",
                "required_content_present",
            }
        ):
            raise HTTPException(
                status_code=409,
                detail=f"{document_type} is missing required content validation",
            )

    application.approval_requested_at = datetime.now(timezone.utc)

    _record_status_change(
        db,
        application,
        "pending_approval",
        "Approval requested",
    )

    db.commit()
    db.refresh(application)

    return application


@router.get(
    "/{application_id}/history",
    response_model=list[ApplicationStatusHistoryResponse],
)
def get_application_status_history(
    application_id: int,
    db: Session = Depends(get_db),
):
    application = db.get(Application, application_id)

    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")

    statement = (
        select(ApplicationStatusHistory)
        .where(
            ApplicationStatusHistory.application_id == application_id
        )
        .order_by(
            ApplicationStatusHistory.changed_at.asc(),
            ApplicationStatusHistory.id.asc(),
        )
    )

    return db.scalars(statement).all()


@router.post(
    "/{application_id}/submit",
    response_model=ApplicationResponse,
)
def submit_application(
    application_id: int,
    request: ApplicationSubmissionRequest,
    db: Session = Depends(get_db),
):
    application = db.get(Application, application_id)

    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")

    if application.status != "approved":
        raise HTTPException(
            status_code=409,
            detail="Only approved applications can be submitted",
        )

    application.submitted_at = datetime.now(timezone.utc)
    application.submission_reference = (
        request.submission_reference.strip()
        if request.submission_reference
        else None
    )

    _record_status_change(
        db,
        application,
        "submitted",
        "Submission recorded",
    )

    db.commit()
    db.refresh(application)

    return application


@router.get(
    "/{application_id}",
    response_model=ApplicationResponse,
)
def get_application(
    application_id: int,
    db: Session = Depends(get_db),
):
    application = db.get(Application, application_id)

    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")

    return application

