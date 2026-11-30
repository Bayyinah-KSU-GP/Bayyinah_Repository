"""Display-ready category results (extraction/common/display.py) and the per-category analysis list."""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "backend"))

import findings  # noqa: E402
from extraction import registry  # noqa: E402
from extraction.common import display  # noqa: E402
from extraction.pay.code import spec as pay_spec  # noqa: E402


def _f(value, clause="", evidence=""):
    return {"value": value, "evidence": evidence, "clause": clause}


PAY_RESULT = {
    "fields": {
        "total_status": _f("فاضي أو أصفار", "C007.1"),
        "total_amount": _f(8000, "C007.1"),
        "amount_words": _f(""),
        "currency": _f("ريال سعودي", "C007.1"),
        "approval_response": _f("لا ينطبق"),
        "late_effects": _f([]),
        "installments": [
            {"clause": "C007.2", "evidence": "", "amount": None, "percent": None,
             "triggers": ["عند التوقيع أو قبل البدء"], "trigger_text": "", "days": None},
        ],
        "other_terms": [],
    },
    "risks": [
        {"risk_id": "PAY-R1B", "name": "حدث بدون مهلة", "kind": "تنبيه", "status": "موجود",
         "clauses": ["C007.2", "C007.2"], "evidence": "تستحق عند التوقيع. | تستحق عند التسليم."},
        {"risk_id": "PAY-R5", "name": "لا أثر للتأخر في الدفع", "kind": "خطر", "status": "موجود",
         "clauses": [], "evidence": ""},
        {"risk_id": "PAY-R4", "name": "المقابل غير محدد", "kind": "خطر", "status": "يحتاج مراجعة",
         "clauses": ["C007.1"], "evidence": "نص"},
        {"risk_id": "PAY-R6", "name": "خصم أو حجز بلا ضوابط", "kind": "خطر", "status": "غير موجود",
         "clauses": [], "evidence": ""},
    ],
    "error": None,
}


def test_fields_use_labels_skip_empty_and_mark_warnings():
    fields = {f["key"]: f for f in display.build(PAY_RESULT, pay_spec)["fields"]}
    assert list(fields) == ["total_status", "total_amount", "currency", "late_effects"]  # LABELS order
    assert fields["total_status"]["label"] == "حالة المبلغ الإجمالي" and fields["total_status"]["warn"]
    assert fields["total_amount"]["value"] == "8,000" and not fields["total_amount"]["warn"]
    assert fields["late_effects"]["value"] == "لم يُذكر في العقد" and fields["late_effects"]["warn"]


def test_lists_fall_back_between_keys_and_skip_empty_lists():
    lists = display.build(PAY_RESULT, pay_spec)["lists"]
    assert [l["key"] for l in lists] == ["installments"]                 # other_terms is empty
    assert lists[0]["columns"][0] == "البند"
    assert lists[0]["rows"] == [["C007.2", None, None, "عند التوقيع أو قبل البدء", None]]


def test_risks_are_deduplicated_and_split_into_quotes():
    risks = {r["risk_id"]: r for r in display.build(PAY_RESULT, pay_spec)["risks"]}
    assert risks["PAY-R1B"]["clauses"] == ["C007.2"] and len(risks["PAY-R1B"]["quotes"]) == 2
    assert risks["PAY-R5"]["found"] and risks["PAY-R5"]["quotes"] == []
    assert risks["PAY-R4"]["found"] and risks["PAY-R4"]["needs_review"]
    assert not risks["PAY-R6"]["found"]


def test_question_text_is_the_label_when_a_category_has_no_labels():
    spec = SimpleNamespace(SPEC=[("notice_days", "كم مدة الإشعار؟", "رقم", None),
                                 ("inst.x", "سؤال قائمة", "نص", None)])
    out = display.build({"fields": {"notice_days": _f(30, "C006")}, "risks": []}, spec)
    assert out["fields"][0]["label"] == "كم مدة الإشعار؟" and out["fields"][0]["value"] == "30"
    assert out["lists"] == []


def test_labels_and_lists_of_registered_categories_match_their_questions():
    for code in registry.CATEGORIES:
        spec = registry.spec_of(code)
        keys = {k for k, *_ in spec.SPEC}
        assert set(getattr(spec, "LABELS", {})) <= keys, code
        assert set(getattr(spec, "WARN", {})) <= set(getattr(spec, "LABELS", {}) or keys), code


def test_analysis_statuses_and_order(monkeypatch):
    # SCOPE plays a category without an extraction module (all categories get one eventually)
    monkeypatch.delitem(registry.CATEGORIES, "SCOPE", raising=False)
    units = [
        {"unit_id": "C002.1", "categories": ["SCOPE"]},
        {"unit_id": "C007.1", "categories": ["PAY"]},
        {"unit_id": "C007.4", "categories": ["PAY", "IP"]},
        {"unit_id": "C009.5", "categories": ["OTHER"]},
    ]
    analysis = findings.build_analysis(units, {"PAY": PAY_RESULT})
    shown = [a["category"] for a in analysis]
    assert shown[:2] == ["SCOPE", "PAY"] and "IP" in shown and "OTHER" not in shown
    by = {a["category"]: a for a in analysis}
    assert by["PAY"]["status"] == "ok" and by["PAY"]["unit_ids"] == ["C007.1", "C007.4"]
    assert by["PAY"]["fields"] and by["PAY"]["risks"] and by["PAY"]["important"]
    assert by["SCOPE"]["status"] == "pending" and by["SCOPE"]["fields"] == []

    assert findings.build_analysis(units, None)[1]["status"] == "unavailable"
    failed = {"PAY": {"fields": None, "risks": [], "error": "فشل الاتصال بالنموذج"}}
    assert findings.build_analysis(units, failed)[1]["status"] == "error"
    no_pay = {a["category"]: a["status"] for a in findings.build_analysis([{"unit_id": "C002.1", "categories": ["SCOPE"]}], {})}
    assert no_pay["SCOPE"] == "pending"
    assert all(no_pay[c] == "no_clauses" for c in registry.CATEGORIES)   # registered, no clause in the contract


def test_empty_multiselect_display_across_registered_categories():
    for code in registry.CATEGORIES:
        spec = registry.spec_of(code)
        for key, _, kind, options in spec.SPEC:
            if kind != "اختيار متعدد" or key not in display._labels(spec):
                continue
            def shown(value, evidence=""):
                return display.build_fields({key: _f(value, evidence=evidence)}, spec)[0]
            assert shown([])["value"] == "لم يُذكر في العقد", (code, key)
            assert shown([], "نص صريح ينفي الشرط")["value"] == "لا شيء"
            assert shown([options[0]])["value"] == options[0]
            assert shown([])["warn"] == ("لا شيء" in getattr(spec, "WARN", {}).get(key, ()))
