from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ResumeDetailsUpsert(BaseModel):
    experience: list[dict] = Field(default_factory=list)
    education: list[dict] = Field(default_factory=list)
    projects: list[dict] = Field(default_factory=list)
    professional_links: dict[str, str] = Field(default_factory=dict)
    source_cv: str | None = None


class ResumeDetailsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    candidate_id: int
    experience: list[dict]
    education: list[dict]
    projects: list[dict]
    professional_links: dict[str, str]
    source_cv: str | None
    created_at: datetime
    updated_at: datetime
