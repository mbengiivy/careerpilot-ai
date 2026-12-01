from datetime import datetime

from pydantic import BaseModel, ConfigDict


class JobMatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    job_id: int
    score: int
    matched_skills: list[str]
    missing_skills: list[str]
    breakdown: dict
    rationale: str
    created_at: datetime
