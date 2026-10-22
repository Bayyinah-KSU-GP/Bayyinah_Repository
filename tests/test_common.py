"""اختبارات الأدوات المشتركة وقالب الفئات والسجل — بدون مفتاح ولا اتصال."""
import json

import pytest

from extraction.common.evidence import found, norm
from extraction.common.risk_types import ABSENT, PRESENT, REVIEW, risk
from extraction.common.units import clauses_text, from_legacy_unit


def test_clauses_text_and_legacy():
    c = from_legacy_unit({"unit": "D01", "clauses": [["D01-001", "أ"], ["D01-002", "ب"]]})
    assert c["contract_id"] == "D01"
    assert clauses_text(c) == "[D01-001] أ\n\n[D01-002] ب"


def test_norm():
    assert norm("إِلـــى") == norm("الي")
    assert norm("مدة،  ثلاثون") == "مده ثلاثون"


def test_risk_statuses():
    assert risk("X-R1", "س", "خطر", False)["status"] == ABSENT
    assert risk("X-R1", "س", "خطر", True)["status"] == PRESENT
    r = risk("X-R1", "س", "خطر", True, evidence_ok=False, clauses=["", "D01-002"], evidence="ع")
    assert r["status"] == REVIEW and r["clauses"] == ["D01-002"]


def test_missing_key_gives_clear_error(monkeypatch):
    pytest.importorskip("openai")
    from extraction.common.llm import get_client
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        get_client()


class _Fake:
    def __init__(self, payload):
        self.payload, self.chat, self.completions = payload, self, self

    def create(self, **kw):
        msg = type("M", (), {"content": json.dumps(self.payload, ensure_ascii=False)})
        return type("R", (), {"choices": [type("C", (), {"message": msg})]})


def test_template_runs():
    from extraction._python_template.extract import extract
    ans = {"example_status": {"value": "لا", "evidence": "بدون مدة", "clause": "X-001"},
           "example_days": {"value": None, "evidence": "", "clause": ""}}
    r = extract({"contract_id": "X", "clauses": [{"id": "X-001", "text": "ينفذ العمل بدون مدة."}]}, client=_Fake(ans))
    assert r["risks"][0]["status"] == PRESENT and r["error"] is None


def test_registry_groups_multilabel():
    from extraction.registry import group_by_category
    g = group_by_category("D01", [{"id": "1", "text": "أ", "labels": ["PAY", "TIME"]},
                                  {"id": "2", "text": "ب", "labels": []}])
    assert set(g) == {"PAY", "TIME"} and g["PAY"]["clauses"][0]["id"] == "1"



def test_rest_client_fallback(monkeypatch):
    """Without the openai package, llm.get_client returns a REST client with the same call shape."""
    import builtins
    import json as _json
    from extraction.common import llm

    real_import = builtins.__import__
    monkeypatch.setattr(builtins, "__import__",
                        lambda name, *a, **k: (_ for _ in ()).throw(ImportError()) if name == "openai" else real_import(name, *a, **k))
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    sent = {}

    class _Resp:
        status_code = 200
        def json(self):
            return {"choices": [{"message": {"content": _json.dumps({"ok": True})}}]}

    import requests
    monkeypatch.setattr(requests, "post", lambda url, **kw: sent.update(url=url, **kw) or _Resp())
    client = llm.get_client()
    assert isinstance(client, llm._RestClient)
    out = llm.call_json("s", "u", {"type": "object"}, "x", model="m", client=client)
    assert out == {"ok": True}
    assert sent["url"].endswith("/chat/completions") and sent["headers"]["Authorization"] == "Bearer sk-test"
    assert sent["json"]["model"] == "m" and sent["json"]["temperature"] == 0
