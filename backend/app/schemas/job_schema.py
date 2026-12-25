from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.url_safety import validate_scraper_url


class JobCreate(BaseModel):
    source_url: str = Field(min_length=8, max_length=1000)

    @field_validator("source_url")
    @classmethod
    def check_allowed_url(cls, value: str) -> str:
        return validate_scraper_url(value)


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str | None = None
    company: str | None = None
    location: str | None = None
    salary: str | None = None
    source: str | None = None
    job_type: str | None = None
    is_remote: bool = False
    summary: str | None = None
    category: str | None = None
    image_url: str | None = None
    source_url: str | None = None
    skills: str | None = None
    created_at: datetime
    status: str | None = None
    score: int = 0
    is_duplicate: bool = False


class JobDetail(JobOut):
    description: str | None = None
    clean_description: str | None = None


class JobSearchResponse(BaseModel):
    items: list[JobOut]
    total: int
    limit: int
    offset: int
