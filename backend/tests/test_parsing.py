import io
import zipfile

import pytest

from app.parsing.extractor import estimate_experience_years, parse_resume
from app.parsing.file_validation import FileValidationError, validate_upload
from app.parsing.sanitizer import sanitize_text
from app.parsing.skill_extractor import extract_skills, normalize_skill

RESUME = """Priya Sharma
priya.sharma@example.com | +91 98765 43210
Gender: Female
Date of Birth: 01/01/1999

Summary
Backend developer with 3 years of experience.

Skills
Python, FastAPI, PostgreSQL, JS, k8s

Experience
Software Engineer, Acme (2021 - Present)
- Built REST APIs in Python using FastAPI.

Education
B.Tech in Computer Science, 2020

Projects
Resume Matcher
- Built a TF-IDF ranking tool in Python.
"""


def test_skill_aliases_and_boundaries():
    names = {s["name"] for s in extract_skills("Worked with JS, k8s and Java.")}
    assert {"javascript", "kubernetes", "java"} <= names
    assert "java" not in {s["name"] for s in extract_skills("Expert in JavaScript only")}
    assert normalize_skill("ReactJS") == "react"
    assert "c++" in {s["name"] for s in extract_skills("Wrote C++ services")}


def test_evidence_is_the_sentence_containing_the_skill():
    s = extract_skills("Intro line\nBuilt REST APIs in Python using FastAPI.", with_evidence=True)
    fastapi = next(x for x in s if x["name"] == "fastapi")
    assert "Built REST APIs" in fastapi["evidence"]


def test_parse_resume_structure():
    p = parse_resume(RESUME)
    assert p["full_name"] == "Priya Sharma" and p["email"] == "priya.sharma@example.com"
    assert p["experience_years"] == 3.0
    assert any(e["level"] == "bachelor" for e in p["education"])
    assert {"python", "fastapi", "postgresql"} <= {s["name"] for s in p["skills"]}
    assert p["projects"] and p["projects"][0]["title"] == "Resume Matcher"


def test_experience_from_date_ranges_merges_overlap():
    text = "Dev (2018 - 2020)\nFreelance (2019 - 2021)"
    assert estimate_experience_years(text) == 3.0


def test_sanitizer_removes_identifiers_and_protected_attributes():
    out = sanitize_text(RESUME, "Priya Sharma", "priya.sharma@example.com", "+91 98765 43210")
    low = out.lower()
    for forbidden in ["priya", "sharma", "@example", "98765", "gender", "female", "date of birth"]:
        assert forbidden not in low
    assert "fastapi" in low and "3 years" in low


def make_docx_bytes():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", "<w:document/>")
    return buf.getvalue()


def test_file_validation():
    assert validate_upload("cv.pdf", b"%PDF-1.7 data", 1000) == "pdf"
    assert validate_upload("cv.DOCX", make_docx_bytes(), 10_000) == "docx"
    for name, content in [("cv.exe", b"MZ"), ("cv.pdf", b"not a pdf"), ("cv.docx", b"PK\x03\x04junk"), ("cv.pdf", b"")]:
        with pytest.raises(FileValidationError):
            validate_upload(name, content, 1000)
    with pytest.raises(FileValidationError):
        validate_upload("big.pdf", b"%PDF-" + b"x" * 2000, 1000)
