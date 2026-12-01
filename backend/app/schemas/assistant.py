from typing import Any

from pydantic import BaseModel, Field


class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=600)
    job_id: int | None = None


class Citation(BaseModel):
    ref: str
    candidate_id: int
    candidate_name: str
    excerpt: str
    similarity: float


class AskOut(BaseModel):
    answer: str
    mode: str  # "generated" (Gemini + retrieval) or "retrieval_only"
    insufficient_information: bool
    citations: list[Citation]
    notes: list[str] = []


class AIResult(BaseModel):
    data: dict[str, Any]
    injection_flags: list[str] = []
    unverified_removed: int = 0
    disclaimer: str = "AI-generated and advisory only. Verify against the resume. Hiring decisions are made by recruiters."
