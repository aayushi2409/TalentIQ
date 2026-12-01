"""Compare keyword, TF-IDF, semantic and hybrid ranking on the labelled demo dataset.

Run from the backend folder:   python -m eval.run_eval
Results are printed and saved to eval/results.json. The semantic columns are skipped
(and reported as unavailable) when sentence-transformers cannot be loaded.
"""
import json
from pathlib import Path

from app.ml.evaluation import evaluate_ranking, mean_metrics
from app.ml.keyword_matcher import keyword_score
from app.ml.scorer import calibrate, combine, experience_score
from app.ml.tfidf_matcher import tfidf_similarities
from app.parsing.extractor import estimate_experience_years
from app.parsing.skill_extractor import extract_skills

HERE = Path(__file__).parent
K = 3


def rank(scores: dict[str, float]) -> list[str]:
    return [rid for rid, _ in sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))]


def main() -> None:
    data = json.loads((HERE / "dataset.json").read_text())
    rids = list(data["resumes"])
    texts = [data["resumes"][r] for r in rids]
    skills = {r: {s["name"] for s in extract_skills(data["resumes"][r])} for r in rids}
    years = {r: estimate_experience_years(data["resumes"][r]) for r in rids}

    semantic_ok = True
    try:
        from app.ml.semantic_matcher import embed, pooled_similarity
        resume_vecs = {r: embed(data["resumes"][r].split("\n")) for r in rids}
    except Exception as exc:  # EmbeddingUnavailable or missing package
        semantic_ok = False
        print(f"[note] semantic method skipped: {exc}\n")

    per_method: dict[str, list[dict]] = {m: [] for m in ["keyword", "tfidf", "semantic", "hybrid"]}
    for jid, job in data["jobs"].items():
        grades = data["grades"][jid]
        tf = dict(zip(rids, tfidf_similarities(job["description"], texts)))
        kw = {r: keyword_score(skills[r], job["required"], job["preferred"]).score for r in rids}
        sem = None
        if semantic_ok:
            jv = embed([job["description"]])[0]
            sem = {r: pooled_similarity(jv, resume_vecs[r]) for r in rids}
        hybrid = {r: combine(kw[r], tf[r], sem[r] if sem else None,
                             experience_score(years[r], job["min_years"])).final for r in rids}
        rankings = {"keyword": rank(kw), "tfidf": rank(tf), "hybrid": rank(hybrid)}
        if sem:
            rankings["semantic"] = rank(sem)
        for m, ranked in rankings.items():
            per_method[m].append(evaluate_ranking(ranked, grades, K))

    results = {m: mean_metrics(v) for m, v in per_method.items() if v}
    print(f"Mean over {len(data['jobs'])} jobs, K={K}  ({len(rids)} resumes, SYNTHETIC data)")
    cols = list(next(iter(results.values())))
    print(f"{'method':10s}" + "".join(f"{c:>14s}" for c in cols))
    for m, vals in results.items():
        print(f"{m:10s}" + "".join(f"{vals[c]:14.3f}" for c in cols))
    (HERE / "results.json").write_text(json.dumps({"k": K, "semantic_available": semantic_ok, "results": results}, indent=1))


if __name__ == "__main__":
    main()
