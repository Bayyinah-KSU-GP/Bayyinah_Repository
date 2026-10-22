"""Missing important categories (PBI-07) and the hand-off to the extraction modules."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "backend"))

import findings  # noqa: E402
from extraction.pay.code.schema import GENERAL  # noqa: E402


def test_missing_categories():
    units = [{"categories": ["PAY", "END"]}, {"categories": ["OTHER"]}, {"categories": None}]
    assert [m["category"] for m in findings.missing_categories(units)] == ["SCOPE", "TIME"]


def test_placeholder_key_is_not_configured(monkeypatch):
    for bad in ["", "KEY_HERE", "مفتاح"]:
        monkeypatch.setenv("OPENAI_API_KEY", bad)
        assert not findings.extraction_configured()


class _Client:
    """Fake generative AI client: records the prompt and returns an empty PAY answer."""
    def __init__(self):
        self.chat, self.completions, self.prompts = self, self, []

    def create(self, **kw):
        self.prompts.append(kw["messages"][1]["content"])
        ans = {}
        for k, q, t, o in GENERAL:
            v = None if t == "رقم" else ([] if k == "late_effects" else (o[-1] if o else ""))
            ans[k] = {"value": v, "evidence": "", "clause": ""}
        ans["installments"], ans["other_terms"] = [], []
        msg = type("M", (), {"content": json.dumps(ans, ensure_ascii=False)})
        return type("R", (), {"choices": [type("C", (), {"message": msg})]})


def test_only_predicted_pay_units_reach_pay_extraction():
    units = [
        {"unit_id": "C007.1", "text": "يدفع العميل 5000 ريال عند التسليم.", "categories": ["PAY"]},
        {"unit_id": "C008.1", "text": "يلتزم الطرفان بالسرية.", "categories": ["CONF"]},
        {"unit_id": "C009.1", "text": "بند بدون تصنيف", "categories": None},
    ]
    client = _Client()
    results = findings.run_extraction("X", units, client=client)
    assert results["PAY"]["error"] is None and results["PAY"]["risks"]
    assert "[C007.1]" in client.prompts[0] and "C008.1" not in client.prompts[0]


def _risk(rid, found):
    return {"risk_id": rid, "name": rid, "kind": "تنبيه", "found": found}


def test_covered_risk_is_hidden_only_when_the_covering_risk_is_found():
    def analysis(pay_found):
        return [{"category": "PAY", "risks": [_risk("PAY-R3", pay_found)]},
                {"category": "CLIENT", "risks": [_risk("CLIENT-R2", True), _risk("CLIENT-R1", True)]}]
    shown = findings.hide_covered(analysis(pay_found=True))
    assert [r["risk_id"] for r in shown[1]["risks"]] == ["CLIENT-R1"]
    assert shown[1]["covered"] == [{"risk_id": "CLIENT-R2", "name": "CLIENT-R2", "covered_by": ["PAY-R3"]}]
    shown = findings.hide_covered(analysis(pay_found=False))
    assert [r["risk_id"] for r in shown[1]["risks"]] == ["CLIENT-R2", "CLIENT-R1"] and "covered" not in shown[1]


def test_end_notice_period_is_a_warning():
    from extraction.end.code import risks
    assert risks.RISKS["R2"][2] == "تنبيه"


def test_covered_ids_exist_in_the_modules():
    """The ids in COVERED_BY are the ones the extraction modules really produce."""
    from extraction.client.code import risks as client_risks
    from extraction.pay.code import risks as pay_risks
    produced = {v[0] for v in client_risks.RISKS.values()} | {v[0] for v in pay_risks.RISKS.values()}
    for covered, by in findings.COVERED_BY.items():
        assert covered in produced and set(by) <= produced
