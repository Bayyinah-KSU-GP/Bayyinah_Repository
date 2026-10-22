"""اختبارات الدفع — ما تحتاج مفتاح ولا اتصال.

1. محرك الأخطار على الإجابات المرجعية يطلع نفس الأخطار المتوقعة (expected_risks) لكل الـ33 وحدة.
2. الـ schema والبرومت ينبنون بدون أخطاء، وكل الحقول موجودة.
3. الواجهة الموحدة extract() تشتغل من أولها لآخرها مع نموذج وهمي.
4. حماية الدليل: دليل مو موجود في النص ← «يحتاج مراجعة».
"""
import json
from pathlib import Path

from extraction.common.evidence import found
from extraction.pay.code import extract as pay_extract
from extraction.pay.code.risks import INSTALLMENT_DEPENDENT, RISKS, evaluate
from extraction.pay.code.schema import GENERAL, SCHEMA, SYSTEM

GOLD = json.loads((Path(__file__).parents[1] / "extraction/pay/code/gold/pay_v2_gold.json").read_text(encoding="utf-8"))


def test_rules_reproduce_gold_expected_risks():
    for uid, g in GOLD.items():
        ex = g.get("exclude", {})
        fired = evaluate(g)
        got = {c for c, f in fired.items() if f and not ("inst" in ex and c in INSTALLMENT_DEPENDENT)}
        assert got == set(g["expected_risks"]), uid


def test_schema_and_prompt():
    keys = set(SCHEMA["properties"])
    assert {k for k, *_ in GENERAL} | {"installments", "other_terms"} == keys
    assert "لا تكتب رقم أي حساب بنكي" in SYSTEM


class _FakeClient:
    """نموذج وهمي يرجع جواب ثابت بشكل الـ schema."""
    def __init__(self, payload):
        self.payload = payload
        self.chat = self
        self.completions = self

    def create(self, **kw):
        msg = type("M", (), {"content": json.dumps(self.payload, ensure_ascii=False)})
        return type("R", (), {"choices": [type("C", (), {"message": msg})]})


def _empty_answer(evidence="", inst=None):
    ans = {}
    for k, q, t, o in GENERAL:
        v = None if t == "رقم" else ([] if k == "late_effects" else (o[-1] if o else ""))
        ans[k] = {"value": v, "evidence": evidence, "clause": ""}
    ans["installments"] = inst or []
    ans["other_terms"] = []
    return ans


def test_extract_end_to_end_with_fake_model():
    ans = _empty_answer()
    ans["total_status"]["value"] = "فاضي أو أصفار"
    ans["total_status"]["evidence"] = "مبلغ وقدره ( ) ريال"
    contract = {"contract_id": "X", "clauses": [{"id": "X-001", "text": "يدفع العميل مبلغ وقدره ( ) ريال."}]}
    r = pay_extract.extract(contract, client=_FakeClient(ans))
    assert r["error"] is None and len(r["risks"]) == len(RISKS)
    by_id = {x["risk_id"]: x for x in r["risks"]}
    assert by_id["PAY-R4"]["status"] == "موجود"
    assert by_id["PAY-R1"]["status"] == "موجود"  # ما فيه دفعات


def test_evidence_gate_marks_review():
    ans = _empty_answer()
    ans["total_status"]["value"] = "فاضي أو أصفار"
    ans["total_status"]["evidence"] = "عبارة غير موجودة في النص"
    contract = {"contract_id": "X", "clauses": [{"id": "X-001", "text": "يدفع العميل المبلغ."}]}
    r = pay_extract.extract(contract, client=_FakeClient(ans))
    assert {x["risk_id"]: x for x in r["risks"]}["PAY-R4"]["status"] == "يحتاج مراجعة"


def test_found_normalizes_arabic():
    assert found("الدفعة الأولى", "تُدفع الدفعة الاولى عند التوقيع")
    assert not found("", "أي نص")


def test_found_accepts_evidence_from_two_clauses():
    """S02 في تجربة v2: النموذج نسخ بندين ورا بعض في دليل واحد — كل جزء موجود، فالدليل مقبول."""
    text = "[S02-001] قيمة العقد 25,000 ريال.\n\n[S02-002] يُستحق المبلغ بعد تحصيل العميل."
    assert found("قيمة العقد 25,000 ريال.\nيُستحق المبلغ بعد تحصيل العميل.", text)
    assert not found("قيمة العقد 25,000 ريال.\nعبارة مخترعة ما هي في العقد.", text)
    assert not found("1-\n2-", text)


def test_postprocess_fills_single_lump_sum_installment():
    from extraction.pay.code.postprocess import postprocess
    ans = _empty_answer(inst=[{"clause": "S17-002", "evidence": "", "amount": None, "percent": None,
                               "triggers": ["بعد التسليم أو إنجاز مرحلة"], "trigger_text": "", "days": 10}])
    ans["pricing_basis"]["value"] = "مبلغ مقطوع"
    ans["total_amount"]["value"] = 15000
    out = postprocess(ans)
    assert out["installments"][0]["amount"] == 15000
    assert ans["installments"][0]["amount"] is None  # الأصل ما يتغير
    ans["pricing_basis"]["value"] = "بالزيارة أو الوحدة"  # المعدل مو إجمالي ← ما يتعبّى
    assert postprocess(ans)["installments"][0]["amount"] is None
