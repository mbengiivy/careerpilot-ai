from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CandidateCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    location: str | None = None
    headline: str | None = None
    summary: str | None = None

    target_roles: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


class CandidateUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    location: str | None = None
    headline: str | None = None
    summary: str | None = None

    target_roles: list[str] | None = None
    skills: list[str] | None = None
    certifications: list[str] | None = None


class CandidateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    location: str | None
    headline: str | None
    summary: str | None
    target_roles: list[str]
    skills: list[str]
    certifications: list[str]
    created_at: datetime
