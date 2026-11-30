"""PAY risk rules — the rules of the v2 experiment, applied in code to the answer options and numbers.

The same evaluate() runs on the reference answers and on the model's answers. Two checks added after the
experiment withdraw a risk when the payment clauses themselves state what the answer missed:
    PAY-R3   the approval response period (approval_days) is quoted
    PAY-R1B  every event-triggered installment quotes a payment deadline
"""
from __future__ import annotations

import re

from extraction.common.evidence import found, norm
from extraction.common.risk_types import risk

# Options of «when the installment is due»
SIGN = "عند التوقيع أو قبل البدء"
DELIV = "بعد التسليم أو إنجاز مرحلة"
APPR = "بعد موافقة العميل أو قبوله"
INV = "خلال مدة من الفاتورة أو المطالبة"
EXT = "بعد حدث من جهة ثالثة (تحصيل، تمويل، موافقة جهة أخرى)"
GEN_T = "عبارة عامة بدون تحديد"
NOTM = "غير مذكور"
DATE = "في تاريخ محدد"
PERIODIC = "دوري (شهري مثلًا)"

# internal code: (risk ID, name, level)
RISKS = {
    "R1": ("PAY-R1", "غياب موعد استحقاق", "خطر"),
    "R1B": ("PAY-R1B", "حدث بدون مهلة", "تنبيه"),
    "R2": ("PAY-R2", "الدفع مربوط بواقعة خارج سيطرة مقدم الخدمة", "خطر"),
    "R3": ("PAY-R3", "موافقة العميل بدون مدة رد", "خطر"),
    "R4": ("PAY-R4", "المقابل غير محدد", "خطر"),
    "R5": ("PAY-R5", "لا أثر للتأخر في الدفع", "خطر"),
    "R6": ("PAY-R6", "خصم أو حجز بلا ضوابط", "خطر"),
    "R7": ("PAY-R7", "المصاريف على مقدم الخدمة", "تنبيه"),
    "R8": ("PAY-R8", "شمول الضريبة غير واضح", "خطر"),
    "C1": ("PAY-C1", "مجموع الدفعات لا يساوي الإجمالي", "فحص"),
    "C2": ("PAY-C2", "المبلغ بالأرقام يخالف المبلغ بالحروف", "فحص"),
    "INT": ("PAY-INT", "فائدة على المتأخرات", "تنبيه"),
}
INSTALLMENT_DEPENDENT = {"R1", "R1B", "C1"}

# Words used by the two checks in run_risks (matched after normalization)
APPROVAL_TERMS = ("موافق", "اعتماد", "قبول", "الرد", "يرد", "ملاحظات")
PERIOD_TERMS = ("يوم", "ايام", "يومين", "اسبوع", "ساعه", "مده", "خلال")
PAYMENT_TERMS = ("يدفع", "الدفع", "السداد", "يسدد", "تسدد", "تدفع", "صرف", "المستحقات", "الدفعه", "الدفعات")   # normalized forms
PAYMENT_DEADLINE = re.compile(
    r"(?:خلال|في غضون|بحد اقصي|بعد|في مده|لا (?:تزيد|يزيد|تتجاوز|يتجاوز) (?:عن|علي))\s+"
    r"(?:\d+\s*(?:يوم|ايام|يوما)|يومين|ثلاثه ايام|خمسه ايام|سبعه ايام|عشره ايام|ثلاثين يوما)")   # normalized text: punctuation is already a space, so «(10) أيام عمل» matches too


def num(x):
    """A number from a value such as 75000, "75,000" or "10", otherwise None."""
    try:
        return float(str(x).replace(",", "")) if x not in (None, "") else None
    except (TypeError, ValueError):
        return None


def evaluate(d: dict) -> dict[str, bool]:
    """d: the answer values plus 'inst' (the installments). Returns {internal code: fired}."""
    r = {}
    inst = d.get("inst") or []
    r["R1"] = (not inst) or any(set(i["triggers"]) <= {GEN_T, NOTM} and num(i.get("days")) is None for i in inst)
    r["R1B"] = any(
        not set(i["triggers"]) <= {GEN_T, NOTM} and not set(i["triggers"]) <= {SIGN}
        and DATE not in i["triggers"] and PERIODIC not in i["triggers"]
        and num(i.get("days")) is None
        for i in inst
    ) and d["deadline_cap"] != "نعم"
    r["R2"] = any(EXT in i["triggers"] for i in inst) and d["deadline_cap"] == "لا"
    r["R3"] = any(APPR in i["triggers"] for i in inst) and d["approval_response"] == "لا شي"
    r["R4"] = d["total_status"] in ("فاضي أو أصفار", "يتحدد لاحقًا أو بتقدير طرف واحد")
    r["R5"] = len(d["late_effects"]) == 0
    r["R6"] = (d["withhold_right"] == "نعم" and d["withhold_basis"] != "مبلغ ثابت بحكم قضائي أو اتفاق مكتوب"
               and d["withhold_notice"] == "لا")
    r["R7"] = d["expenses"] == "يتحملها مقدم الخدمة"
    r["R8"] = d["vat"] in ("غير مذكورة", "مذكورة بدون توضيح الشمول")
    c1 = False
    tot = num(d.get("total_amount"))
    if d["pricing_basis"] == "مبلغ مقطوع" and inst and not any(PERIODIC in i["triggers"] for i in inst):
        am = [num(i.get("amount")) for i in inst]
        pc = [num(i.get("percent")) for i in inst]
        if all(a is not None for a in am) and tot:
            c1 = abs(sum(am) - tot) > 0.5
        elif all(p is not None for p in pc):
            c1 = abs(sum(pc) - 100) > 0.5
    r["C1"] = c1
    w = num(d.get("amount_words_value"))
    r["C2"] = bool(w and tot and abs(w - tot) > 0.5)
    r["INT"] = "فائدة على المتأخرات" in d["late_effects"]
    return r


def to_values(out: dict, general_keys: list[str]) -> dict:
    """The model answer ({value, evidence, clause} per field) as plain values for evaluate()."""
    d = {k: out[k]["value"] for k in general_keys}
    d["inst"] = [dict(i) for i in out["installments"]]
    d["other_terms"] = [x["text"] for x in out["other_terms"]]
    d["late_effects"] = list(d.get("late_effects") or [])
    return d


def evidence_gate(out: dict, source_text: str) -> dict[str, bool]:
    """Risks that rest on something stated in the text need their quote to be found, otherwise «يحتاج مراجعة»."""
    ins = out["installments"]

    def ev(k):
        return found(out[k]["evidence"], source_text)

    return {
        "R2": all(found(i["evidence"], source_text) for i in ins if EXT in i["triggers"]),
        "R3": all(found(i["evidence"], source_text) for i in ins if APPR in i["triggers"]),
        "R1B": all(found(i["evidence"], source_text) for i in ins),
        "C1": all(found(i["evidence"], source_text) for i in ins),
        "R4": ev("total_status"),
        "R6": ev("withhold_right"),
        "R7": ev("expenses"),
        "INT": ev("late_effects"),
        "C2": ev("amount_words"),
    }


def _where(code: str, out: dict) -> tuple[list[str], str]:
    """The clauses and the quote shown to the user with the risk."""
    ins = out["installments"]
    if code in ("R1", "R1B", "C1"):
        return [i["clause"] for i in ins], " | ".join(i["evidence"] for i in ins if i["evidence"])
    if code == "R2":
        x = [i for i in ins if EXT in i["triggers"]]
        return [i["clause"] for i in x], " | ".join(i["evidence"] for i in x)
    if code == "R3":
        x = [i for i in ins if APPR in i["triggers"]]
        return [i["clause"] for i in x], " | ".join(i["evidence"] for i in x)
    field = {"R4": "total_status", "R6": "withhold_right", "R7": "expenses", "R8": "vat",
             "C2": "amount_words", "INT": "late_effects", "R5": "late_effects"}[code]
    return [out[field]["clause"]], out[field]["evidence"]


def _verified_approval_period(out: dict, source_text: str) -> bool:
    """PAY-R3 check: the answer gives a response period in days, and its quote is found and speaks of approval
    and of a period."""
    item = out.get("approval_days") or {}
    days = num(item.get("value"))
    evidence = str(item.get("evidence") or "")
    if days is None or days <= 0 or not found(evidence, source_text):
        return False
    normalized = norm(evidence)
    return any(t in normalized for t in APPROVAL_TERMS) and any(t in normalized for t in PERIOD_TERMS)


def _verified_installment_deadline(item: dict, source_text: str) -> bool:
    """PAY-R1B check: a sentence of the installment's quote speaks of payment and gives a period in days.
    Sentences end at «.» or «؛»; a line break inside a sentence (common in PDF text) does not end it."""
    evidence = str(item.get("evidence") or "")
    if not found(evidence, source_text):
        return False
    for sentence in re.split(r"[.؛]+", evidence):
        part = norm(sentence)
        if any(t in part for t in PAYMENT_TERMS) and PAYMENT_DEADLINE.search(part):
            return True
    return False


def _payment_deadline_stated(out: dict, source_text: str) -> bool:
    """PAY-R1 check: withdrawn when the payment clauses give a payment period in days (working days included).
    With installments: every installment that triggered R1 quotes such a period. Without installments (the model
    found none): a sentence of the text speaks of payment and gives a period in days."""
    inst = out.get("installments") or []
    if inst:
        relevant = [i for i in inst if set(i["triggers"]) <= {GEN_T, NOTM} and num(i.get("days")) is None]
        return bool(relevant) and all(_verified_installment_deadline(i, source_text) for i in relevant)
    for sentence in re.split(r"[.؛]+", str(source_text)):
        part = norm(sentence)
        if any(t in part for t in PAYMENT_TERMS) and PAYMENT_DEADLINE.search(part):
            return True
    return False


def run_risks(out: dict, source_text: str, general_keys: list[str], exclude: dict | None = None) -> list[dict]:
    """Every PAY risk in the unified shape (extraction/common/risk_types.py)."""
    exclude = exclude or {}
    d = to_values(out, general_keys)
    fired = evaluate(d)
    if fired["R3"] and _verified_approval_period(out, source_text):
        fired["R3"] = False
    if fired["R1B"]:
        relevant = [i for i in out["installments"]
                    if not set(i["triggers"]) <= {GEN_T, NOTM}
                    and not set(i["triggers"]) <= {SIGN}
                    and DATE not in i["triggers"] and PERIODIC not in i["triggers"]
                    and num(i.get("days")) is None]
        if relevant and all(_verified_installment_deadline(i, source_text) for i in relevant):
            fired["R1B"] = False
    if fired["R1"] and _payment_deadline_stated(out, source_text):
        # A stated payment period means the due date exists; a missing late-payment consequence is PAY-R5's job.
        fired["R1"] = False
    gate = evidence_gate(out, source_text)
    result = []
    for code, (rid, name, kind) in RISKS.items():
        if "inst" in exclude and code in INSTALLMENT_DEPENDENT:
            continue
        clauses, evidence = _where(code, out) if fired[code] else ([], "")
        result.append(risk(rid, name, kind, fired[code], gate.get(code, True), clauses, evidence))
    return result
