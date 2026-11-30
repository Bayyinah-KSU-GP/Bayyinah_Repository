"""Cross-clause risk rules X-1 to X-5 (legal knowledge review, sheet «4- بين البنود»).

Each risk depends on information from two or more categories. The rules read only the answers the categories
already extracted (no extra model request), so they apply to any contract the categories can read. Each rule
returns the answers that made it fire (each must have a quote found in its clause, otherwise the risk is marked
«يحتاج مراجعة») and, separately, the answers that only add context (an absence has no quote).

A category can be in one of three states for a contract:
    answered   its extraction succeeded: its answers are used
    absent     the contract has no clause of this category: whatever it would state is «not stated»
    unknown    its extraction failed: a rule that needs it does not fire
A rule fires only on a positive answer (for example «unilateral amendment»); a missing answer is used only for
the part of a rule that is itself an absence (for example «no extension when the client is late»).

Output of evaluate(...): one risk per rule in the unified shape (extraction/common/risk_types.py), with the
category whose card shows it ("category") and its level from the legal review.
"""
from __future__ import annotations

from extraction.common.evidence import found, norm
from extraction.common.risk_types import risk

RISKS = {   # id: (name, level, category whose card shows it, fallback category)
    "X-1": ("انتقال ملكية المخرجات قبل حصول مقدم الخدمة على كامل المقابل", "خطر", "IP", "PAY"),
    "X-2": ("للعميل إنهاء العقد دون سبب دون ضمان أجر العمل المنجز", "خطر", "END", "END"),
    "X-3": ("للعميل تعديل النطاق أو طلب أعمال إضافية دون تحديد مقابل لها", "خطر", "CHG", "SCOPE"),
    "X-4": ("غرامة تأخير على مقدم الخدمة دون تمديد المواعيد عند تأخر العميل", "خطر", "TIME", "LIAB"),
    "X-5": ("تعارض بين طريقة تسوية النزاع والجهة القضائية المختصة", "تنبيه", "DISP", "LAW"),
}

# Answer values used by the rules (exactly as in each category's spec.py)
FIRST, SECOND = "الطرف الأول", "الطرف الثاني"
IP_TO_CLIENT = "العميل"
IP_NOT_TIED_TO_PAYMENT = ("انتقال دون شرط مذكور", "بعد الوفاء بكافة الالتزامات دون اشتراط سداد صريح")   # as IP-R1
PAID_AFTER_DELIVERY = ("بعد التسليم أو إنجاز مرحلة", "بعد موافقة العميل أو قبوله")
WITHOUT_CAUSE = "دون سبب"
BOTH_PARTIES = "كلا الطرفين"
EARNED_NOT_GUARANTEED = ("لا تُدفع المستحقات", "غير مذكور")
UNILATERAL = "بقرار طرف واحد"
EXTRA_WORK_PAID = "خارج الأجر الأصلي (بمقابل أو باتفاق جديد أو مستثنى)"
EXTRA_WORK_FREE = "مجانًا أو ضمن الأجر الأصلي"
NOT_STATED = "غير مذكور"
YES = "نعم"
DEADLINE_SET = ("تاريخ محدد", "مدة بالأيام أو الأسابيع أو الأشهر")
TIME_EXTENDED = "مدة التسليم"
CLIENT_DELAY_EXTENDS = "تمديد أو تعديل المواعيد صراحة"
ARBITRATION, COURTS = "التحكيم", "القضاء"
LAW_COURTS = ("محاكم أو جهات قضائية سعودية", "محاكم أو جهات خارج المملكة")
LAW_ARBITRATION = "تحكيم"
LAW_UNRESOLVED = "خيارات غير محسومة"
DISP_UNRESOLVED = "بدائل غير محسومة"

# X-4 needs a penalty for the provider's delay. LIAB answers only whether a penalty exists, so its quote must
# mention a delay and must not be about late payment (a penalty on the client).
DELAY_WORDS = ("تاخ",)                          # تأخير، تأخر، التأخر (after normalization)
PAYMENT_WORDS = ("سداد", "الدفع", "دفعه", "الدفعات", "المستحقات")


class Contract:
    """The categories' answers for one contract, with the state of each category."""

    def __init__(self, results: dict, absent: set[str]):
        self.results, self.absent = results or {}, set(absent or ())

    def answered(self, cat: str) -> bool:
        r = self.results.get(cat)
        return isinstance(r, dict) and not r.get("error") and isinstance(r.get("fields"), dict)

    def known(self, cat: str) -> bool:
        """Answered, or absent from the contract (then nothing in it is stated)."""
        return self.answered(cat) or cat in self.absent

    def answer(self, cat: str, key: str) -> dict:
        """{value, evidence, clause}; empty when the category is not answered or the question was skipped."""
        if not self.answered(cat):
            return {"value": None, "evidence": "", "clause": ""}
        a = self.results[cat]["fields"].get(key)
        return a if isinstance(a, dict) else {"value": a, "evidence": "", "clause": ""}

    def value(self, cat: str, key: str):
        return self.answer(cat, key).get("value")

    def values(self, cat: str, key: str) -> list:
        """A multiple-choice answer as a list."""
        v = self.value(cat, key)
        return [v] if isinstance(v, str) else list(v or [])

    def items(self, cat: str, key: str) -> list[dict]:
        if not self.answered(cat):
            return []
        v = self.results[cat]["fields"].get(key)
        return [i for i in v if isinstance(i, dict)] if isinstance(v, list) else []


def _x1(c: Contract):
    """Ownership passes to the client without being tied to full payment, while part of the fee is due after
    delivery or the client's approval."""
    if not (c.answered("IP") and c.answered("PAY")):
        return False, [], []
    transfer = c.answer("IP", "ip_transfer")
    later = [i for i in c.items("PAY", "installments")
             if any(t in (i.get("triggers") or []) for t in PAID_AFTER_DELIVERY)]
    fired = c.value("IP", "ip_owner") == IP_TO_CLIENT and transfer["value"] in IP_NOT_TIED_TO_PAYMENT and bool(later)
    return fired, [transfer] + later[:1], []


def _x2(c: Contract, provider: str | None):
    """The client may terminate without cause, and the contract does not guarantee pay for the work done.

    END records the party («الطرف الأول فقط» …), not the role, so the client is the party that is not the service
    provider (preamble). When the provider is not known, only «كلا الطرفين» certainly includes the client."""
    if not c.answered("END"):
        return False, [], []
    client = {FIRST: SECOND, SECOND: FIRST}.get(provider)
    right = c.value("END", "termination_right")
    client_may = right == BOTH_PARTIES or (client is not None and right == f"{client} فقط")
    reasons = c.answer("END", "termination_reasons")
    without_cause = WITHOUT_CAUSE in c.values("END", "termination_reasons") + c.values("END", "immediate_cases")
    earned = c.answer("END", "earned_payment")
    fired = client_may and without_cause and earned["value"] in EARNED_NOT_GUARANTEED
    return fired, [reasons], [earned]


def _x3(c: Contract):
    """The contract or its scope can be changed unilaterally or extended at the client's request, and no price is
    set for the extra work (CHG says nothing or makes it free, and PAY gives no price for extra services).

    When CHG answers that extra work is free and PAY's price answer quotes that same clause, the clause states no
    separate price («ضمن المقابل المالي المحدد» is the original fee), so it does not count as a price."""
    if not (c.known("CHG") and c.known("PAY")):
        return False, [], []
    amendment, open_ended = c.answer("CHG", "amendment"), c.answer("SCOPE", "open_ended")
    changes = [a for a in (amendment, open_ended) if a["value"] in (UNILATERAL, YES)]
    extra_work, price = c.answer("CHG", "extra_work"), c.answer("PAY", "extra_services_price")
    extra_unpriced = extra_work["value"] != EXTRA_WORK_PAID
    price_unset = price["value"] in (NOT_STATED, None) or (
        extra_work["value"] == EXTRA_WORK_FREE and str(price.get("clause") or "") == str(extra_work.get("clause") or "")
        and bool(str(extra_work.get("clause") or "").strip()))
    return bool(changes) and extra_unpriced and price_unset, changes, []


def _delay_penalty(answer: dict) -> bool:
    text = norm(answer.get("evidence") or "")
    return any(w in text for w in DELAY_WORDS) and not any(w in text for w in PAYMENT_WORDS)


def _x4(c: Contract):
    """A delay penalty binds the provider to set deadlines, and neither TIME nor CLIENT extends the deadlines when
    the client is late."""
    if not (c.answered("LIAB") and c.answered("TIME") and c.known("CLIENT")):
        return False, [], []
    penalty, delivery = c.answer("LIAB", "penalty"), c.answer("TIME", "delivery")
    extended = (TIME_EXTENDED in c.values("TIME", "client_delay_extends")
                or c.value("CLIENT", "client_delay") == CLIENT_DELAY_EXTENDS)
    fired = (penalty["value"] == YES and _delay_penalty(penalty) and delivery["value"] in DEADLINE_SET
             and not extended)
    return fired, [penalty, delivery], []


def _x5(c: Contract):
    """One clause makes arbitration the way to settle disputes and another gives the courts jurisdiction, or the
    reverse. Options left open on purpose are DISP-R03 / LAW-R03, not a conflict."""
    if not (c.answered("DISP") and c.answered("LAW")):
        return False, [], []
    disp, law = c.answer("DISP", "dispute_forum"), c.answer("LAW", "forum")
    forums = c.values("LAW", "forum")
    open_choice = LAW_UNRESOLVED in forums or c.value("DISP", "forum_selection") == DISP_UNRESOLVED
    conflict = ((disp["value"] == ARBITRATION and any(f in forums for f in LAW_COURTS))
                or (disp["value"] == COURTS and LAW_ARBITRATION in forums))
    two_clauses = bool(disp.get("clause")) and bool(law.get("clause")) and disp["clause"] != law["clause"]
    return conflict and two_clauses and not open_choice, [disp, law], []


def _in_clause(answer: dict, clause_texts: dict[str, str]) -> bool:
    return found(answer.get("evidence") or "", clause_texts.get(str(answer.get("clause") or ""), ""))


def evaluate(results: dict, clause_texts: dict[str, str], absent: set[str] = frozenset(),
             provider: str | None = None) -> list[dict]:
    """The five cross-clause risks for one contract.

    results       {category: extraction result} from extraction/registry.py
    clause_texts  {clause id: Arabic text}, to check the quotes
    absent        categories with no clause in the contract
    provider      «الطرف الأول» or «الطرف الثاني» from the preamble, when known
    """
    c = Contract(results, absent)
    decisions = {"X-1": _x1(c), "X-2": _x2(c, provider), "X-3": _x3(c), "X-4": _x4(c), "X-5": _x5(c)}
    out = []
    for rid, (fired, required, optional) in decisions.items():
        name, kind, host, fallback = RISKS[rid]
        quoted = [s for s in required + optional if str(s.get("evidence") or "").strip()]
        # every answer that made the risk fire needs a quote found in its clause; an absence has no quote
        ok = all(_in_clause(s, clause_texts) for s in required + quoted)
        r = risk(rid, name, kind, fired, ok, [s.get("clause") for s in quoted],
                 " | ".join(str(s["evidence"]).strip() for s in quoted))
        r["category"] = host if c.answered(host) else fallback
        out.append(r)
    return out
