"""Extract required skills, preferred skills, experience and responsibilities from a job description."""
import re

from app.parsing.skill_extractor import extract_skills

PREFERRED_HEADING = re.compile(r"preferred|nice to have|good to have|bonus|desirable|plus points?|added advantage", re.I)
RESP_HEADING = re.compile(r"responsibilit|what you(?:'|’)?ll do|duties|key tasks|your role|the role", re.I)
REQ_HEADING = re.compile(r"requirements?|qualifications?|must[- ]have|required|what you(?:'|’)?ll bring|skills|about you", re.I)
PREFERRED_INLINE = re.compile(r"nice to have|preferred|bonus|is a plus|are a plus|a plus|good to have|desirable|added advantage", re.I)
EXP_RE = re.compile(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:-|to)?\s*(?:\d+\s*)?(?:years?|yrs?)", re.I)


def _is_heading(line: str) -> bool:
    return len(line) <= 60 and not re.search(r"[.;]\s*$", line) and len(line.split()) <= 8


def extract_job_requirements(text: str) -> dict:
    required: list[str] = []
    preferred: list[str] = []
    responsibilities: list[str] = []
    mode = "required"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        clean = line.strip("-•*▪● \t")
        skills = [s["name"] for s in extract_skills(clean)]
        if not skills and _is_heading(clean):  # a line that names skills is content, not a heading
            if PREFERRED_HEADING.search(clean):
                mode = "preferred"; continue
            if RESP_HEADING.search(clean):
                mode = "responsibilities"; continue
            if REQ_HEADING.search(clean):
                mode = "required"; continue
        if mode == "responsibilities" and len(clean) > 15:
            responsibilities.append(clean[:300])
        target = preferred if (mode == "preferred" or PREFERRED_INLINE.search(clean)) else required
        for s in skills:
            if s not in target:
                target.append(s)
    preferred = [s for s in preferred if s not in required]  # a skill cannot be both
    years = []
    for line in text.splitlines():
        if "experience" in line.lower():
            years += [float(m.group(1)) for m in EXP_RE.finditer(line) if float(m.group(1)) <= 40]
    return {
        "required_skills": required,
        "preferred_skills": preferred,
        "min_experience_years": min(years) if years else 0.0,
        "responsibilities": responsibilities[:12],
    }
