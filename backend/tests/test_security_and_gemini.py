"""Needs bcrypt, PyJWT, httpx and pydantic installed (see requirements.txt)."""
import pytest

from app.core import security
from app.genai import gemini_client
from app.genai.gemini_client import GeminiError, GeminiNotConfigured
from app.genai.output_schemas import CandidateSummary


def test_password_hashing_roundtrip():
    h = security.hash_password("correct horse battery")
    assert h != "correct horse battery"
    assert security.verify_password("correct horse battery", h)
    assert not security.verify_password("wrong", h)


def test_jwt_roundtrip_and_tamper():
    token = security.create_access_token(7, "recruiter")
    assert security.decode_access_token(token)["sub"] == "7"
    assert security.decode_access_token(token + "x") is None


def test_gemini_not_configured(monkeypatch):
    class S: gemini_api_key = None
    monkeypatch.setattr(gemini_client, "get_settings", lambda: S())
    with pytest.raises(GeminiNotConfigured):
        gemini_client.generate_json("sys", "prompt", CandidateSummary)


def test_gemini_valid_and_repair_and_invalid(monkeypatch):
    replies = iter(['```json\n{"summary": "ok"}\n```'])
    monkeypatch.setattr(gemini_client, "_call", lambda s, p, *a: next(replies))
    assert gemini_client.generate_json("s", "p", CandidateSummary).summary == "ok"

    replies = iter(["not json", '{"summary": "fixed"}'])  # first reply invalid, repair succeeds
    monkeypatch.setattr(gemini_client, "_call", lambda s, p, *a: next(replies))
    assert gemini_client.generate_json("s", "p", CandidateSummary).summary == "fixed"

    monkeypatch.setattr(gemini_client, "_call", lambda s, p, *a: "still not json")
    with pytest.raises(GeminiError):
        gemini_client.generate_json("s", "p", CandidateSummary)


def test_gemini_blocked_response():
    with pytest.raises(GeminiError):
        gemini_client._extract_text({"promptFeedback": {"blockReason": "SAFETY"}})
