"""Aggregate statistics for the dashboard. All queries are limited to the current user's data."""
from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Application, Candidate, CandidateSkill, Job, MatchResult, User
from app.models.enums import ApplicationStage


def overview(db: Session, user: User) -> dict:
    apps = db.query(Application).join(Job).filter(Job.owner_id == user.id).all()
    stage_counts = Counter(a.stage for a in apps)
    funnel = [{"stage": s.value, "count": stage_counts.get(s, 0)} for s in ApplicationStage]

    scores_rows = db.query(MatchResult.application_id, MatchResult.final_score) \
        .join(Application).join(Job).filter(Job.owner_id == user.id).all()
    score_by_app = {aid: sc for aid, sc in scores_rows}
    buckets = [{"range": f"{lo}-{lo + 20}", "count": 0} for lo in range(0, 100, 20)]
    for sc in score_by_app.values():
        buckets[min(int(sc // 20), 4)]["count"] += 1

    per_job = []
    for job in db.query(Job).filter(Job.owner_id == user.id).order_by(Job.created_at.desc()).all():
        job_scores = [score_by_app[a.id] for a in job.applications if a.id in score_by_app]
        per_job.append({"job_id": job.id, "title": job.title, "status": job.status.value, "applicants": len(job.applications),
                        "avg_score": round(sum(job_scores) / len(job_scores), 1) if job_scores else None})

    top_skills = db.query(CandidateSkill.skill_name, func.count(CandidateSkill.id).label("n")) \
        .join(Candidate).filter(Candidate.owner_id == user.id) \
        .group_by(CandidateSkill.skill_name).order_by(func.count(CandidateSkill.id).desc()).limit(10).all()

    now = datetime.now(timezone.utc)
    weeks = []
    for i in range(7, -1, -1):
        start = (now - timedelta(weeks=i + 1)); end = (now - timedelta(weeks=i))
        weeks.append({"week": end.strftime("%d %b"),
                      "count": sum(1 for a in apps if a.created_at and start <= a.created_at < end)})

    return {
        "totals": {"jobs": db.query(Job).filter(Job.owner_id == user.id).count(),
                   "open_jobs": db.query(Job).filter(Job.owner_id == user.id, Job.status == "open").count(),
                   "candidates": db.query(Candidate).filter(Candidate.owner_id == user.id).count(),
                   "applications": len(apps), "scored": len(score_by_app),
                   "selected": stage_counts.get(ApplicationStage.selected, 0)},
        "funnel": funnel, "score_distribution": buckets, "jobs": per_job,
        "top_skills": [{"skill": s, "count": n} for s, n in top_skills], "applications_per_week": weeks,
    }
