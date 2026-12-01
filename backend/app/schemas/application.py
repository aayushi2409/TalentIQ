from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.enums import ApplicationStage


class ApplicationCreate(BaseModel):
    candidate_id: int
    job_id: int


class StageUpdate(BaseModel):
    stage: ApplicationStage
    notes: str | None = Field(default=None, max_length=2000)


class MatchOut(BaseModel):
    final_score: float
    keyword_score: float
    tfidf_score: float
    semantic_score: float | None
    experience_score: float
    contributions: dict[str, float]
    weights_used: dict[str, float]
    matched_skills: list[str]
    missing_skills: list[dict[str, str]]  # [{"skill":..., "importance": required|preferred}]
    evidence: list[dict[str, str]]
    notes: list[str] = []
    method_version: str
    computed_at: datetime


class ApplicationOut(BaseModel):
    id: int
    candidate_id: int
    candidate_name: str
    job_id: int
    job_title: str
    stage: str
    notes: str | None
    updated_at: datetime
    match: MatchOut | None = None
    processing_status: str | None = None


class WeightsIn(BaseModel):
    keyword: float
    tfidf: float
    semantic: float
    experience: float


class InterviewCreate(BaseModel):
    scheduled_at: datetime | None = None
    questions: list[dict[str, Any]] = []
    notes: str | None = Field(default=None, max_length=2000)


class InterviewOut(BaseModel):
    id: int
    application_id: int
    scheduled_at: datetime | None
    questions: list[dict[str, Any]]
    notes: str | None
    status: str
