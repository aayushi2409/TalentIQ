"""Pydantic models for the JSON that Gemini must return. Anything that does not validate is rejected."""
from pydantic import BaseModel, Field


class Claim(BaseModel):
    claim: str = Field(max_length=400)
    quote: str | None = Field(default=None, max_length=400)  # exact text from the resume


class CandidateSummary(BaseModel):
    summary: str = Field(max_length=1200)
    strengths: list[Claim] = []
    concerns: list[Claim] = []
    missing_information: list[str] = []


class SkillGap(BaseModel):
    skill: str
    importance: str = Field(pattern="^(required|preferred)$")
    explanation: str = Field(max_length=500)
    related_quote: str | None = None  # resume text showing adjacent experience, if any
    learning_suggestion: str | None = Field(default=None, max_length=300)


class SkillGapReport(BaseModel):
    overall: str = Field(max_length=600)
    gaps: list[SkillGap] = []


class InterviewQuestion(BaseModel):
    question: str = Field(max_length=500)
    category: str = Field(pattern="^(technical|experience|project|gap|behavioural)$")
    rationale: str = Field(max_length=300)
    based_on_quote: str | None = None


class InterviewQuestionSet(BaseModel):
    questions: list[InterviewQuestion] = Field(min_length=1, max_length=12)


class RagAnswer(BaseModel):
    answer: str = Field(max_length=2500)
    cited_sources: list[str] = []  # e.g. ["S1", "S3"]
    insufficient_information: bool = False
