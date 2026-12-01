"""Baseline method 2: TF-IDF + cosine similarity.

TF-IDF gives each word a weight: high if it is frequent in a document but rare across
documents. Cosine similarity then measures the angle between the job vector and each
resume vector (1 = same word profile, 0 = nothing shared).
The vectorizer is fitted on the job text and all resumes being compared together, so
"rare" is measured against the real candidate pool.
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def tfidf_similarities(job_text: str, resume_texts: list[str]) -> list[float]:
    if not resume_texts:
        return []
    docs = [job_text, *resume_texts]
    if not any(d.strip() for d in resume_texts) or not job_text.strip():
        return [0.0] * len(resume_texts)
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True, lowercase=True)
    try:
        matrix = vec.fit_transform(docs)
    except ValueError:  # empty vocabulary
        return [0.0] * len(resume_texts)
    sims = cosine_similarity(matrix[0], matrix[1:])[0]
    return [round(float(s), 4) for s in sims]
