from datetime import datetime

from pydantic import BaseModel, ConfigDict

class ApplicationDecisionRequest(BaseModel):
    approval_note: str | None = None

class ApplicationSubmissionRequest(BaseModel):
    submission_reference: str | None = None

class ApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    job_id: int
    status: str
    approval_requested_at: datetime | None
    approved_at: datetime | None
    rejected_at: datetime | None
    submitted_at: datetime | None
    approval_note: str | None
    submission_reference: str | None
    created_at: datetime
    updated_at: datetime
