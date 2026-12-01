"""TalentIQ API entry point. Interactive docs are served at /docs (Swagger) and /redoc."""
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import analytics, applications, assistant, auth, candidates, health, jobs, resumes
from app.core.config import get_settings

logging.basicConfig(level=logging.INFO)
settings = get_settings()

app = FastAPI(
    title=settings.app_name, version=settings.app_version,
    description="AI-assisted recruitment intelligence. Scores are produced by explainable ML; "
                "generative AI only writes advisory text. Recruiters make every hiring decision.",
)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


for module in (health, auth, jobs, candidates, resumes, applications, assistant, analytics):
    app.include_router(module.router)
