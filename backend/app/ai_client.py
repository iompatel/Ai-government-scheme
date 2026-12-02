"""Small, bounded Gemini REST client used by every optional AI path.

The rules engine never imports this module. AI failures are therefore isolated to
fact extraction and catalogue wording, where callers can safely use deterministic
fallbacks.
"""

import json
import re
from urllib.parse import quote

import requests

from .config import (
    GEMINI_API_KEY,
    GEMINI_CONNECT_TIMEOUT_S,
    GEMINI_MODEL,
    GEMINI_READ_TIMEOUT_S,
)


class GeminiError(RuntimeError):
    """A safe, key-free description of a Gemini request failure."""


def _generate(prompt: str, *, json_mode: bool, max_output_tokens: int) -> str:
    if not GEMINI_API_KEY:
        raise GeminiError("Gemini is not configured")

    model = quote(GEMINI_MODEL, safe="-._")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    generation_config = {
        "temperature": 0.1,
        "maxOutputTokens": max_output_tokens,
    }
    if json_mode:
        generation_config["responseMimeType"] = "application/json"

    try:
        # The key is sent in a header instead of the URL so HTTP exceptions and
        # access logs cannot accidentally expose it.
        response = requests.post(
            url,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": GEMINI_API_KEY,
            },
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": generation_config,
            },
            timeout=(GEMINI_CONNECT_TIMEOUT_S, GEMINI_READ_TIMEOUT_S),
        )
    except requests.Timeout as exc:
        raise GeminiError("Gemini timed out") from exc
    except requests.RequestException as exc:
        raise GeminiError("Gemini could not be reached") from exc

    if not response.ok:
        raise GeminiError(f"Gemini returned HTTP {response.status_code}")

    try:
        data = response.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise GeminiError("Gemini returned an invalid response") from exc
    if not text:
        raise GeminiError("Gemini returned an empty response")
    return text


def generate_text(prompt: str, *, max_output_tokens: int = 500) -> str:
    """Generate a short plain-text response within configured time bounds."""
    raw = _generate(prompt, json_mode=False, max_output_tokens=max_output_tokens)
    raw = re.sub(r"^```[a-zA-Z]*\s*", "", raw)
    return re.sub(r"\s*```$", "", raw).strip()


def generate_json(prompt: str, *, max_output_tokens: int = 500) -> dict:
    """Generate and decode one JSON object, rejecting every other shape."""
    raw = _generate(prompt, json_mode=True, max_output_tokens=max_output_tokens)
    raw = re.sub(r"^```json\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\s*```$", "", raw).strip()
    try:
        value = json.loads(raw)
    except (TypeError, json.JSONDecodeError) as exc:
        raise GeminiError("Gemini returned invalid JSON") from exc
    if not isinstance(value, dict):
        raise GeminiError("Gemini JSON was not an object")
    return value
