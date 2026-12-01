"""Combines the component scores into one explainable final score.

    final = 100 * ( w_keyword*keyword + w_tfidf*tfidf + w_semantic*semantic + w_experience*experience )

Every component is first scaled to 0..1. Raw cosine similarities rarely reach 1 even for
good matches, so tfidf and semantic are linearly rescaled between a floor and a ceiling.
These constants are heuristics (see docs/ML_EVALUATION.md), not learned values.
"""
from dataclasses import dataclass, field

DEFAULT_WEIGHTS = {"keyword": 0.40, "tfidf": 0.15, "semantic": 0.35, "experience": 0.10}
CALIBRATION = {"tfidf": (0.0, 0.45), "semantic": (0.15, 0.65)}
METHOD_VERSION = "hybrid-v1"


class WeightError(ValueError):
    pass


def validate_weights(weights: dict[str, float]) -> dict[str, float]:
    if set(weights) != set(DEFAULT_WEIGHTS):
        raise WeightError(f"Weights must contain exactly: {', '.join(DEFAULT_WEIGHTS)}")
    if any(w < 0 for w in weights.values()):
        raise WeightError("Weights cannot be negative.")
    if abs(sum(weights.values()) - 1.0) > 0.01:
        raise WeightError("Weights must sum to 1.")
    return {k: float(v) for k, v in weights.items()}


def calibrate(value: float, name: str) -> float:
    lo, hi = CALIBRATION[name]
    return max(0.0, min(1.0, (value - lo) / (hi - lo)))


def experience_score(candidate_years: float, required_years: float) -> float:
    """1.0 once the requirement is met; proportional below it. No requirement -> 1.0."""
    if required_years <= 0:
        return 1.0
    return max(0.0, min(candidate_years / required_years, 1.0))


@dataclass
class ScoreBreakdown:
    keyword: float
    tfidf: float
    semantic: float | None
    experience: float
    final: float
    weights_used: dict[str, float]
    notes: list[str] = field(default_factory=list)
    contributions: dict[str, float] = field(default_factory=dict)


def combine(keyword: float, tfidf_raw: float, semantic_raw: float | None, experience: float,
            weights: dict[str, float] | None = None) -> ScoreBreakdown:
    w = validate_weights(weights or DEFAULT_WEIGHTS)
    notes: list[str] = []
    tfidf = calibrate(tfidf_raw, "tfidf")
    semantic = calibrate(semantic_raw, "semantic") if semantic_raw is not None else None
    if semantic is None:
        # Drop the semantic weight and spread it proportionally over the others.
        remaining = 1.0 - w["semantic"]
        if remaining <= 0:
            raise WeightError("Semantic weight is 1 but embeddings are unavailable.")
        w = {k: (0.0 if k == "semantic" else v / remaining) for k, v in w.items()}
        notes.append("Semantic similarity was unavailable, so its weight was redistributed to the other components.")
    parts = {"keyword": keyword, "tfidf": tfidf, "semantic": semantic or 0.0, "experience": experience}
    contributions = {k: round(100 * w[k] * parts[k], 2) for k in parts}
    return ScoreBreakdown(
        keyword=round(keyword, 4), tfidf=round(tfidf, 4),
        semantic=None if semantic is None else round(semantic, 4),
        experience=round(experience, 4), final=round(sum(contributions.values()), 2),
        weights_used={k: round(v, 4) for k, v in w.items()}, notes=notes, contributions=contributions,
    )
