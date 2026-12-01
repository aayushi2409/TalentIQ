"""Thin, safe wrapper around the Gemini REST API (called from the backend only).

* The API key comes from the environment and is sent in a header, never put in URLs or logs.
* Timeouts and retries (rate limit / temporary server errors) are handled here.
* Output must be JSON that validates against a Pydantic model; one repair retry is attempted.
* Errors are turned into short, user-safe messages (GeminiError.user_message).
"""
import json
import re
import time
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings

T = TypeVar("T", bound=BaseModel)
API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class GeminiError(Exception):
    def __init__(self, user_message: str, status_code: int = 502):
        super().__init__(user_message)
        self.user_message = user_message
        self.status_code = status_code


class GeminiNotConfigured(GeminiError):
    def __init__(self):
        super().__init__("Gemini is not configured. Set GEMINI_API_KEY in the backend .env file.", 503)


def _call(system: str, prompt: str, max_attempts: int = 3) -> str:
    s = get_settings()
    if not s.gemini_api_key:
        raise GeminiNotConfigured()
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json", "maxOutputTokens": 2048},
    }
    headers = {"x-goog-api-key": s.gemini_api_key, "Content-Type": "application/json"}
    for attempt in range(1, max_attempts + 1):
        try:
            resp = httpx.post(API_URL.format(model=s.gemini_model), headers=headers, json=body,
                              timeout=s.gemini_timeout_seconds)
        except httpx.TimeoutException:
            if attempt == max_attempts:
                raise GeminiError("Gemini took too long to respond. Please try again.", 504)
            time.sleep(1.5 * attempt)
            continue
        except httpx.HTTPError:
            raise GeminiError("Could not reach the Gemini service.", 502)
        if resp.status_code in (429, 500, 502, 503, 504) and attempt < max_attempts:
            time.sleep(1.5 * attempt)
            continue
        if resp.status_code == 429:
            raise GeminiError("Gemini rate limit reached. Please wait a minute and retry.", 429)
        if resp.status_code in (401, 403):
            raise GeminiError("Gemini rejected the API key. Check GEMINI_API_KEY.", 502)
        if resp.status_code >= 400:
            raise GeminiError(f"Gemini returned an error (HTTP {resp.status_code}).", 502)
        return _extract_text(resp.json())
    raise GeminiError("Gemini request failed.", 502)


def _extract_text(data: dict) -> str:
    if data.get("promptFeedback", {}).get("blockReason"):
        raise GeminiError("Gemini blocked this request for safety reasons.", 422)
    candidates = data.get("candidates") or []
    if not candidates:
        raise GeminiError("Gemini returned no answer.", 502)
    cand = candidates[0]
    if cand.get("finishReason") in ("SAFETY", "RECITATION", "PROHIBITED_CONTENT"):
        raise GeminiError("Gemini withheld the answer for safety reasons.", 422)
    parts = cand.get("content", {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts).strip()
    if not text:
        raise GeminiError("Gemini returned an empty answer.", 502)
    return text


def _parse(text: str, model_cls: type[T]) -> T:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    return model_cls.model_validate(json.loads(cleaned))


def generate_json(system: str, prompt: str, model_cls: type[T]) -> T:
    """Call Gemini and return a validated model instance, or raise GeminiError."""
    text = _call(system, prompt)
    try:
        return _parse(text, model_cls)
    except (json.JSONDecodeError, ValidationError):
        repair = prompt + "\n\nYour previous reply was not valid for the required JSON shape. Reply again with ONLY the JSON object."
        text = _call(system, repair)
        try:
            return _parse(text, model_cls)
        except (json.JSONDecodeError, ValidationError):
            raise GeminiError("The AI returned an answer in an unexpected format. Please try again.", 502)
