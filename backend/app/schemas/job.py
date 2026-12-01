from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import JobStatus


class JobCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    description_text: str = Field(min_length=20, max_length=30000)
    # Leave these out to let the system extract them from the description.
    required_skills: list[str] | None = None
    preferred_skills: list[str] | None = None
    min_experience_years: float | None = Field(default=None, ge=0, le=50)
    responsibilities: list[str] | None = None
    scoring_weights: dict[str, float] | None = None
    status: JobStatus = JobStatus.open


class JobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=255)
    description_text: str | None = Field(default=None, min_length=20, max_length=30000)
    required_skills: list[str] | None = None
    preferred_skills: list[str] | None = None
    min_experience_years: float | None = Field(default=None, ge=0, le=50)
    responsibilities: list[str] | None = None
    scoring_weights: dict[str, float] | None = None
    status: JobStatus | None = None


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description_text: str
    required_skills: list[str]
    preferred_skills: list[str]
    min_experience_years: float
    responsibilities: list[str]
    scoring_weights: dict[str, float] | None
    status: JobStatus
    created_at: datetime
    applicant_count: int = 0


class ExtractIn(BaseModel):
    description_text: str = Field(min_length=20, max_length=30000)
