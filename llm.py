from __future__ import annotations

import os
from typing import Any

from openai import OpenAI

import db

DEFAULT_MODEL = "gpt-4o-mini"
ENV_KEY = "OPENAI_API_KEY"
TIMEOUT_SEC = 25


def get_api_key() -> str:
    key = os.getenv(ENV_KEY, "").strip()
    if key:
        return key
    key = db.get_setting("openai_api_key", "").strip()
    if key:
        os.environ[ENV_KEY] = key
    return key


def has_api_key() -> bool:
    return bool(get_api_key())


def llm_enabled() -> bool:
    if not has_api_key():
        return False
    return db.get_setting("use_llm", "true") == "true"


def get_client() -> OpenAI:
    key = get_api_key()
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not set.")
    return OpenAI(api_key=key, timeout=TIMEOUT_SEC)


def complete_text(prompt: str, model: str | None = None, temperature: float = 0.3) -> str:
    if not llm_enabled():
        return ""
    try:
        client = get_client()
    except RuntimeError:
        return ""
    model = model or db.get_setting("openai_model", DEFAULT_MODEL)
    try:
        response: Any = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
        )
        return (response.choices[0].message.content or "").strip()
    except Exception:
        return ""


def complete_json(prompt: str, model: str | None = None, temperature: float = 0.2) -> dict[str, Any]:
    if not llm_enabled():
        return {}
    try:
        client = get_client()
    except RuntimeError:
        return {}
    model = model or db.get_setting("openai_model", DEFAULT_MODEL)
    try:
        response: Any = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        import json

        raw = (response.choices[0].message.content or "").strip()
        return json.loads(raw) if raw else {}
    except Exception:
        return {}
