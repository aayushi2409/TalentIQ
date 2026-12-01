import pytest

from app.ml.evaluation import evaluate_ranking, ndcg_at_k, precision_at_k, recall_at_k, reciprocal_rank
from app.ml.keyword_matcher import keyword_score
from app.ml.scorer import WeightError, combine, experience_score, validate_weights
from app.ml.tfidf_matcher import tfidf_similarities


def test_keyword_full_and_partial_coverage():
    r = keyword_score({"python", "docker"}, ["python", "docker"], ["aws"])
    assert r.score == pytest.approx(0.7)  # 100% required, 0% preferred
    r = keyword_score({"python"}, ["python", "docker"], [])
    assert r.score == 0.5 and r.missing_required == ["docker"]


def test_keyword_no_skills_listed_scores_zero():
    assert keyword_score({"python"}, [], []).score == 0.0


def test_tfidf_prefers_similar_text():
    job = "python fastapi postgresql backend developer"
    sims = tfidf_similarities(job, ["python backend developer using fastapi and postgresql", "marketing campaigns and seo"])
    assert sims[0] > sims[1]


def test_experience_score():
    assert experience_score(1, 4) == 0.25
    assert experience_score(6, 4) == 1.0
    assert experience_score(0, 0) == 1.0


def test_weights_validation():
    with pytest.raises(WeightError):
        validate_weights({"keyword": 0.5, "tfidf": 0.5, "semantic": 0.5, "experience": 0.5})
    with pytest.raises(WeightError):
        validate_weights({"keyword": 1})


def test_combine_is_bounded_and_reproducible():
    a = combine(1.0, 0.45, 0.65, 1.0)
    assert a.final == pytest.approx(100.0)
    assert combine(0, 0, 0.0, 0).final == 0
    assert combine(0.5, 0.2, 0.4, 0.5).final == combine(0.5, 0.2, 0.4, 0.5).final


def test_combine_redistributes_weight_when_semantic_missing():
    r = combine(1.0, 0.45, None, 1.0)
    assert r.semantic is None and r.final == pytest.approx(100.0)
    assert r.weights_used["semantic"] == 0 and sum(r.weights_used.values()) == pytest.approx(1.0, abs=1e-3)
    assert r.notes


def test_ranking_metrics():
    ranked = ["a", "b", "c", "d"]
    relevant = {"a", "c"}
    assert precision_at_k(ranked, relevant, 2) == 0.5
    assert recall_at_k(ranked, relevant, 3) == 1.0
    assert reciprocal_rank(["x", "a"], relevant) == 0.5
    assert ndcg_at_k(["a", "c", "b"], {"a": 2, "c": 1}, 3) == pytest.approx(1.0)
    assert ndcg_at_k(["c", "a"], {"a": 2, "c": 1}, 2) < 1.0
    m = evaluate_ranking(ranked, {"a": 2, "c": 1}, 3)
    assert set(m) == {"precision@3", "recall@3", "ndcg@3", "mrr"}
