# Matching method and evaluation

## Components (each scaled to 0..1)

| Component | Method | Notes |
|---|---|---|
| Keyword | `0.7 × required coverage + 0.3 × preferred coverage`, using the skill taxonomy with aliases | If only one list exists it decides alone. If the job lists no skills the score is 0. |
| TF-IDF | Cosine similarity of TF-IDF vectors (1-2 grams, English stop words, sublinear tf) | Fitted on the job text plus all resumes in the same run. |
| Semantic | Cosine similarity between the job embedding and resume chunk embeddings (`all-MiniLM-L6-v2`), mean of the top 3 chunks | Skipped, with weights redistributed, if the model is unavailable. |
| Experience | `min(candidate years / required years, 1)`; no requirement gives 1 | Years are estimated from "N years" statements or merged date ranges. |

**Calibration.** Raw cosine similarities rarely approach 1, so TF-IDF is rescaled linearly from [0, 0.45] to [0, 1] and semantic from [0.15, 0.65] to [0, 1] (values clipped). These constants are **heuristics chosen by the author**, not fitted values. They affect only how the components are blended; they do not change the ranking of a single method.

**Fairness.** Scoring uses skills, experience years and the *sanitized* resume text. Names, emails, phone numbers, URLs, address-like lines and lines labelled gender, age, date of birth, marital status, nationality, religion and similar are removed first. The sanitizer is best-effort and not a guarantee.

**Reproducibility.** Every stored result keeps the weights used, the per-component contributions and a method version.

## Metrics (`app/ml/evaluation.py`)

* Precision@K: share of the top K that are relevant. Recall@K: share of all relevant candidates found in the top K.
* nDCG@K: graded relevance (2 strong, 1 partial, 0 none) rewarding good candidates near the top. MRR: 1 / rank of the first relevant candidate.
* "Relevant" means grade ≥ 1.

## Demo dataset and results

`backend/eval/dataset.json`: **synthetic**, written by the project author: 14 short resumes × 3 jobs (42 labels). It includes deliberate hard cases: a keyword-stuffed resume with no experience, and a strong NLP resume that avoids the exact taxonomy words.

Result from running `python -m eval.run_eval` in the build environment (K = 3; the semantic model could not be loaded there, so semantic and the full hybrid with semantic were **not measured**):

| method | precision@3 | recall@3 | nDCG@3 | MRR |
|---|---|---|---|---|
| keyword | 0.667 | 0.500 | 0.709 | 0.833 |
| tf-idf | 0.778 | 0.611 | 0.843 | 1.000 |
| hybrid (semantic weight redistributed) | 0.778 | 0.611 | 0.832 | 1.000 |

**How to read this honestly:** with 3 queries and 14 documents, one swapped pair moves these numbers a lot, and the dataset was written by the same person who designed the methods. These figures show the evaluation pipeline works and illustrate where keyword matching struggles; they are **not evidence of real-world accuracy**. Run `python -m eval.run_eval` on your machine to include the semantic and full hybrid rows, and replace the demo data with anonymised, independently labelled real data before drawing conclusions.
