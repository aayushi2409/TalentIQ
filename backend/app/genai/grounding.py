"""Checks that quotes returned by the model really occur in the source text."""
import re


def _norm(s: str) -> str:
    s = s.lower().replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"[^a-z0-9+#.]+", " ", s).strip()


def quote_is_grounded(quote: str | None, source_text: str, min_chars: int = 8) -> bool:
    if not quote:
        return False
    q = _norm(quote)
    return len(q) >= min_chars and q in _norm(source_text)


def filter_grounded(claims: list, source_text: str, require_quote: bool = True) -> tuple[list, int]:
    """Keep claims whose quote is verified. Returns (kept, number_removed)."""
    kept = []
    for c in claims:
        if c.quote and quote_is_grounded(c.quote, source_text):
            kept.append(c)
        elif not require_quote and not c.quote:
            kept.append(c)
    return kept, len(claims) - len(kept)
