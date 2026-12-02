# TalentIQ: AI-assisted recruitment intelligence
🚀 Live Demo

Live Website: https://talentiq-inky.vercel.app

Backend API Documentation: https://talentiq-1-sb9w.onrender.com/docs

## ⚡ Deployment Note

The backend is hosted on Render's free tier. Due to automatic inactivity-based suspension, the first API request after a period of inactivity may take some time while the service starts.
Subsequent requests should be faster once the backend is active.

TalentIQ is an AI-powered recruitment intelligence SaaS platform that helps recruiters manage candidates, job openings, resumes, and candidate-job matching.

A web app for HR recruiters: create jobs, bulk-upload resumes, get **explainable** candidate-to-job match scores, use Gemini for evidence-grounded summaries and interview questions, ask a RAG assistant questions about your candidates, and manage the hiring pipeline.

**Principles:** scores come from deterministic ML you can inspect; generative AI only writes advisory text; recruiters make every hiring decision; protected attributes never enter ranking.

## Quick start

Requirements: Python 3.11+, Node 18+, Docker (for PostgreSQL).

```bash
# 1. Database
docker compose up -d

# 2. Backend
cd backend
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                      # then edit JWT_SECRET (and GEMINI_API_KEY if you have one)
python -m scripts.init_db                                 # creates all tables
uvicorn app.main:app --reload                             # http://localhost:8000/docs

# 3. Frontend (new terminal)
cd frontend
npm install
cp .env.example .env
npm run dev                                               # http://localhost:5173
```

Open http://localhost:5173 and register. **The first account becomes the admin**; later accounts are recruiters.

Notes
* The first run that needs embeddings downloads the `all-MiniLM-L6-v2` model (about 90 MB) from Hugging Face. Without internet, matching still works: the semantic part is skipped, its weight is redistributed, and the UI says so.
* Without `GEMINI_API_KEY`, everything works except AI summaries, skill-gap text, interview questions and written assistant answers. The assistant falls back to showing the retrieved resume passages.
* For versioned migrations instead of `init_db`: `alembic revision --autogenerate -m "initial" && alembic upgrade head`.

## Using it

1. **Jobs → New job.** Paste or upload a job description. Click *Extract skills* to review required/preferred skills and experience, edit them, save.
2. **Upload resumes** (PDF/DOCX, 5 MB each, up to 50 at once). Pick a job to apply them to it. Progress is shown; when processing ends and a job is selected, matching runs automatically.
3. **Job page → ranking.** Click *Why?* on a row to see matched/missing skills, resume evidence and how the score is built. *Weights* lets you change the scoring formula.
4. **Candidate page.** Review parsed data, set the stage, add them to other jobs, and use *AI assistance* for a summary, skill gaps or interview questions.
5. **Pipeline.** Drag cards between Received, Under Review, Interview, Selected, Rejected, On Hold.
6. **AI assistant.** Ask questions such as "Who has FastAPI experience?". Answers cite the resume passages used.
7. **Analytics.** Funnel, score distribution, top skills, weekly applications.

## How scoring works

```
final = 100 × ( w_keyword·keyword + w_tfidf·tfidf + w_semantic·semantic + w_experience·experience )
defaults:  0.40 keyword · 0.15 tf-idf · 0.35 semantic · 0.10 experience      (must sum to 1; per-job overridable)
```
Details, calibration constants, and evaluation are in [docs/ML_EVALUATION.md](docs/ML_EVALUATION.md).

## Project layout

```
backend/app
  api/routes/   HTTP layer only (auth, jobs, candidates, resumes, applications, assistant, analytics, health)
  schemas/      Pydantic request/response models
  models/       SQLAlchemy tables
  services/     business logic (matching, resume processing, deletion, GenAI, RAG, analytics)
  parsing/      file validation, PDF/DOCX text, skill extraction, structured extraction, sanitizer
  ml/           keyword, TF-IDF, semantic matchers, scorer, ranking metrics
  genai/        Gemini client, prompts, output schemas, injection guard, grounding, RAG (chunker, FAISS)
backend/eval    labelled demo dataset + evaluation runner
backend/tests   pytest suite
frontend/src    React app (pages, components, API client, auth context)
docs/           ML evaluation, security notes
```

## Testing

```bash
cd backend
pytest                                    # unit tests: ML, parsing, sanitizer, grounding, injection guard, JWT, Gemini client (mocked), schema
TEST_DATABASE_URL=postgresql+psycopg2://talentiq:talentiq@localhost:5432/talentiq_test pytest tests/test_api_flow.py   # API tests (create the db first: createdb talentiq_test)
python -m eval.run_eval                   # compare ranking methods on the demo dataset
```

## Known limitations (read before demoing)

* Skill extraction uses a 107-skill taxonomy. Skills outside it are not detected; extend `backend/app/data/skills_taxonomy.json`.
* Resume parsing is rule-based and works best on conventional layouts with headings. Scanned (image) PDFs are rejected because OCR is not included.
* The sanitizer is best-effort. Protected attributes can still appear in free text in ways it does not recognise.
* The evaluation dataset is small and synthetic; see the ML document before quoting any numbers.
* Background processing uses FastAPI `BackgroundTasks`; tasks in flight are lost if the server restarts (the resume then stays "processing"; re-upload it).
* Passwords are bcrypt-hashed and sessions are JWTs in `localStorage`; for production add HTTPS, rate limiting, refresh tokens or httpOnly cookies, and virus scanning for uploads.
