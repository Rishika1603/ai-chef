"""Lightweight Groq LLM client with graceful fallback.

The pipeline works fully without a key (rule-based stubs); when
GROQ_API_KEY is set, the LLM takes over the generative parts.
"""
import json
import os

try:
    from openai import OpenAI
except ImportError:  # pragma: no cover
    OpenAI = None

# Free-tier models on Groq (fast, generous rate limits).
DEFAULT_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
FALLBACK_MODEL = "llama-3.1-8b-instant"
REQUEST_TIMEOUT = 20.0  # seconds

_client = None


def get_client() -> OpenAI | None:
    """Return a cached Groq client, or None when no API key is configured."""
    global _client
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or OpenAI is None:
        return None
    if _client is None:
        # max_retries=0: the client retries twice by default, which would turn
        # 20s into about 60s. complete_json already retries with the smaller model.
        _client = OpenAI(
            base_url="https://api.groq.com/openai/v1",
            api_key=api_key,
            timeout=REQUEST_TIMEOUT,
            max_retries=0,
        )
    return _client


def complete_json(system: str, user: str, model: str | None = None) -> dict | None:
    """Ask the model for a JSON object. Returns None on any failure."""
    client = get_client()
    if client is None:
        return None
    try:
        resp = client.chat.completions.create(
            model=model or DEFAULT_MODEL,
            temperature=0.7,
            max_tokens=3000,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        text = resp.choices[0].message.content or ""
        data = json.loads(text)
        # Callers expect an object, so a list or number counts as a failure.
        if not isinstance(data, dict):
            raise ValueError("Groq answer is not a JSON object")
        # Half an emoji cannot be sent as UTF-8. This raises an error if we got one.
        json.dumps(data, ensure_ascii=False).encode("utf-8")
        return data
    except Exception:
        # Try the smaller model once, then give up (caller falls back).
        if model != FALLBACK_MODEL:
            return complete_json(system, user, model=FALLBACK_MODEL)
        return None


def active_model() -> str | None:
    """Name of the model currently in use, or None when rule-based."""
    return DEFAULT_MODEL if get_client() is not None else None
