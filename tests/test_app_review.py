"""PBI-06: vague-expression matching and the list of clauses that need a closer look."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "backend"))

from review import clauses, vague  # noqa: E402


def _texts(text):
    return [m["text"] for m in vague.find(text)]


def test_reviewed_list():
    assert _texts("يزوّد العميل المطور بالمحتوى في الوقت المناسب.") == ["في الوقت المناسب"]
    assert _texts("ويترتب على التأخّر غير المبرّر غرامة.") == ["غير المبرّر"]       # added from the review
    assert _texts("لا يحق لأي طرف إنهاء العقد بإرادته المنفردة.") == []            # removed: clear, not vague
    assert _texts("وهي على سبيل المثال لا الحصر اسمه ومهنته.") == []               # removed: open-scope group


def test_flag(monkeypatch):
    monkeypatch.delenv("BAYYINAH_REVIEW_UNCLEAR", raising=False)
    assert not clauses.enabled()
    monkeypatch.setenv("BAYYINAH_REVIEW_UNCLEAR", "on")
    assert clauses.enabled()


def test_build_lists_unclear_and_concerning_clauses_in_contract_order():
    units = [
        {"unit_id": "C001.1", "title": "الدفع", "text": "يدفع العميل بعد اعتماد العمل."},
        {"unit_id": "C002.1", "title": "التزامات", "text": "يزوّد العميل المطور بالمحتوى في الوقت المناسب."},
        {"unit_id": "C003.1", "title": "عام", "text": "يحرر العقد من نسختين."},
    ]
    analysis = [{"category": "PAY", "name": "الدفع", "status": "ok", "risks": [
        {"risk_id": "PAY-R3", "name": "موافقة العميل بدون مدة رد", "kind": "خطر", "found": True, "clauses": ["C001.1"]},
        {"risk_id": "PAY-R8", "name": "شمول الضريبة غير واضح", "kind": "خطر", "found": False, "clauses": []}]}]
    out = clauses.build(units, analysis)
    assert [c["unit_id"] for c in out["clauses"]] == ["C001.1", "C002.1"]
    pay, client = out["clauses"]
    assert [r["risk_id"] for r in pay["concerning"]] == ["PAY-R3"] and pay["unclear"] == []
    m = client["unclear"][0]
    assert client["text"][m["start"]:m["end"]] == "في الوقت المناسب" and m["question"]
