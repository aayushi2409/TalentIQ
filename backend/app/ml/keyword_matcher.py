"""Baseline method 1: keyword (skill) coverage.

Score = 0.7 * (required skills found / required skills)
      + 0.3 * (preferred skills found / preferred skills)
If a job has only one of the two lists, that list alone decides the score.
"""
from dataclasses import dataclass, field

REQUIRED_SHARE = 0.7


@dataclass
class KeywordResult:
    score: float
    matched_required: list[str] = field(default_factory=list)
    missing_required: list[str] = field(default_factory=list)
    matched_preferred: list[str] = field(default_factory=list)
    missing_preferred: list[str] = field(default_factory=list)


def keyword_score(candidate_skills: set[str], required: list[str], preferred: list[str]) -> KeywordResult:
    have = {s.lower() for s in candidate_skills}
    req = [s.lower() for s in required]
    pref = [s.lower() for s in preferred]
    m_req = [s for s in req if s in have]
    m_pref = [s for s in pref if s in have]
    req_cov = len(m_req) / len(req) if req else None
    pref_cov = len(m_pref) / len(pref) if pref else None
    if req_cov is not None and pref_cov is not None:
        score = REQUIRED_SHARE * req_cov + (1 - REQUIRED_SHARE) * pref_cov
    elif req_cov is not None:
        score = req_cov
    elif pref_cov is not None:
        score = pref_cov
    else:
        score = 0.0  # the job lists no skills, so nothing can be matched
    return KeywordResult(
        score=round(score, 4),
        matched_required=m_req,
        missing_required=[s for s in req if s not in have],
        matched_preferred=m_pref,
        missing_preferred=[s for s in pref if s not in have],
    )
