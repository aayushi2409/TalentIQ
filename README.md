# TalentIQ — AI-Powered Recruitment Intelligence Platform

<p align="center">
  <strong>Smarter Hiring. Explainable AI. Better Candidate Matching.</strong>
</p>

<p align="center">
  An AI-assisted recruitment SaaS platform that helps recruiters analyze resumes, rank candidates against job descriptions, and make more informed hiring decisions.
</p>

<p align="center">
  <a href="https://talentiq-inky.vercel.app"><strong>🚀 Live Demo</strong></a> ·
  <a href="https://talentiq-1-sb9w.onrender.com/docs"><strong>📚 API Documentation</strong></a> ·
  <a href="https://github.com/aayushi2409/TalentIQ"><strong>💻 Source Code</strong></a>
</p>

---

## Overview

**TalentIQ** is a full-stack AI-powered recruitment intelligence platform designed to simplify and improve the candidate screening process.

Recruiters can create job openings, upload multiple resumes, automatically extract candidate information, and receive explainable candidate-to-job match scores. The platform combines traditional machine learning, semantic similarity, and Generative AI to support evidence-based recruitment.

Unlike black-box AI screening systems, TalentIQ emphasizes **transparent scoring, explainable results, and human-led hiring decisions.**

## Key Features

| Feature | Description |
|---|---|
| 🔐 Authentication | Secure registration, login, password hashing, and JWT-based authentication |
| 📄 Bulk Resume Upload | Upload multiple PDF/DOCX resumes with file validation and background processing |
| 🧠 Resume Parsing | Extract candidate details, skills, education, experience, and resume text |
| 🎯 Intelligent Job Matching | Rank candidates against job descriptions using multiple ML techniques |
| 📊 Explainable Match Scores | View matched skills, missing skills, resume evidence, and scoring breakdowns |
| ✨ Generative AI | Gemini-powered candidate summaries, skill-gap analysis, and interview questions |
| 💬 RAG Assistant | Ask questions about candidates and receive answers grounded in retrieved resume passages |
| 📋 Hiring Pipeline | Manage candidates across Received, Under Review, Interview, Selected, Rejected, and On Hold |
| 📈 Recruitment Analytics | Explore hiring funnel metrics, score distributions, top skills, and weekly applications |
| ⚙️ Custom Scoring | Adjust the weights used in candidate-ranking calculations |

## How TalentIQ Works

1. **Create a job:** Add a job description and extract required and preferred skills.
2. **Upload resumes:** Upload candidate resumes in PDF or DOCX format.
3. **Parse candidate information:** Extract relevant information and skills from uploaded resumes.
4. **Calculate match scores:** Apply keyword, TF-IDF, semantic similarity, and experience-based matching.
5. **Explore rankings:** Review candidate rankings and understand why candidates match or fall short.
6. **Use AI assistance:** Generate summaries, identify skill gaps, prepare interview questions, and ask questions about candidate resumes.
7. **Manage hiring:** Track candidates through the recruitment pipeline and explore analytics.

## Machine Learning & AI Approach

TalentIQ uses a hybrid matching architecture combining deterministic machine learning with Generative AI.

### Candidate Matching Formula

The final match score is calculated using a weighted combination of four components:

```python
final_score = 100 * (
    w_keyword * keyword_score +
    w_tfidf * tfidf_score +
    w_semantic * semantic_score +
    w_experience * experience_score
)
```

**Default scoring weights:**

| Matching Component | Weight |
|---|---:|
| Keyword Matching | 40% |
| TF-IDF Similarity | 15% |
| Semantic Similarity | 35% |
| Experience Matching | 10% |

Weights are configurable per job and must sum to 1.

### Technologies Behind Matching

- **Keyword Matching:** Identifies overlap between candidate skills and job requirements.
- **TF-IDF:** Measures the importance and relevance of terms in resume and job-description text.
- **Semantic Similarity:** Uses Sentence Transformers (`all-MiniLM-L6-v2`) to capture contextual similarity.
- **Experience Matching:** Evaluates candidate experience against job requirements.
- **FAISS:** Supports vector similarity search for retrieving relevant resume chunks in the RAG workflow.

### Generative AI

Google Gemini powers advisory features such as:
- Candidate profile summaries.
- Skill-gap analysis.
- Interview question generation.
- Natural-language answers grounded in retrieved resume content.

**Design principle:** Machine learning calculates candidate match scores; Generative AI provides supporting explanations and assistance. Final hiring decisions remain with recruiters.

## Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript, Axios |
| Backend | Python, FastAPI |
| Database | PostgreSQL, SQLAlchemy |
| Database Migrations | Alembic |
| Authentication | JWT, bcrypt |
| Machine Learning | Scikit-learn, NumPy, Pandas |
| NLP & Embeddings | Sentence Transformers, TF-IDF |
| Vector Search | FAISS |
| Generative AI | Google Gemini API |
| Resume Processing | PDF/DOCX parsing |
| Deployment | Vercel, Render, Supabase |
| Testing | Pytest |

## System Architecture

```text
                 RECRUITER
                     |
                     v
          React + Vite Frontend
                  Vercel
                     |
                REST API
                     |
                     v
             FastAPI Backend
                  Render
                     |
        +------------+-------------+
        |            |             |
        v            v             v
   PostgreSQL    ML Matching    Gemini API
    Supabase     & NLP Pipeline   GenAI
        |            |
        |            v
        |        FAISS Vector
        |          Search
        |
        +------ Candidate & Job Data
```

## Project Structure

```text
TalentIQ/
│
├── backend/
│   ├── app/
│   │   ├── api/routes/       # REST API endpoints
│   │   ├── core/             # Configuration and security
│   │   ├── db/               # Database setup
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Business logic
│   │   ├── parsing/          # Resume parsing and extraction
│   │   ├── ml/               # ML matching and ranking
│   │   └── genai/            # Gemini and RAG workflows
│   │
│   ├── alembic/              # Database migrations
│   ├── eval/                 # ML evaluation dataset and runner
│   ├── tests/                # Automated tests
│   └── requirements.txt
│
├── frontend/
│   └── src/
│       ├── api/              # API client
│       ├── components/       # Reusable UI components
│       ├── pages/            # Application pages
│       └── context/          # Authentication context
│
├── docs/
│   ├── ML_EVALUATION.md
│   └── SECURITY.md
│
└── README.md
```

## Getting Started Locally

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL or Docker
- Gemini API key (optional, for Generative AI features)

### 1. Clone the Repository

```bash
git clone https://github.com/aayushi2409/TalentIQ.git
cd TalentIQ
```

### 2. Start PostgreSQL

```bash
docker compose up -d
```

### 3. Set Up the Backend

```bash
cd backend

python -m venv .venv
```

Activate the virtual environment:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

**macOS/Linux**
```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create the environment file:

```bash
copy .env.example .env
```

For Windows PowerShell, then configure your `.env` with the appropriate database URL, a strong `JWT_SECRET`, and optionally your `GEMINI_API_KEY`.

Initialize the database using the project's configured database initialization approach. For versioned migrations:

```bash
alembic upgrade head
```

Start the backend:

```bash
uvicorn app.main:app --reload
```

Backend API: `http://localhost:8000`

API documentation: `http://localhost:8000/docs`

### 4. Set Up the Frontend

Open a new terminal:

```bash
cd frontend
npm install
```

Create the frontend environment file:

```bash
copy .env.example .env
```

Set `VITE_API_URL` to:

```env
VITE_API_URL=http://localhost:8000
```

Start the frontend:

```bash
npm run dev
```

Open `http://localhost:5173` and register an account.

**Note:** The first registered account becomes the admin; subsequent accounts are recruiters.

## Testing & Evaluation

Run the backend test suite:

```bash
cd backend
pytest
```

Run the API flow tests against a dedicated test database:

```powershell
$env:TEST_DATABASE_URL="postgresql+psycopg2://talentiq:talentiq@localhost:5432/talentiq_test"
pytest tests/test_api_flow.py
```

Run the ML evaluation script:

```bash
python -m eval.run_eval
```

The evaluation dataset is synthetic and relatively small. Refer to [`docs/ML_EVALUATION.md`](docs/ML_EVALUATION.md) for methodology and evaluation details.

## Deployment

| Component | Platform |
|---|---|
| Frontend | Vercel |
| Backend API | Render |
| PostgreSQL Database | Supabase |

**Live Application:** https://talentiq-inky.vercel.app

**Backend API:** https://talentiq-1-sb9w.onrender.com/docs

### Deployment Note

The backend currently uses Render's free tier, which may suspend the service after inactivity. The first request after a period of inactivity can take longer while the backend starts. Subsequent requests should be faster once the service is awake.

## Known Limitations & Future Improvements

- Resume skill extraction currently uses a predefined 107-skill taxonomy.
- Resume parsing works best with conventional PDF/DOCX layouts; scanned PDFs are not supported because OCR is not included.
- Protected-attribute sanitization is best-effort and cannot guarantee removal of every sensitive reference in free text.
- The ML evaluation dataset is small and synthetic; results should not be treated as proof of production hiring accuracy.
- Background processing uses FastAPI `BackgroundTasks`; tasks in progress may be lost if the backend restarts.
- FAISS index and uploaded resume storage currently use local filesystem paths, which require persistent storage or an external storage solution for reliable production deployment.
- Authentication currently stores JWTs in browser `localStorage`. Production hardening could include refresh tokens, httpOnly cookies, rate limiting, and malware scanning for uploads.

### Potential Future Enhancements

- OCR support for scanned resumes.
- Persistent background job queues using Celery or Redis.
- Cloud-based resume storage.
- Expanded skill taxonomy and multilingual resume parsing.
- Larger, independently labelled evaluation datasets.
- Stronger production authentication and upload security.

## Responsible AI Principles

TalentIQ is designed around the following principles:

- Explainable and inspectable candidate matching.
- Evidence-grounded Generative AI responses.
- Human oversight for every hiring decision.
- Protected attributes excluded from ranking inputs.
- Transparency about model limitations and evaluation quality.

---

<p align="center">
  <strong>Built with Python, React, Machine Learning, and Generative AI.</strong>
  <br/>
  <sub>TalentIQ — Making recruitment more intelligent and transparent.</sub>
</p>
