"""Method 3: semantic similarity with Sentence Transformer embeddings.

Embeddings place texts with similar *meaning* near each other, so "built neural networks
for image recognition" can match "computer vision" even though no word is shared.
The model is loaded lazily the first time it is needed. If sentence-transformers or the
model files are unavailable we raise EmbeddingUnavailable, and the scorer then leaves the
semantic component out (and says so) instead of inventing a number.
"""
import threading

import numpy as np

from app.core.config import get_settings

_lock = threading.Lock()
_model = None


class EmbeddingUnavailable(RuntimeError):
    pass


def get_model():
    global _model
    with _lock:
        if _model is None:
            try:
                from sentence_transformers import SentenceTransformer

                _model = SentenceTransformer(get_settings().embedding_model)
            except Exception as exc:
                raise EmbeddingUnavailable(f"Embedding model could not be loaded: {exc}") from exc
        return _model


def embed(texts: list[str]) -> np.ndarray:
    """Return L2-normalised float32 vectors, shape (n, dim). Dot product == cosine similarity."""
    vectors = get_model().encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return np.asarray(vectors, dtype="float32")


def pooled_similarity(job_vec: np.ndarray, chunk_vecs: np.ndarray, top_n: int = 3) -> float:
    """Mean of the top-N chunk similarities. A resume matches if its best parts match."""
    if chunk_vecs.size == 0:
        return 0.0
    sims = chunk_vecs @ job_vec
    top = np.sort(sims)[::-1][:top_n]
    return float(np.clip(top.mean(), 0.0, 1.0))
