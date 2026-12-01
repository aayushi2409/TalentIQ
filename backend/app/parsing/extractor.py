
"""Turns raw resume text into structured candidate information (rule-based, explainable)."""

import re
from datetime import date

from app.parsing.sanitizer import EMAIL_RE, PHONE_RE
from app.parsing.skill_extractor import extract_skills


SECTION_HEADINGS = {
    "education": r"education|academic|qualifications?",
    "experience": r"(?:work |professional )?experience|employment|work history|internships?",
    "projects": r"projects?|academic projects|personal projects",
    "skills": r"(?:technical )?skills|technologies|tech stack|core competencies",
    "summary": r"summary|objective|profile|about me",
    "other": r"certifications?|achievements?|awards?|publications?|interests|hobbies|references|languages",
}

DEGREE_RE = re.compile(
    r"\b(ph\.?d|doctorate|m\.?\s?tech|m\.?\s?e\b|m\.?\s?sc|m\.?\s?c\.?a|mba|master(?:'s)?|b\.?\s?tech|b\.?\s?e\b|"
    r"b\.?\s?sc|b\.?\s?c\.?a|bachelor(?:'s)?|diploma|b\.?\s?com|12th|hsc|10th|ssc)\b",
    re.I,
)

DEGREE_LEVEL = [
    ("doctorate", r"ph\.?d|doctorate"),
    ("master", r"m\.?\s?tech|m\.?\s?e\b|m\.?\s?sc|m\.?\s?c\.?a|mba|master"),
    ("bachelor", r"b\.?\s?tech|b\.?\s?e\b|b\.?\s?sc|b\.?\s?c\.?a|bachelor|b\.?\s?com"),
    ("diploma", r"diploma"),
    ("school", r"12th|hsc|10th|ssc"),
]

EXP_STATED_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s+"
    r"(?:of\s+)?(?:\w+\s+){0,3}?experience",
    re.I,
)

RANGE_RE = re.compile(
    r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+)?"
    r"((?:19|20)\d{2})\s*(?:-|–|—|to)\s*"
    r"(?:(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+)?"
    r"((?:19|20)\d{2})|(present|current|now|ongoing))",
    re.I,
)


def split_sections(text: str) -> dict[str, list[str]]:
    """Group lines under the most recent recognised heading."""
    sections: dict[str, list[str]] = {"header": []}
    current = "header"

    for line in text.splitlines():
        stripped = line.strip().strip(":").strip()

        if not stripped:
            continue

        matched = None

        if len(stripped) <= 40:
            for key, pattern in SECTION_HEADINGS.items():
                if re.fullmatch(pattern, stripped, re.I):
                    matched = key
                    break

        if matched:
            current = matched
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(stripped)

    return sections


def guess_name(header_lines: list[str]) -> str | None:
    for line in header_lines[:5]:
        if EMAIL_RE.search(line) or re.search(r"\d", line):
            continue

        words = line.split()

        if 1 < len(words) <= 4 and all(
            re.fullmatch(r"[A-Za-z.'-]+", word) for word in words
        ):
            return line.strip().title() if line.isupper() else line.strip()

    return None


def estimate_experience_years(
    text: str,
    today: date | None = None,
    stated_text: str | None = None,
) -> float:
    """
    Estimate professional experience.

    Priority:
    1. Explicit experience statements in summary/experience sections.
    2. Employment date ranges from the Experience section.

    Education and project dates must not count.
    """

    source_for_stated = stated_text if stated_text is not None else text

    # First check explicitly stated professional experience.
    stated = [
        float(match.group(1))
        for match in EXP_STATED_RE.finditer(source_for_stated or "")
    ]

    if stated:
        return min(max(stated), 40.0)

    # If no stated experience exists, calculate from employment dates.
    if not text or not text.strip():
        return 0.0

    today = today or date.today()
    spans = []

    for match in RANGE_RE.finditer(text):
        start = int(match.group(1))
        end = today.year if match.group(3) else int(match.group(2))

        if 1970 <= start <= end <= today.year + 1:
            spans.append((start, end))

    if not spans:
        return 0.0

    spans.sort()

    # Merge overlapping employment periods to avoid double counting.
    total = 0
    current_start, current_end = spans[0]

    for start, end in spans[1:]:
        if start <= current_end:
            current_end = max(current_end, end)
        else:
            total += current_end - current_start
            current_start, current_end = start, end

    total += current_end - current_start

    return float(min(total, 40))


def parse_education(lines: list[str], full_text: str) -> list[dict]:
    items, seen = [], set()
    source = lines or full_text.splitlines()

    for line in source:
        if DEGREE_RE.search(line) and line not in seen:
            seen.add(line)

            level = next(
                (
                    level
                    for level, pattern in DEGREE_LEVEL
                    if re.search(pattern, line, re.I)
                ),
                "other",
            )

            items.append({"level": level, "text": line[:200]})

    return items[:6]


def parse_projects(lines: list[str]) -> list[dict]:
    """Treat a short line followed by detail lines as one project."""
    projects, current = [], None

    for line in lines:
        is_bullet = bool(re.match(r"^[-•*▪●◦]", line))

        if not is_bullet and len(line) < 90 and (
            current is None or current["details"]
        ):
            current = {"title": line.strip(), "details": []}
            projects.append(current)

        elif current is not None:
            current["details"].append(
                line.lstrip("-•*▪●◦ ").strip()
            )

        else:
            projects.append({"title": line[:80], "details": []})

    return [
        {
            "title": project["title"],
            "description": " ".join(project["details"])[:500],
        }
        for project in projects[:10]
    ]


def parse_resume(raw_text: str) -> dict:
    """Main entry point. Returns identifiers and structured resume data."""

    sections = split_sections(raw_text)

    email = EMAIL_RE.search(raw_text)

    phone = None

    for match in PHONE_RE.finditer(raw_text[:600]):
        if len(re.sub(r"\D", "", match.group())) >= 10:
            phone = match.group().strip()
            break

    skills = extract_skills(raw_text, with_evidence=True)

    exp_lines = sections.get("experience", [])
    summary_lines = sections.get("summary", [])

    # Explicit experience statements can appear in either section.
    stated_experience_text = "\n".join(summary_lines + exp_lines)

    experience_years = estimate_experience_years(
        text="\n".join(exp_lines),
        stated_text=stated_experience_text,
    )

    return {
        "full_name": guess_name(sections.get("header", [])),
        "email": email.group() if email else None,
        "phone": phone,
        "skills": skills,
        "education": parse_education(
            sections.get("education", []),
            raw_text,
        ),
        "experience_years": experience_years,
        "projects": parse_projects(sections.get("projects", [])),
        "work_history": [
            {"text": line[:300]}
            for line in exp_lines[:15]
        ],
    }
