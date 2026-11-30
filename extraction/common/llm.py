"""Generative AI client shared by every category.

- The key is read only from the OPENAI_API_KEY environment variable; no key is ever written in code or data.
- The answer is strict JSON: the category's schema (structured outputs), or a JSON object when there is none.
- Each request is tried up to three times, with temperature 0 when the model accepts it.
"""
from __future__ import annotations

import json
import os
import time
from typing import Any

DEFAULT_MODEL = os.environ.get("BAYYINAH_LLM_MODEL", "gpt-6.1-sol")
_NO_TEMPERATURE: set[str] = set()


def get_client(timeout: float = 240):
    """An OpenAI client from the environment; a clear error when the key is missing.
    Without the openai package, a minimal REST client with the same call is used."""
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Set it as an environment variable or in app/backend/.env "
            "(see app/backend/.env.example)."
        )
    try:
        from openai import OpenAI
    except ImportError:
        return _RestClient(key, timeout)
    return OpenAI(api_key=key, timeout=timeout, max_retries=0)


class _RestClient:
    """Minimal replacement for the openai package: client.chat.completions.create(**kw) over REST."""

    def __init__(self, key: str, timeout: float):
        self.key, self.timeout = key, timeout
        self.base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        self.chat = self
        self.completions = self

    def create(self, **kw):
        import requests
        from types import SimpleNamespace
        r = requests.post(f"{self.base_url}/chat/completions", json=kw, timeout=self.timeout,
                          headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"})
        if r.status_code >= 400:                       # the message reaches call_json (e.g. temperature refused)
            raise RuntimeError(f"OpenAI API {r.status_code}: {r.text[:500]}")
        content = r.json()["choices"][0]["message"]["content"]
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


def call_json(
    system: str,
    user: str,
    schema: dict | None,
    schema_name: str,
    model: str = DEFAULT_MODEL,
    client: Any = None,
    retries: int = 3,
) -> dict | None:
    """Sends one request and returns the answer as a dict, or None when every attempt failed.
    schema=None asks for a JSON object without a strict schema (as in the DISP, COPY and LIAB requests)."""
    client = client or get_client()
    fmt = ({"type": "json_object"} if schema is None else
           {"type": "json_schema", "json_schema": {"name": schema_name, "strict": True, "schema": schema}})
    kw = dict(
        model=model,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format=fmt,
    )
    for attempt in range(retries):
        try:
            if model in _NO_TEMPERATURE:
                r = client.chat.completions.create(**kw)
            else:
                try:
                    r = client.chat.completions.create(temperature=0, **kw)
                except Exception as e:  # some models do not accept temperature
                    if "temperature" not in str(e):
                        raise
                    _NO_TEMPERATURE.add(model)
                    r = client.chat.completions.create(**kw)
            return json.loads(r.choices[0].message.content)
        except Exception as e:  # any failure of one attempt is retried
            print(f"  request failed (attempt {attempt + 1} of {retries}): {type(e).__name__}: {str(e)[:200]}")
            time.sleep(3 * (attempt + 1))
    return None
