from datetime import datetime
from typing import Any

from pydantic import BaseModel


class SkillOut(BaseModel):
    name: str
    category: str | None = None
    evidence: str | None = None


class ResumeOut(BaseModel):
    id: int
    filename: str
    file_type: str
    status: str
    error_message: str | None = None
    injection_flags: list[str] = []
    uploaded_at: datetime


class CandidateListItem(BaseModel):
    """List view: deliberately excludes email and phone (data minimisation)."""
    id: int
    full_name: str
    experience_years: float
    top_skills: list[str]
    processing_status: str
    application_count: int
    created_at: datetime


class ApplicationBrief(BaseModel):
    id: int
    job_id: int
    job_title: str
    stage: str
    final_score: float | None = None


class CandidateOut(BaseModel):
    id: int
    full_name: str
    email: str | None
    phone: str | None
    experience_years: float
    education: list[dict[str, Any]]
    projects: list[dict[str, Any]]
    work_history: list[dict[str, Any]]
    skills: list[SkillOut]
    resumes: list[ResumeOut]
    applications: list[ApplicationBrief]
    created_at: datetime
