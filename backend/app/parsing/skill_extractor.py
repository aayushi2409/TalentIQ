"""Skill extraction using a normalized taxonomy (canonical name + aliases).

Why regex and not a model? It is deterministic, explainable and easy to test:
a skill is "found" only if its name or an alias literally appears in the text,
and we keep the sentence it appeared in as evidence.
spaCy is used (when installed) only to split long lines into sentences.
"""
import json
import re
from functools import lru_cache
from pathlib import Path

TAXONOMY_PATH = Path(__file__).resolve().parent.parent / "data" / "skills_taxonomy.json"


@lru_cache
def load_taxonomy() -> dict[str, dict]:
    data = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    return {s["name"]: s for s in data["skills"]}


@lru_cache
def _patterns() -> list[tuple[str, re.Pattern]]:
    """One compiled regex per skill. Boundaries stop 'java' matching inside 'javascript'."""
    out = []
    for name, s in load_taxonomy().items():
        terms = sorted({name, *s.get("aliases", [])}, key=len, reverse=True)
        alt = "|".join(re.escape(t) for t in terms)
        out.append((name, re.compile(rf"(?<![A-Za-z0-9_])(?:{alt})(?![A-Za-z0-9_+#])", re.IGNORECASE)))
    return out


@lru_cache
def _sentencizer():
    try:
        import spacy
        nlp = spacy.blank("en")
        nlp.add_pipe("sentencizer")
        return nlp
    except Exception:  # spaCy not installed: fall back to a regex splitter
        return None


def split_sentences(text: str) -> list[str]:
    """Split on lines first (resumes use bullets), then split very long lines into sentences."""
    nlp = _sentencizer()
    sentences: list[str] = []
    for line in text.splitlines():
        line = line.strip(" \t-•*▪●◦")
        if not line:
            continue
        if len(line) > 220:
            if nlp is not None:
                sentences.extend(s.text.strip() for s in nlp(line).sents if s.text.strip())
            else:
                sentences.extend(s.strip() for s in re.split(r"(?<=[.!?])\s+", line) if s.strip())
        else:
            sentences.append(line)
    return sentences


def normalize_skill(term: str) -> str | None:
    """Map any alias ('JS', 'k8s') to its canonical taxonomy name, or None if unknown."""
    found = extract_skills(term)
    return found[0]["name"] if found else None


def extract_skills(text: str, with_evidence: bool = False) -> list[dict]:
    """Return [{name, category, evidence}] for every taxonomy skill found in the text."""
    if not text:
        return []
    tax = load_taxonomy()
    sentences = split_sentences(text) if with_evidence else []
    results = []
    for name, pat in _patterns():
        if not pat.search(text):
            continue
        evidence = None
        if with_evidence:
            for sent in sentences:
                if pat.search(sent):
                    evidence = sent[:300]
                    break
        results.append({"name": name, "category": tax[name].get("category"), "evidence": evidence})
    return results
