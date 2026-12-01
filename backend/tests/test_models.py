"""Needs SQLAlchemy installed. Checks the schema matches the design (no database required)."""
import app.models  # noqa: F401
from app.db.base import Base

EXPECTED = {"users", "jobs", "candidates", "resumes", "candidate_skills", "applications",
            "match_results", "interviews", "activity_logs", "resume_chunks"}


def test_all_tables_exist():
    assert EXPECTED <= set(Base.metadata.tables)


def test_candidate_can_apply_to_many_jobs_once_each():
    table = Base.metadata.tables["applications"]
    uniques = [{c.name for c in con.columns} for con in table.constraints if con.__class__.__name__ == "UniqueConstraint"]
    assert {"candidate_id", "job_id"} in uniques


def test_deleting_candidate_cascades():
    for name in ("resumes", "candidate_skills", "applications", "resume_chunks"):
        fk = next(iter(Base.metadata.tables[name].c.candidate_id.foreign_keys))
        assert fk.ondelete == "CASCADE"
