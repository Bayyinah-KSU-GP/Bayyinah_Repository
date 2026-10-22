"""الاتصال بالنموذج التوليدي — مشترك لكل الفئات.

- المفتاح يُقرأ من متغير البيئة OPENAI_API_KEY فقط. لا تكتبي أي مفتاح في الكود أو في ملف يُرفع.
- الجواب دائمًا JSON صارم حسب schema الفئة (structured outputs).
- إعادة المحاولة 3 مرات، ودرجة الحرارة 0 إذا النموذج يقبلها.
"""
from __future__ import annotations

import json
import os
import time
from typing import Any

DEFAULT_MODEL = os.environ.get("BAYYINAH_LLM_MODEL", "gpt-6.1-sol")
_NO_TEMPERATURE: set[str] = set()


def get_client(timeout: float = 240):
    """ينشئ عميل OpenAI من متغير البيئة. يرفع خطأ واضح إذا المفتاح غير موجود.
    إذا مكتبة openai غير مثبتة (مثلاً ما تنثبت على الجهاز) يستخدم اتصال REST مباشر بنفس الشكل."""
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
    """بديل بسيط لمكتبة openai: نفس الاستدعاء client.chat.completions.create(**kw) عبر REST."""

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
        if r.status_code >= 400:                       # نص الخطأ يوصل لـ call_json (مثل رفض temperature)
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
    """يرسل طلبًا واحدًا ويرجع الجواب كقاموس، أو None إذا فشلت كل المحاولات.
    schema=None: كائن JSON بدون schema صارم (مثل دفاتر الفئات اللي كتبت كذا، DISP)."""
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
                except Exception as e:  # بعض النماذج ما تقبل temperature
                    if "temperature" not in str(e):
                        raise
                    _NO_TEMPERATURE.add(model)
                    r = client.chat.completions.create(**kw)
            return json.loads(r.choices[0].message.content)
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠ خطأ (محاولة {attempt + 1} من {retries}): {type(e).__name__} — {str(e)[:200]}")
            time.sleep(3 * (attempt + 1))
    return None
