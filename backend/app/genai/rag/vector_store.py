"""FAISS vector store. Vector ids are resume_chunks.id, so hits map straight back to the database.

IndexFlatIP on L2-normalised vectors = exact cosine-similarity search (fine for thousands of chunks).
The index is saved to disk after every change and loaded on first use.
"""
import os
import threading

import numpy as np

from app.core.config import get_settings

_lock = threading.Lock()
_index = None


def _new_index(dim: int):
    import faiss
    return faiss.IndexIDMap2(faiss.IndexFlatIP(dim))


def _load(dim: int):
    global _index
    import faiss
    if _index is None:
        path = get_settings().faiss_path
        _index = faiss.read_index(path) if os.path.exists(path) else _new_index(dim)
    return _index


def _save() -> None:
    import faiss
    path = get_settings().faiss_path
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    faiss.write_index(_index, path)


def add(ids: list[int], vectors: np.ndarray) -> None:
    if len(ids) == 0:
        return
    with _lock:
        idx = _load(vectors.shape[1])
        idx.remove_ids(np.asarray(ids, dtype="int64"))  # makes add idempotent
        idx.add_with_ids(vectors, np.asarray(ids, dtype="int64"))
        _save()


def remove(ids: list[int]) -> None:
    if not ids:
        return
    with _lock:
        path = get_settings().faiss_path
        if _index is None and not os.path.exists(path):
            return
        idx = _load(384)
        idx.remove_ids(np.asarray(ids, dtype="int64"))
        _save()


def search(vector: np.ndarray, k: int) -> list[tuple[int, float]]:
    with _lock:
        path = get_settings().faiss_path
        if _index is None and not os.path.exists(path):
            return []
        idx = _load(vector.shape[0])
        if idx.ntotal == 0:
            return []
        scores, ids = idx.search(vector.reshape(1, -1).astype("float32"), min(k, idx.ntotal))
    return [(int(i), float(s)) for i, s in zip(ids[0], scores[0]) if i != -1]


def reset() -> None:
    global _index
    with _lock:
        _index = None
        path = get_settings().faiss_path
        if os.path.exists(path):
            os.remove(path)
