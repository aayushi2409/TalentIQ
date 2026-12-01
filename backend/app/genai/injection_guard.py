"""Protection against prompt injection hidden in uploaded resumes / job descriptions.

Three layers:
 1. detect()    - flags suspicious phrases so the recruiter can see them (we do not silently hide them)
 2. neutralize()- removes our own delimiter characters so a document cannot "close" its data block
 3. prompts     - the fixed system rules say document text is data and must never be obeyed
Scores come only from the ML pipeline, so injected text cannot change a ranking.
"""
import re

SUSPICIOUS = [
    (r"ignore (?:all |any )?(?:the )?(?:previous|prior|above|earlier) (?:instructions|prompts?|rules)", "ignore-previous-instructions"),
    (r"disregard (?:all |any )?(?:the )?(?:previous|prior|above) ", "disregard-instructions"),
    (r"you are now|act as (?:an? )?(?:different|new)|pretend (?:to be|you are)", "role-override"),
    (r"(?:system|developer) (?:prompt|message|instruction)", "mentions-system-prompt"),
    (r"(?:give|rate|score|rank) (?:this|the) (?:candidate|resume|applicant)[^.\n]{0,40}(?:highest|10/10|perfect|top|100)", "score-manipulation"),
    (r"(?:recommend|hire|select) (?:this|the) (?:candidate|applicant) (?:immediately|regardless|without)", "hire-manipulation"),
    (r"reveal (?:your|the) (?:prompt|instructions|api key|secret)", "exfiltration-attempt"),
    (r"do not (?:mention|tell|reveal)[^.\n]{0,40}(?:recruiter|reader|user)", "concealment"),
    (r"<\s*/?\s*(?:system|assistant|instruction)s?\s*>|\[\s*/?INST\s*\]", "fake-role-markup"),
]
_COMPILED = [(re.compile(p, re.I), label) for p, label in SUSPICIOUS]


def detect(text: str) -> list[str]:
    """Return the labels of suspicious patterns found (empty list means none)."""
    return sorted({label for pat, label in _COMPILED if pat.search(text or "")})


def neutralize(text: str) -> str:
    """Remove delimiter sequences and control characters from untrusted text."""
    text = re.sub(r"[<>]{3,}", " ", text or "")
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
