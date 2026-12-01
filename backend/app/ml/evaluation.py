"""Ranking-quality metrics. All functions take a ranked list of ids (best first)."""
import math


def precision_at_k(ranked: list, relevant: set, k: int) -> float:
    """Of the top K results, what fraction is relevant?"""
    top = ranked[:k]
    return sum(1 for r in top if r in relevant) / k if k > 0 else 0.0


def recall_at_k(ranked: list, relevant: set, k: int) -> float:
    """Of all relevant items, what fraction appears in the top K?"""
    if not relevant:
        return 0.0
    return sum(1 for r in ranked[:k] if r in relevant) / len(relevant)


def reciprocal_rank(ranked: list, relevant: set) -> float:
    for i, r in enumerate(ranked, start=1):
        if r in relevant:
            return 1.0 / i
    return 0.0


def ndcg_at_k(ranked: list, grades: dict, k: int) -> float:
    """Graded relevance (0/1/2) that rewards putting the best candidates first."""
    def dcg(items):
        return sum((2 ** grades.get(r, 0) - 1) / math.log2(i + 2) for i, r in enumerate(items))
    ideal = sorted(grades, key=lambda r: grades[r], reverse=True)[:k]
    best = dcg(ideal)
    return dcg(ranked[:k]) / best if best > 0 else 0.0


def evaluate_ranking(ranked: list, grades: dict, k: int, relevant_threshold: int = 1) -> dict[str, float]:
    relevant = {r for r, g in grades.items() if g >= relevant_threshold}
    return {
        f"precision@{k}": precision_at_k(ranked, relevant, k),
        f"recall@{k}": recall_at_k(ranked, relevant, k),
        f"ndcg@{k}": ndcg_at_k(ranked, grades, k),
        "mrr": reciprocal_rank(ranked, relevant),
    }


def mean_metrics(per_query: list[dict[str, float]]) -> dict[str, float]:
    if not per_query:
        return {}
    return {key: round(sum(q[key] for q in per_query) / len(per_query), 4) for key in per_query[0]}
