"""Regression checks for the analysis fixes: payment period, template values, party roles."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "backend"))

from extraction.pay.code import risks as pay_risks
from extraction.pay.code.postprocess import postprocess
from extraction.pre.code import checks
from extraction.pre.code import extract as pre
from extraction.pre.code import spec as pre_spec
from postprocess import find_placeholders

PAY_TEXT = "تسوّى المستحقات خلال (10) أيام عمل بعد اكتمال الدراسات وتسليمها."


def _inst(triggers, days=None):
    return {"triggers": triggers, "days": days, "amount": None, "percent": None, "clause": "C1", "evidence": PAY_TEXT}


def _out(inst):
    return {"installments": inst}


def test_stated_payment_period_withdraws_missing_due_date():
    out = _out([_inst([pay_risks.GEN_T])])
    assert pay_risks._payment_deadline_stated(out, PAY_TEXT)
    # the same wording with no period in days still counts as a missing due date
    vague = _out([{**_inst([pay_risks.GEN_T]), "evidence": "تسوّى المستحقات في حينه"}])
    assert not pay_risks._payment_deadline_stated(vague, "تسوّى المستحقات في حينه")


def test_missing_due_date_with_no_installments_checks_the_text():
    assert pay_risks._payment_deadline_stated(_out([]), PAY_TEXT)
    assert not pay_risks._payment_deadline_stated(_out([]), "يدفع العميل مبلغ الاتفاق.")


def test_template_total_is_an_empty_total_not_a_price():
    out = {"total_status": {"value": "محدد بمبلغ", "evidence": ""},
           "total_amount": {"value": None, "evidence": "إجمالي (000,000) ريال"}}
    assert postprocess(out)["total_status"]["value"] == "فاضي أو أصفار"
    real = {"total_status": {"value": "محدد بمبلغ", "evidence": ""},
            "total_amount": {"value": "18,000", "evidence": "إجمالي 18,000 ريال"}}
    assert postprocess(real)["total_status"]["value"] == "محدد بمبلغ"


def test_placeholders_in_arabic_digits_and_partial_dates():
    assert find_placeholders("قيمة ٠٠٠,٠٠٠ ريال")
    assert find_placeholders("بتاريخ 2021/00/00")
    assert find_placeholders("بتاريخ ٢٠٢١/٠٠/١٥")
    assert find_placeholders("بتاريخ 2021/05/00")
    assert not find_placeholders("قيمة 100,000 ريال وبتاريخ 2026/11/22")


def _fields(first, second):
    rec = lambda v: {"value": v, "status": "found", "evidence": ""}
    return {"first_party_role": rec(first), "second_party_role": rec(second)}


def _provider(value):
    return checks.record(value, "found", "ev", "semantic_verified_evidence")


def test_provider_that_contradicts_roles_is_left_for_review():
    notes = []
    result = pre.reconcile_provider(_fields("العميل", "مقدم الخدمة"), _provider(pre_spec.FIRST), notes)
    assert result["value"] == pre_spec.UNCLEAR and result["status"] == "needs_review" and notes


def test_provider_that_agrees_with_roles_is_kept():
    notes = []
    kept = _provider(pre_spec.SECOND)
    assert pre.reconcile_provider(_fields("العميل", "مقدم الخدمة"), kept, notes) is kept and not notes
    unclear_roles = _provider(pre_spec.FIRST)
    assert pre.reconcile_provider(_fields("طرف", "طرف"), unclear_roles, notes) is unclear_roles


# ---- reading related clauses together, absent vs unclear, linking blanks, yes/no display
import findings  # noqa: E402
from extraction.common import display  # noqa: E402


def _r05():
    return {"risk_id": "SCOPE-R05", "name": "عبارة مفتوحة", "kind": "خطر", "found": True, "needs_review": False,
            "status": "موجود", "clauses": ["C001.8"], "quotes": ["ويشمل ذلك أي أعمال أخرى يطلبها العميل"]}


def _scope(units):
    entry = {"category": "SCOPE", "risks": [_r05()]}
    findings.apply_contract_context([entry], units)
    return entry["risks"][0]


def test_expansion_is_read_with_the_written_agreement_clause_of_the_same_parent():
    units = [
        {"unit_id": "C001.8", "parent_id": "C001", "text": "ويشمل ذلك أي أعمال أخرى يطلبها العميل."},
        {"unit_id": "C001.9", "parent_id": "C001", "text": "يتم الاتفاق على أي أمور جديدة بالمراسلات الرسمية بين الطرفين."},
    ]
    risk = _scope(units)
    assert risk["needs_review"] and risk["context_clause"] == "C001.9" and "المراسلات الرسمية" in risk["context_quote"]


def test_unrelated_mutual_wording_elsewhere_does_not_downgrade_the_expansion_risk():
    units = [
        {"unit_id": "C001.8", "parent_id": "C001", "text": "ويشمل ذلك أي أعمال أخرى يطلبها العميل."},
        {"unit_id": "C007.1", "parent_id": "C007", "text": "يجوز إنهاء العقد بموافقة الطرفين بإشعار كتابي."},
    ]
    risk = _scope(units)
    assert not risk["needs_review"] and "context_clause" not in risk


def _entry(code, rid, name):
    return {"category": code, "risks": [{"risk_id": rid, "name": name, "kind": "خطر", "found": True,
                                         "needs_review": False, "status": "موجود", "clauses": [], "quotes": []}]}


def test_vague_acceptance_is_named_differently_from_missing_acceptance():
    units = [{"unit_id": "C2", "text": "يُعتمد العمل بعد مراجعته من العميل."}]
    vague = _entry("SCOPE", "SCOPE-R02", "غياب تعريف «الانتهاء/القبول»")
    findings.mark_basis(vague, {"fields": {"acceptance": {"value": "بعبارة عامة", "evidence": "يُعتمد العمل بعد مراجعته", "clause": "C2"}}}, units)
    risk = vague["risks"][0]
    assert risk["basis"] == "unclear" and "غير واضح" in risk["name"] and risk["quotes"] == ["يُعتمد العمل بعد مراجعته"]
    missing = _entry("SCOPE", "SCOPE-R02", "غياب تعريف «الانتهاء/القبول»")
    findings.mark_basis(missing, {"fields": {"acceptance": {"value": "غير مذكور", "evidence": "", "clause": ""}}}, units)
    assert missing["risks"][0]["basis"] == "absent" and missing["risks"][0]["name"].startswith("غياب")


def test_a_quote_not_found_in_the_contract_is_not_attached():
    entry = _entry("TIME", "TIME-R01", "موعد الإنجاز غير محدد")
    units = [{"unit_id": "C3", "text": "يسلم العمل في وقت مناسب."}]
    findings.mark_basis(entry, {"fields": {"delivery": {"value": "بعبارة عامة", "evidence": "عبارة غير موجودة إطلاقًا", "clause": "C3"}}}, units)
    assert entry["risks"][0]["basis"] == "unclear" and entry["risks"][0]["quotes"] == []


def test_review_reason_and_basis_explanation():
    entry = _entry("PAY", "PAY-R5", "لا أثر للتأخر في الدفع")
    entry["risks"][0].update(status="يحتاج مراجعة", needs_review=True, quotes=["نص"], clauses=["C4"])
    findings.explain_risks([entry])
    risk = entry["risks"][0]
    assert risk["basis"] == "clause" and "C4" in risk["why"] and "حرفيًا" in risk["review_reason"]
    absent = _entry("PAY", "PAY-R5", "x")
    findings.explain_risks([absent])
    assert absent["risks"][0]["basis"] == "absent" and "ليس اقتباسًا" in absent["risks"][0]["why"]


def test_unfilled_fields_are_linked_with_the_risks_of_their_clause():
    analysis = [{"category": "PAY", "risks": [{"risk_id": "PAY-R4", "name": "المقابل غير محدد", "found": True, "clauses": ["C5"]}]}]
    unfilled = [{"unit_id": "C5", "title": "الأتعاب", "excerpts": ["(000,000)"]}]
    findings.link_blanks(analysis, unfilled)
    assert analysis[0]["risks"][0]["related_blanks"] == ["C5"]
    assert unfilled[0]["related_risks"] == [{"risk_id": "PAY-R4", "name": "المقابل غير محدد"}]


def test_the_same_finding_is_not_listed_twice():
    risk = {"risk_id": "A-1", "name": "نفس المشكلة", "found": True, "clauses": ["C1"]}
    dup = {**risk, "risk_id": "B-1"}
    out = findings.hide_covered([{"category": "X", "risks": [risk, dup]}])
    assert len(out[0]["risks"]) == 1


class _Spec:
    SPEC = [("a", "q", "اختيار", ["نعم", "لا"]), ("b", "q", "اختيار", ["نعم", "لا", "غير مذكور"])]
    LABELS = {"a": "أ", "b": "ب"}


def test_no_without_a_quote_means_not_stated_not_an_explicit_denial():
    fields = {"a": {"value": "لا", "evidence": "", "clause": ""}, "b": {"value": "لا", "evidence": "", "clause": ""}}
    values = {f["key"]: f["value"] for f in display.build_fields(fields, _Spec)}
    assert values == {"a": display.NOT_STATED, "b": "لا"}          # b has its own «غير مذكور» option, so «لا» stays
    fields["a"]["evidence"] = "لا يحق للعميل ذلك"
    assert display.build_fields(fields, _Spec)[0]["value"] == display.EXPLICIT_NO
