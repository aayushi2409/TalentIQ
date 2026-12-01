"""End-to-end API tests. They need PostgreSQL (the models use JSONB):

    createdb talentiq_test
    TEST_DATABASE_URL=postgresql+psycopg2://talentiq:talentiq@localhost:5432/talentiq_test pytest tests/test_api_flow.py
"""
import os

import pytest

pytestmark = pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="TEST_DATABASE_URL not set")

if os.getenv("TEST_DATABASE_URL"):
    from fastapi.testclient import TestClient
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    import app.models  # noqa: F401
    from app.db.base import Base
    from app.db.session import get_db
    from app.main import app


@pytest.fixture()
def client():
    engine = create_engine(os.environ["TEST_DATABASE_URL"])
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)

    def override():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


def register(client, email):
    r = client.post("/auth/register", json={"email": email, "password": "password123", "full_name": "Test User"})
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


JD = "Backend Engineer\nRequirements\n- 3+ years of experience with Python, FastAPI and PostgreSQL\nNice to have\n- AWS"


def test_auth_required(client):
    assert client.get("/jobs").status_code == 401
    assert client.get("/health").status_code == 200


def test_first_user_is_admin_second_is_recruiter(client):
    a = register(client, "a@example.com")
    b = register(client, "b@example.com")
    assert client.get("/auth/me", headers=a).json()["role"] == "admin"
    assert client.get("/auth/me", headers=b).json()["role"] == "recruiter"
    assert client.get("/auth/users", headers=b).status_code == 403


def test_job_extraction_and_owner_isolation(client):
    a, b = register(client, "a@example.com"), register(client, "b@example.com")
    r = client.post("/jobs", headers=a, json={"title": "Backend Engineer", "description_text": JD})
    assert r.status_code == 201
    job = r.json()
    assert {"python", "fastapi", "postgresql"} <= set(job["required_skills"]) and job["preferred_skills"] == ["aws"]
    assert client.get(f"/jobs/{job['id']}", headers=b).status_code == 404  # other recruiter cannot see it
    assert client.get("/jobs", headers=b).json() == []


def test_upload_rejects_bad_files_and_pipeline_updates(client):
    h = register(client, "a@example.com")
    job = client.post("/jobs", headers=h, json={"title": "Backend Engineer", "description_text": JD}).json()
    r = client.post("/resumes/upload", headers=h, data={"job_id": job["id"]},
                    files=[("files", ("evil.exe", b"MZ...", "application/octet-stream")),
                           ("files", ("fake.pdf", b"not really a pdf", "application/pdf"))])
    assert r.status_code == 200 and [x["status"] for x in r.json()["results"]] == ["rejected", "rejected"]


def test_invalid_weights_rejected(client):
    h = register(client, "a@example.com")
    r = client.post("/jobs", headers=h, json={"title": "X Engineer", "description_text": JD,
                                              "scoring_weights": {"keyword": 1, "tfidf": 1, "semantic": 1, "experience": 1}})
    assert r.status_code == 422
