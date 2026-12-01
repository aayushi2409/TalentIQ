"""Split resume text into chunks small enough for embedding models."""


def _split_long(paragraph: str, max_chars: int, overlap: int) -> list[str]:
    """Slide a window over a very long line, cutting at spaces."""
    pieces, start = [], 0
    while start < len(paragraph):
        end = min(start + max_chars, len(paragraph))
        if end < len(paragraph):
            space = paragraph.rfind(" ", start + max_chars // 2, end)
            end = space if space != -1 else end
        pieces.append(paragraph[start:end].strip())
        if end >= len(paragraph):
            break
        start = max(end - overlap, start + 1)
    return pieces


def chunk_text(text: str, max_chars: int = 600, overlap: int = 100) -> list[str]:
    """Pack consecutive lines into chunks of at most max_chars."""
    chunks: list[str] = []
    current = ""
    for line in (p.strip() for p in text.split("\n")):
        if not line:
            continue
        for piece in (_split_long(line, max_chars, overlap) if len(line) > max_chars else [line]):
            if current and len(current) + len(piece) + 1 > max_chars:
                chunks.append(current)
                current = piece
            else:
                current = f"{current}\n{piece}".strip()
    if current:
        chunks.append(current)
    return [c for c in chunks if len(c) > 15]
