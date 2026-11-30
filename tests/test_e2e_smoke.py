"""Extraction -> analysis for all 13 categories with a fake model that answers from each request's own JSON schema.
Proves the pieces fit together (registry, categories, findings) and that the analysis has the shape the interface reads.
It does not prove accuracy: that needs the real model and real contracts."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app" / "backend"))

import findings  # noqa: E402
from extraction import registry  # noqa: E402
from extraction.common import llm  # noqa: E402

llm.time.sleep = lambda s: None


def _answer(schema):
    if not isinstance(schema, dict):
        return None
    if "enum" in schema:
        return schema["enum"][0]
    if "anyOf" in schema:
        return _answer(schema["anyOf"][0])
    t = schema.get("type")
    if isinstance(t, list):
        t = ([x for x in t if x != "null"] or ["null"])[0]
    if t == "object":
        return {k: _answer(v) for k, v in schema.get("properties", {}).items()}
    if t == "array":
        return [_answer(schema["items"])] if schema.get("items", {}).get("type") == "object" else []
    return {"string": "نص", "integer": 1, "number": 1, "boolean": True}.get(t)


class _Model:
    def __init__(self):
        self.requests = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.requests += 1
        fmt = kw["response_format"]
        content = json.dumps(_answer(fmt["json_schema"]["schema"]), ensure_ascii=False) if fmt["type"] == "json_schema" else "{}"
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


def _units():
    return [{"unit_id": f"C{i:02d}", "parent_id": None, "title": "بند", "subtitle": "", "pages": [1],
             "text": f"نص بند تجريبي لفئة {cat}", "categories": [cat]} for i, cat in enumerate(registry.CATEGORIES, 1)]


def test_all_categories_run_and_the_analysis_has_the_shape_the_interface_reads():
    model, units = _Model(), _units()
    results = findings.run_extraction("c1", units, client=model)
    analysis = findings.build_analysis(units, results, None)
    assert model.requests == len(registry.CATEGORIES)
    assert [a["category"] for a in analysis] and {a["status"] for a in analysis} == {"ok"}
    for a in analysis:
        assert {"category", "name", "important", "unit_ids", "status", "fields", "lists", "risks"} <= set(a)
        for r in a["risks"]:
            assert {"risk_id", "name", "kind", "found", "clauses", "quotes", "needs_review"} <= set(r)
            assert r["kind"] in {"خطر", "تنبيه", "فحص"}
        for f in a["fields"]:
            assert {"key", "label", "value"} <= set(f)


def test_a_failing_category_does_not_stop_the_others(monkeypatch):
    units = _units()
    real = registry.import_module

    def broken(name, *a, **k):
        mod = real(name, *a, **k)
        if name.endswith("pay.code.extract"):
            return SimpleNamespace(extract=lambda *x, **y: (_ for _ in ()).throw(RuntimeError("boom")))
        return mod

    monkeypatch.setattr(registry, "import_module", broken)
    results = findings.run_extraction("c1", units, client=_Model())
    analysis = {a["category"]: a for a in findings.build_analysis(units, results, None)}
    assert analysis["PAY"]["status"] != "ok" and analysis["END"]["status"] == "ok"
