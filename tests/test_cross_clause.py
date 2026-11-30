"""Cross-clause risks X-1 to X-5 and the absence risks that another category settles (extraction/cross_clause).

The contracts below are written for the tests (they are not development or test-set contracts). Each case follows
the condition approved in the legal review, and the negative cases check that a rule does not fire on a near miss.
"""
import pytest

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "backend"))
import findings
from extraction.cross_clause import evaluate, roles
from extraction.cross_clause.resolve import settled

FIRST, SECOND = "الطرف الأول", "الطرف الثاني"


def a(value, evidence="", clause=""):
    return {"value": value, "evidence": evidence, "clause": clause}


def result(fields, risks=()):
    return {"fields": fields, "risks": [{"risk_id": r, "status": "موجود"} for r in risks], "error": None}


NO_CLAUSES = {"fields": None, "risks": [], "error": "لا توجد بنود من هذه الفئة في العقد"}
FAILED = {"fields": None, "risks": [], "error": "فشل الاتصال بالنموذج"}


def found_ids(results, texts, absent=(), provider=None):
    return {r["risk_id"]: r for r in evaluate(results, texts, set(absent), provider) if r["status"] != "غير موجود"}


# ---- X-1: ownership passes before full payment

X1_TEXTS = {"C1": "تنتقل ملكية المخرجات إلى العميل فور تسليمها.",
            "C2": "تُدفع الدفعة الأخيرة خلال 30 يومًا من اعتماد العميل للمخرجات."}


def x1_results(transfer="انتقال دون شرط مذكور", trigger="بعد موافقة العميل أو قبوله"):
    return {
        "IP": result({"ip_owner": a("العميل", "تنتقل ملكية المخرجات إلى العميل", "C1"),
                      "ip_transfer": a(transfer, "تنتقل ملكية المخرجات إلى العميل فور تسليمها", "C1")}),
        "PAY": result({"installments": [{"clause": "C2", "evidence": "تُدفع الدفعة الأخيرة خلال 30 يومًا من اعتماد العميل",
                                         "triggers": [trigger], "amount": 5000, "percent": None, "days": 30}]}),
    }


def test_x1_fires_with_quotes_from_both_categories():
    r = found_ids(x1_results(), X1_TEXTS)["X-1"]
    assert r["status"] == "موجود" and r["category"] == "IP" and r["clauses"] == ["C1", "C2"]


@pytest.mark.parametrize("transfer,trigger", [("بعد سداد كامل المستحقات", "بعد موافقة العميل أو قبوله"),
                                              ("انتقال دون شرط مذكور", "عند التوقيع أو قبل البدء")])
def test_x1_not_when_tied_to_payment_or_paid_upfront(transfer, trigger):
    assert "X-1" not in found_ids(x1_results(transfer, trigger), X1_TEXTS)


def test_x1_needs_review_when_a_quote_is_not_in_the_contract():
    texts = dict(X1_TEXTS, C2="نص مختلف تمامًا")
    assert found_ids(x1_results(), texts)["X-1"]["status"] == "يحتاج مراجعة"


# ---- X-2: the client may terminate without cause and the work done is not guaranteed

X2_TEXTS = {"C5": "يحق للطرف الأول إنهاء العقد في أي وقت دون سبب بإشعار مكتوب.",
            "C6": "تنحصر مستحقات الطرف الثاني في المصاريف التي تكبدها حتى تاريخ الإنهاء."}


def x2_results(right="الطرف الأول فقط", earned="غير مذكور"):
    return {"END": result({"termination_right": a(right, "يحق للطرف الأول إنهاء العقد", "C5"),
                           "termination_reasons": a(["دون سبب"], "إنهاء العقد في أي وقت دون سبب", "C5"),
                           "immediate_cases": a(["غير مذكور"]),
                           "earned_payment": a(earned)})}


def test_x2_uses_the_preamble_to_know_the_client():
    assert "X-2" in found_ids(x2_results(), X2_TEXTS, provider=SECOND)       # the first party is the client
    assert "X-2" not in found_ids(x2_results(), X2_TEXTS, provider=FIRST)    # the provider terminates: no risk
    assert "X-2" not in found_ids(x2_results(), X2_TEXTS, provider=None)     # unknown provider: not established


def test_x2_both_parties_includes_the_client_and_paid_work_removes_the_risk():
    assert "X-2" in found_ids(x2_results(right="كلا الطرفين"), X2_TEXTS)
    assert "X-2" not in found_ids(x2_results(right="كلا الطرفين", earned="تُدفع المستحقات"), X2_TEXTS)


# ---- X-3: scope can be changed by one party and no price is set for extra work

X3_TEXTS = {"C7": "يحق للعميل طلب أي تعديلات يراها مناسبة على المخرجات وتعديل نطاق العمل بقرار منه."}


def x3_results(extra_work="غير مذكور", price="غير مذكور"):
    return {"CHG": result({"amendment": a("بقرار طرف واحد", "وتعديل نطاق العمل بقرار منه", "C7"),
                           "extra_work": a(extra_work)}),
            "SCOPE": result({"open_ended": a("لا")}),
            "PAY": result({"extra_services_price": a(price), "installments": []})}


def test_x3_fires_when_no_price_is_stated_even_without_a_quote_for_the_absence():
    r = found_ids(x3_results(), X3_TEXTS)["X-3"]
    assert r["status"] == "موجود" and r["category"] == "CHG" and r["clauses"] == ["C7"]


@pytest.mark.parametrize("extra_work,price", [("خارج الأجر الأصلي (بمقابل أو باتفاق جديد أو مستثنى)", "غير مذكور"),
                                              ("غير مذكور", "يُتفق عليه لاحقًا"),
                                              ("غير مذكور", "محدد بسعر أو أساس حساب")])
def test_x3_not_when_extra_work_is_paid_or_priced(extra_work, price):
    assert "X-3" not in found_ids(x3_results(extra_work, price), X3_TEXTS)


def test_x3_when_pay_has_no_clause_but_not_when_pay_failed():
    res = x3_results()
    res["PAY"] = NO_CLAUSES
    assert "X-3" in found_ids(res, X3_TEXTS, absent={"PAY"})
    res["PAY"] = FAILED
    assert "X-3" not in found_ids(res, X3_TEXTS)



def test_x3_free_extra_work_with_the_original_fee_quoted_as_the_price():
    text = {"C9": "يحق للطرف الأول طلب أعمال إضافية، ويلتزم الطرف الثاني بتنفيذها ضمن المقابل المالي المحدد في هذا العقد."}
    res = {"CHG": result({"amendment": a("بقرار طرف واحد", "يحق للطرف الأول طلب أعمال إضافية", "C9"),
                          "extra_work": a("مجانًا أو ضمن الأجر الأصلي", "ضمن المقابل المالي المحدد في هذا العقد", "C9")}),
           "SCOPE": result({"open_ended": a("لا")}),
           "PAY": result({"extra_services_price": a("محدد بسعر أو أساس حساب", "ضمن المقابل المالي المحدد في هذا العقد", "C9"),
                          "installments": []})}
    assert "X-3" in found_ids(res, text)
    res["PAY"]["fields"]["extra_services_price"] = a("محدد بسعر أو أساس حساب", "تُحتسب الأعمال الإضافية بسعر 200 ريال للساعة", "C3")
    text["C3"] = "تُحتسب الأعمال الإضافية بسعر 200 ريال للساعة."
    assert "X-3" not in found_ids(res, text)

# ---- X-4: delay penalty without an extension when the client is late

X4_TEXTS = {"C3": "يلتزم الطرف الأول بالتسليم خلال 30 يومًا من تاريخ التوقيع.",
            "C9": "في حال التأخير تُخصم 1% من قيمة العقد عن كل يوم تأخير.",
            "C4": "يلتزم العميل بتزويد مقدم الخدمة بالمعلومات اللازمة."}


def x4_results(penalty_quote="في حال التأخير تُخصم 1% من قيمة العقد عن كل يوم تأخير", extends=(), client_delay="غير مذكور"):
    return {"LIAB": result({"penalty": a("نعم", penalty_quote, "C9")}),
            "TIME": result({"delivery": a("مدة بالأيام أو الأسابيع أو الأشهر", "بالتسليم خلال 30 يومًا", "C3"),
                            "client_delay_extends": a(list(extends))}),
            "CLIENT": result({"client_delay": a(client_delay)})}


def test_x4_fires_and_is_shown_on_the_time_card():
    r = found_ids(x4_results(), X4_TEXTS)["X-4"]
    assert r["status"] == "موجود" and r["category"] == "TIME" and set(r["clauses"]) == {"C9", "C3"}


def test_x4_not_when_extended_in_time_or_client_clauses():
    assert "X-4" not in found_ids(x4_results(extends=["مدة التسليم"]), X4_TEXTS)
    assert "X-4" not in found_ids(x4_results(client_delay="تمديد أو تعديل المواعيد صراحة"), X4_TEXTS)


def test_x4_not_for_a_late_payment_penalty_on_the_client():
    texts = dict(X4_TEXTS, C9="في حال تأخر العميل في سداد الدفعات تُفرض غرامة تأخير.")
    assert "X-4" not in found_ids(x4_results("في حال تأخر العميل في سداد الدفعات تُفرض غرامة تأخير"), texts)


def test_x4_when_the_contract_has_no_client_clause():
    res = x4_results()
    res["CLIENT"] = NO_CLAUSES
    assert "X-4" in found_ids(res, X4_TEXTS, absent={"CLIENT"})


# ---- X-5: arbitration in one clause, courts in another

X5_TEXTS = {"C10": "يُحال أي نزاع ينشأ عن هذا العقد إلى التحكيم.",
            "C11": "تختص محاكم مدينة الرياض بنظر أي نزاع ينشأ عن هذا العقد."}


def x5_results(disp="التحكيم", forums=("محاكم أو جهات قضائية سعودية",), law_clause="C11", selection="محسوم"):
    return {"DISP": result({"dispute_forum": a(disp, "يُحال أي نزاع ينشأ عن هذا العقد إلى التحكيم", "C10"),
                            "forum_selection": a(selection)}),
            "LAW": result({"forum": a(list(forums), "تختص محاكم مدينة الرياض بنظر أي نزاع", law_clause)})}


def test_x5_fires_on_a_conflict_between_two_clauses():
    r = found_ids(x5_results(), X5_TEXTS)["X-5"]
    assert r["kind"] == "تنبيه" and r["category"] == "DISP" and r["clauses"] == ["C10", "C11"]


def test_x5_not_for_one_clause_open_options_or_the_same_forum():
    texts = dict(X5_TEXTS, C10=X5_TEXTS["C10"] + " " + X5_TEXTS["C11"])
    assert "X-5" not in found_ids(x5_results(law_clause="C10"), texts)                       # one clause
    assert "X-5" not in found_ids(x5_results(selection="بدائل غير محسومة"), X5_TEXTS)        # DISP-R03
    assert "X-5" not in found_ids(x5_results(forums=("تحكيم",)), X5_TEXTS)                    # no conflict


def test_every_rule_is_reported_and_none_fires_on_an_empty_contract():
    out = evaluate({}, {}, set(), None)
    assert [r["risk_id"] for r in out] == ["X-1", "X-2", "X-3", "X-4", "X-5"]
    assert all(r["status"] == "غير موجود" for r in out)


# ---- absence risks settled by another category

def test_pay_r3_settled_by_the_client_approval_period():
    texts = {"C2": "تُدفع الدفعة بعد اعتماد العميل.", "C4": "يلتزم العميل باعتماد المحتوى أو إبداء الملاحظات خلال (3) أيام من العرض."}
    res = {"PAY": result({}, ["PAY-R3"]),
           "CLIENT": result({"client_approval": a("مهلة محددة", "باعتماد المحتوى أو إبداء الملاحظات خلال (3) أيام", "C4")})}
    assert settled(res, [], texts)["PAY-R3"]["clause"] == "C4"
    res["CLIENT"]["fields"]["client_approval"]["evidence"] = "اقتباس غير موجود"
    assert "PAY-R3" not in settled(res, [], texts)


def test_time_r02_and_dispute_forums_settled_across_categories():
    texts = {"C4": "تمدد مواعيد التسليم بقدر تأخر العميل.", "C11": "تختص محاكم مدينة الرياض بنظر أي نزاع."}
    res = {"TIME": result({"delivery_count": a("أكثر من تسليم أو مراحل")}, ["TIME-R02"]),
           "CLIENT": result({"client_delay": a("تمديد أو تعديل المواعيد صراحة", "تمدد مواعيد التسليم بقدر تأخر العميل", "C4")}),
           "DISP": result({}, ["DISP-R01"]),
           "LAW": result({"forum": a(["محاكم أو جهات قضائية سعودية"], "تختص محاكم مدينة الرياض", "C11")})}
    assert set(settled(res, [], texts)) == {"TIME-R02", "DISP-R01"}


@pytest.mark.parametrize("wording", ["يلتزم الطرف الثاني بالحضور متى طُلب منه ذلك", "تقدم الخدمة عند الطلب",
                                     "تقدّم الترجمة بناءً على طلب العميل", "يقدم الخدمات كلما طلب العميل ذلك"])
def test_time_r01_settled_for_a_service_on_request(wording):
    units = [{"unit_id": "C3", "text": wording + ".", "categories": ["SCOPE"]}]
    res = {"TIME": result({"delivery_count": a("غير واضح")}, ["TIME-R01"])}
    assert settled(res, units, {})["TIME-R01"]["clause"] == "C3"


def test_time_r01_kept_when_time_found_deliveries_or_the_wording_is_in_a_payment_clause():
    on_request = [{"unit_id": "C3", "text": "تقدم الخدمة عند الطلب.", "categories": ["SCOPE"]}]
    res = {"TIME": result({"delivery_count": a("تسليم واحد")}, ["TIME-R01"])}
    assert "TIME-R01" not in settled(res, on_request, {})
    payment = [{"unit_id": "C5", "text": "يدفع العميل المبلغ عند الطلب.", "categories": ["PAY"]}]
    res = {"TIME": result({"delivery_count": a("غير واضح")}, ["TIME-R01"])}
    assert "TIME-R01" not in settled(res, payment, {})


# ---- party roles from the preamble

IP_TEXT = "تنتقل ملكية جميع التصاميم والمخرجات وجميع حقوقها إلى الطرف الأول فور تسليمها، ولا يحق للطرف الثاني استخدامها."
TO_FIRST = "تنتقل ملكية جميع التصاميم والمخرجات وجميع حقوقها إلى الطرف الأول فور تسليمها"


def ip_by_position(owner="غير واضح", quote=TO_FIRST):
    return {"IP": result({"ip_owner": a(owner, quote, "C4"),
                          "ip_transfer": a("انتقال دون شرط مذكور", TO_FIRST, "C4"),
                          "ip_restrictions": a(["حظر الاستغلال خارج نطاق العقد"], "ولا يحق للطرف الثاني استخدامها", "C4"),
                          "ip_portfolio": a("غير مذكور")})}


@pytest.mark.parametrize("quote,party", [(TO_FIRST, FIRST), ("تؤول الحقوق للطرف الثاني", SECOND),
                                         ("تكون الحقوق للطرف الأول والطرف الثاني", None), ("تنتقل الملكية فورًا", None)])
def test_named_party_only_when_the_quote_names_one_party(quote, party):
    assert roles.named_party(quote) == party


def test_ip_owner_by_position_becomes_the_client_and_the_ip_risks_apply():
    given = ip_by_position()
    res = roles.apply(given, SECOND, {"IP": ["C4"]}, {"C4": IP_TEXT})
    owner = res["IP"]["fields"]["ip_owner"]
    assert owner["value"] == "العميل" and owner["settled_by"]["answer"] == "غير واضح"
    assert {r["risk_id"] for r in res["IP"]["risks"] if r["status"] == "موجود"} == {"IP-R1", "IP-R2"}
    assert given["IP"]["fields"]["ip_owner"]["value"] == "غير واضح"          # the given results are not changed


def test_ip_second_party_with_open_role_is_the_client_when_the_provider_is_the_first_party():
    res = roles.apply(ip_by_position("الطرف الثاني (دوره غير محسوم من البند)", ""), FIRST, {"IP": ["C4"]},
                      {"C4": IP_TEXT})
    assert res["IP"]["fields"]["ip_owner"]["value"] == "العميل"


@pytest.mark.parametrize("provider,quote", [(FIRST, TO_FIRST), (None, TO_FIRST),
                                            (SECOND, "إلى الطرف الأول والطرف الثاني"), (SECOND, "تنتقل إلى الطرف الأول بعد السداد")])
def test_ip_owner_unchanged_for_the_provider_unknown_roles_both_parties_or_a_quote_not_in_the_clause(provider, quote):
    given = ip_by_position(quote=quote)
    assert roles.apply(given, provider, {"IP": ["C4"]}, {"C4": IP_TEXT}) is given


def test_analysis_finds_x1_when_the_ip_clause_names_the_client_by_position():
    units = [{"unit_id": "C4", "text": IP_TEXT, "categories": ["IP"]},
             {"unit_id": "C2", "text": X1_TEXTS["C2"], "categories": ["PAY"]}]
    res = {**ip_by_position(), "PAY": x1_results()["PAY"]}
    ip = {e["category"]: e for e in findings.build_analysis(units, res, provider=SECOND)}["IP"]
    assert any(r["risk_id"] == "X-1" and r["found"] for r in ip["risks"])
    assert [c["risk_id"] for c in ip["covered"]] == ["IP-R1"]
    assert not any(r["risk_id"] == "X-1" and r["found"]
                   for r in {e["category"]: e for e in findings.build_analysis(units, res)}["IP"]["risks"])


# ---- integration in the analysis shown to the user

def _display_result(fields, risks):
    return {"fields": fields, "risks": [{"risk_id": r, "name": r, "kind": "تنبيه", "status": "موجود",
                                         "clauses": [], "evidence": ""} for r in risks], "error": None}


def test_analysis_adds_cross_clause_risks_and_hides_the_covered_one():
    units = [{"unit_id": "C1", "text": X1_TEXTS["C1"], "categories": ["IP"]},
             {"unit_id": "C2", "text": X1_TEXTS["C2"], "categories": ["PAY"]}]
    res = x1_results()
    res["IP"]["risks"] = _display_result({}, ["IP-R1"])["risks"]
    analysis = {e["category"]: e for e in findings.build_analysis(units, res)}
    ip = analysis["IP"]
    assert any(r["risk_id"] == "X-1" and r["found"] for r in ip["risks"])
    assert [c["risk_id"] for c in ip["covered"]] == ["IP-R1"]


def test_analysis_moves_a_settled_risk_to_resolved():
    units = [{"unit_id": "C2", "text": "تُدفع الدفعة بعد اعتماد العميل.", "categories": ["PAY"]},
             {"unit_id": "C4", "text": "يلتزم العميل بالاعتماد خلال (3) أيام من العرض.", "categories": ["CLIENT"]}]
    res = {"PAY": _display_result({"installments": []}, ["PAY-R3"]),
           "CLIENT": result({"client_approval": a("مهلة محددة", "بالاعتماد خلال (3) أيام", "C4")})}
    pay = {e["category"]: e for e in findings.build_analysis(units, res)}["PAY"]
    assert not any(r["risk_id"] == "PAY-R3" for r in pay["risks"])
    assert pay["resolved"][0]["resolved_by"]["category"] == "CLIENT"
