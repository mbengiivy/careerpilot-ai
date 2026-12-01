from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class JobCreate(BaseModel):
    source: str = Field(min_length=1, max_length=100)
    external_id: str | None = None

    title: str = Field(min_length=2, max_length=255)
    company: str = Field(min_length=1, max_length=255)
    location: str | None = None

    workplace_type: str | None = None
    employment_type: str | None = None

    description: str | None = None
    application_url: str = Field(min_length=1)

    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str | None = None

    posted_at: datetime | None = None
    expires_at: datetime | None = None

    raw_data: dict | None = None


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: str
    external_id: str | None
    title: str
    company: str
    location: str | None
    workplace_type: str | None
    employment_type: str | None
    description: str | None
    application_url: str
    salary_min: int | None
    salary_max: int | None
    salary_currency: str | None
    posted_at: datetime | None
    expires_at: datetime | None
    status: str
    created_at: datetime
