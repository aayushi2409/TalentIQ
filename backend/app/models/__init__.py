"""Importing every model here ensures SQLAlchemy and Alembic see all tables."""
from app.models.activity_log import ActivityLog
from app.models.application import Application
from app.models.candidate import Candidate
from app.models.candidate_skill import CandidateSkill
from app.models.interview import Interview
from app.models.job import Job
from app.models.match_result import MatchResult
from app.models.resume import Resume
from app.models.resume_chunk import ResumeChunk
from app.models.user import User

__all__ = ["ActivityLog", "Application", "Candidate", "CandidateSkill", "Interview",
           "Job", "MatchResult", "Resume", "ResumeChunk", "User"]
