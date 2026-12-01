"""Removes personal and protected information before text reaches ML scoring, embeddings or Gemini.

This is a best-effort filter, not a guarantee. It removes:
  * direct identifiers: name, email, phone, URLs, street/pin-code lines
  * protected attributes: gender, age/date of birth, marital status, nationality,
    religion, caste, parents' names, photo references
Skills, experience, education level and project/work evidence are kept.
"""
import re

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4,5}(?!\d)")
URL_RE = re.compile(r"(?:https?://|www\.)\S+|(?:linkedin|github|gitlab|twitter|facebook|instagram)\.com/\S*", re.I)

PROTECTED_LINE_RE = re.compile(
    r"^\W*(date of birth|d\.?o\.?b\.?|birth ?date|gender|sex|age|marital status|nationality|religion|caste|"
    r"father'?s? name|mother'?s? name|spouse|hobbies and photo|photo|passport|address|permanent address|"
    r"current address|residence|visa status|category)\b\s*[:\-–]",
    re.I,
)
TITLE_RE = re.compile(r"\b(?:mr|mrs|ms|miss|shri|smt)\.?\s+(?=[A-Z])")
PIN_RE = re.compile(r"\b\d{6}\b")
PRONOUN_RE = re.compile(r"\b(?:he|she|his|her|hers|him)\b", re.I)


def sanitize_text(text: str, name: str | None = None, email: str | None = None, phone: str | None = None) -> str:
    lines = []
    for line in text.splitlines():
        if PROTECTED_LINE_RE.match(line.strip()):
            continue
        if PIN_RE.search(line) and len(line) < 120:  # address-like line
            continue
        lines.append(line)
    out = "\n".join(lines)
    out = EMAIL_RE.sub(" ", out)
    out = URL_RE.sub(" ", out)
    out = PHONE_RE.sub(lambda m: " " if len(re.sub(r"\D", "", m.group())) >= 8 else m.group(), out)
    out = TITLE_RE.sub("", out)
    if name:
        for part in {name.strip(), *[p for p in name.split() if len(p) > 2]}:
            out = re.sub(re.escape(part), " ", out, flags=re.I)
    if email:
        out = out.replace(email, " ")
    if phone:
        out = out.replace(phone, " ")
    out = PRONOUN_RE.sub("they", out)
    out = re.sub(r"[ \t]+", " ", out)
    out = re.sub(r"\n\s*\n\s*\n+", "\n\n", out)
    return out.strip()
