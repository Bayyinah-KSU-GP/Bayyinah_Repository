"""Contract-level findings built from the classified units.

  missing_categories  PBI-07: important categories with no clause in the contract.
  run_extraction      PBI-03 / PBI-05: sends each category's units to its extraction module through
                      extraction/registry.py (one generative AI request per category), which returns
                      the extracted fields and the rule-based risks with their evidence.
  build_analysis      One display-ready entry per category for the interface (same layout for all
                      categories; labels come from each category's spec.py through extraction/common/display.py).
                      The cross-clause rules (extraction/cross_clause) then add the risks across categories
                      and withdraw the absence risks that another category settles.
                      A risk that another found risk already covers is not shown twice (COVERED_BY).
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:                  # the shared extraction package lives at the repository root
    sys.path.insert(0, str(REPO_ROOT))

# Categories whose absence makes a service contract incomplete (initial list, agreed with the team)
IMPORTANT = {
    "SCOPE": "نطاق العمل",
    "PAY": "الدفع",
    "TIME": "المدة والتسليم",
    "END": "إنهاء العقد",
}


# All classifier categories in display order (OTHER is not shown as a category)
CATEGORY_NAMES = {
    "SCOPE": "نطاق العمل",
    "PAY": "الدفع",
    "TIME": "المدة والتسليم",
    "CHG": "التعديلات",
    "END": "إنهاء العقد",
    "CLIENT": "التزامات العميل",
    "REL": "علاقة الطرفين",
    "CONF": "السرية",
    "IP": "الملكية الفكرية",
    "LIAB": "الضمان والمسؤولية",
    "DISP": "تسوية النزاعات",
    "LAW": "القانون الواجب التطبيق",
    "COPY": "نسخ العقد واللغة",
}


# A risk is hidden when one of the risks that cover it is found in the same contract, so the user does not
# get two findings for one problem. It is listed in the category's "covered" entry instead.
#   CLIENT-R2 (client approval without a response period) is covered by PAY-R3 (a payment that depends on that
#   approval without a response period): when payment depends on the approval, PAY-R3 says the same thing
#   and adds that the money is delayed. IP-R1 and TIME-R02 are covered by the cross-clause risks X-1 and X-4.
COVERED_BY: dict[str, list[str]] = {
    "CLIENT-R2": ["PAY-R3"],
    "LAW-R03": ["DISP-R03"],
    "IP-R1": ["X-1"],
    "TIME-R02": ["X-4"],
}


def hide_covered(analysis: list[dict]) -> list[dict]:
    """Remove found risks whose covering risk is also found; record them under "covered"."""
    found = {r["risk_id"] for e in analysis for r in e.get("risks", []) if r.get("found")}
    for e in analysis:
        kept, covered = [], []
        for r in e.get("risks", []):
            by = [c for c in COVERED_BY.get(r.get("risk_id"), []) if c in found]
            if r.get("found") and by:
                covered.append({"risk_id": r["risk_id"], "name": r.get("name"), "covered_by": by})
            else:
                kept.append(r)
        seen, unique = set(), []
        for r in kept:
            key = (r.get("name"), tuple(r.get("clauses") or [])) if r.get("found") else None
            if key and key in seen:
                continue
            seen.add(key)
            unique.append(r)
        e["risks"] = unique
        if covered:
            e["covered"] = covered
    return analysis


_ALEF = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه"})
_CHANGE_WORDS = re.compile(r"تغيير|تعديل|اضاف|توسيع|زياده|جديد|مستجد|طلبات اضافيه|اعمال اضافيه")
_FORMAL_WORDS = re.compile(r"كتابي|مكتوب|مراسل|خطاب|رسمي|خطي|اتفاق ال?طرفين|موافقه ال?طرفين|اتفاق مشترك")
_SENTENCES = re.compile(r"[.؛\n]+")


def _fold(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[\u064b-\u065f\u0670\u0640]", "", str(text)).translate(_ALEF))


def _change_condition(risk: dict, units: list[dict]) -> tuple[str, str] | None:
    """A sentence that ties changes or new work to a written / bilateral agreement, read together with the
    clause behind the risk. Clauses of the same parent clause are searched first (a related sentence may state it
    without repeating the change words); the rest of the contract needs both parts in one sentence."""
    cited = {str(c) for c in risk.get("clauses") or []}
    parents = {str(u.get("parent_id")) for u in units if str(u.get("unit_id")) in cited and u.get("parent_id")}
    parents |= {c.split(".")[0] for c in cited}
    related = [u for u in units if str(u.get("parent_id") or str(u.get("unit_id")).split(".")[0]) in parents]
    others = [u for u in units if u not in related]
    for group, needs_change_words in ((related, False), (others, True)):
        for unit in group:
            for sentence in _SENTENCES.split(str(unit.get("text") or "")):
                folded = _fold(sentence)
                if _FORMAL_WORDS.search(folded) and (not needs_change_words or _CHANGE_WORDS.search(folded)):
                    if str(unit.get("unit_id")) in cited and risk.get("quotes") and \
                            _fold(sentence).strip() in _fold(" ".join(risk["quotes"])):
                        continue        # the expansion sentence itself is not its own condition
                    return str(unit.get("unit_id") or ""), sentence.strip()
    return None


# Template dates are not enforceable deadlines. Support both YYYY/MM/DD and
# DD/MM/YYYY, including Arabic/Persian digits and common separators.
_DATE_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_DATE_TOKEN = re.compile(r"(?<!\d)(\d{1,4})\s*([/.-])\s*(\d{1,2})\s*\2\s*(\d{1,4})(?!\d)")


def _template_date_spans(text: str) -> list[tuple[int, int]]:
    normalized = text.translate(_DATE_DIGITS)
    spans = []
    for match in _DATE_TOKEN.finditer(normalized):
        a, _, b, c = match.groups()
        if len(a) == 4 and len(c) <= 2:
            year, month, day = int(a), int(b), int(c)
        elif len(c) == 4 and len(a) <= 2:
            year, month, day = int(c), int(b), int(a)
        else:
            continue
        if 1900 <= year <= 2099 and (month == 0 or day == 0 or month > 12 or day > 31):
            spans.append(match.span())
    return spans


def _normalize_template_deadline(results: dict, units: list[dict]) -> None:
    """Reject placeholder delivery dates while preserving the source quotation.

    Do not replace a valid delivery deadline if another valid date or duration is
    present in the delivery evidence. Check the cited clause when the model's
    evidence omits the date itself.
    """
    result = results.get("TIME") or {}
    fields = result.get("fields")
    if not isinstance(fields, dict) or result.get("error"):
        return
    delivery = fields.get("delivery") or {}
    if delivery.get("value") != "تاريخ محدد":
        return
    evidence = str(delivery.get("evidence") or "")
    clause = str(delivery.get("clause") or "")
    source = evidence
    if not _template_date_spans(source) and clause:
        source = next((str(u.get("text") or "") for u in units if str(u.get("unit_id")) == clause), evidence)
    spans = _template_date_spans(source)
    if not spans:
        return
    without_invalid = source
    for start, end in reversed(spans):
        without_invalid = without_invalid[:start] + " " * (end-start) + without_invalid[end:]
    normalized = without_invalid.translate(_DATE_DIGITS)
    has_other_date = bool(_DATE_TOKEN.search(normalized))
    has_duration = bool(re.search(r"\d+\s*(?:يوم|يوما|أيام|ايام|أسبوع|اسبوع|شهر|أشهر|سنة|سنوات)", normalized))
    if has_other_date or has_duration:
        return
    delivery["value"] = "بعبارة عامة"
    delivery["template_date"] = True
    delivery["review_note"] = "التاريخ المذكور غير صالح أو غير مكتمل؛ لا يُعتمد موعد تسليم محددًا."
    if not evidence:
        delivery["evidence"] = source
    from extraction.time.code.extract import ENGINE
    contract = {"contract_id": result.get("contract_id", ""), "clauses": [
        {"id": u.get("unit_id"), "text": u.get("text", "")}
        for u in units if "TIME" in (u.get("categories") or [])]}
    result["risks"] = ENGINE.run_risks(fields, contract)


def _apply_change_condition(analysis: list[dict], units: list[dict]) -> None:
    """SCOPE-R05 (open phrase allowing scope expansion) is not presented as established when the contract also
    requires a written or bilateral agreement for changes: both clauses are shown and the finding needs review."""
    for entry in analysis:
        if entry.get("category") != "SCOPE":
            continue
        for risk in entry.get("risks", []):
            if risk.get("risk_id") != "SCOPE-R05" or not risk.get("found"):
                continue
            hit = _change_condition(risk, units)
            if not hit:
                continue
            clause_id, sentence = hit
            risk["status"] = "يحتاج مراجعة"
            risk["kind"] = "تنبيه"  # mitigated by a written/bilateral-change condition, not established unilateral expansion
            risk["needs_review"] = True
            risk["context_clause"] = clause_id
            risk["context_quote"] = sentence[:240]
            risk["context_note"] = (f"في البند {clause_id} ما يربط التغيير أو الأعمال الجديدة بالاتفاق أو المراسلات الرسمية؛ "
                                    "اقرأه مع بند التوسيع قبل اعتبار التوسيع حقًا منفردًا.")


def apply_contract_context(analysis: list[dict], units: list[dict], clauses: list[dict] | None = None) -> list[dict]:
    _apply_change_condition(analysis, units)

    for entry in analysis:
        if entry.get("category") != "LAW":
            continue
        forum = next((field for field in entry.get("fields", []) if field.get("key") == "forum"), None)
        if not forum or "خيارات غير محسومة" not in str(forum.get("value", "")):
            continue
        for risk in entry.get("risks", []):
            if risk.get("risk_id") == "LAW-R03" and risk.get("found"):
                evidence = str(forum.get("evidence") or "").strip()
                if evidence and evidence not in risk.get("quotes", []):
                    risk.setdefault("quotes", []).append(evidence)
                clause = forum.get("clause")
                if clause and clause not in risk.get("clauses", []):
                    risk.setdefault("clauses", []).append(clause)
    return analysis


# A risk that fires both when a condition is missing and when it is stated too vaguely. The second case is shown
# with its own name, the vague wording as the quote, and basis "unclear", so the reader can tell
# «not in the contract» from «in the contract but unclear».
#   risk id: (field the answer comes from, the values that mean «stated but vague», name when vague)
BASIS_RULES = {
    "SCOPE-R02": ("acceptance", {"بعبارة عامة"}, "تعريف «الانتهاء/القبول» موجود لكنه عام وغير واضح"),
    "TIME-R01": ("delivery", {"بعبارة عامة"}, "موعد الإنجاز مذكور بعبارة عامة بلا رقم أو تاريخ"),
    "END-R03": ("termination_distinction", {"غير واضح"}, "التمييز بين الإنهاء لسبب ودون سبب غير واضح"),
}
PAY_VAGUE_NAME = "موعد الاستحقاق مذكور بعبارة عامة بلا مدة"


def mark_basis(entry: dict, result: dict | None, units: list[dict]) -> None:
    """Sets basis on every found risk: "clause" (rests on a quoted clause), "unclear" (stated but vague) or
    "absent" (the contract has no condition for it)."""
    from extraction.common.evidence import found as quote_found

    fields = (result or {}).get("fields") or {}
    source = "\n".join(str(u.get("text") or "") for u in units)
    for risk in entry.get("risks", []):
        if not risk.get("found"):
            continue
        rule = BASIS_RULES.get(risk.get("risk_id"))
        vague = False
        if rule:
            key, values, name = rule
            if risk.get("risk_id") == "TIME-R01" and (fields.get("delivery") or {}).get("template_date"):
                name = "موعد التسليم يتضمن تاريخًا نموذجيًا غير مكتمل"
            field = fields.get(key) if isinstance(fields.get(key), dict) else {}
            if field.get("value") in values:
                vague, risk["name"] = True, name
                quote = str(field.get("evidence") or "").strip()
                if quote and quote_found(quote, source) and quote not in risk.setdefault("quotes", []):
                    risk["quotes"].append(quote)
                    if field.get("clause") and field["clause"] not in risk.setdefault("clauses", []):
                        risk["clauses"].append(field["clause"])
        elif risk.get("risk_id") == "PAY-R1":
            from extraction.pay.code.risks import GEN_T, NOTM
            relevant = [i for i in fields.get("installments") or []
                        if set(i.get("triggers") or []) <= {GEN_T, NOTM} and i.get("days") in (None, "")]
            if relevant and all(set(i.get("triggers") or []) == {GEN_T} for i in relevant):
                vague, risk["name"] = True, PAY_VAGUE_NAME
        risk["basis"] = "unclear" if vague else ("clause" if risk.get("quotes") or risk.get("clauses") else "absent")


# Display-only potential impacts; detection rules and evidence remain unchanged.
_RISK_IMPACTS = {'SCOPE-R01': 'قد يصعب تحديد حجم العمل المتفق عليه وتقدير الوقت والتكلفة.', 'SCOPE-R02': 'قد يصعب تحديد متى يعد العمل مكتملًا ومقبولًا، مما قد يؤخر الاعتماد أو المستحقات.', 'SCOPE-R03': 'قد يصعب التمييز بين العمل المتفق عليه والطلبات الخارجة عن نطاقه.', 'SCOPE-R04': 'ينبغي مراجعة الملحق للتأكد من حدود العمل والمخرجات قبل الالتزام بها.', 'SCOPE-R05': 'قد تزيد الطلبات أو الجهد المطلوب؛ وتجب مراعاة أي شروط أخرى تنظم التغيير.', 'SCOPE-R06': 'قد يصعب توقع موعد الاعتماد إذا لم يستند القبول إلى معايير قابلة للقياس.', 'PAY-R1': 'قد يصعب تحديد متى تصبح الدفعة مستحقة والتخطيط للتدفقات النقدية.', 'PAY-R1B': 'قد يتأخر السداد بعد تحقق الحدث لعدم وضوح المهلة التالية له.', 'PAY-R2': 'قد يتأخر حصول مقدم الخدمة على المقابل بسبب حدث لا يتحكم فيه.', 'PAY-R3': 'قد تتأخر الموافقة وما يرتبط بها من دفعات دون موعد واضح للرد.', 'PAY-R4': 'قد ينشأ خلاف حول قيمة المقابل المستحق للعمل.', 'PAY-R5': 'قد يصعب تحديد الإجراءات التعاقدية المتاحة عند تأخر العميل في السداد.', 'PAY-R6': 'قد يتأثر صافي المستحقات بسبب خصومات أو مبالغ محجوزة دون ضوابط واضحة.', 'PAY-R7': 'قد تزيد تكلفة تنفيذ الخدمة على مقدمها؛ ينبغي مراعاة المصاريف عند تقدير المقابل.', 'PAY-R8': 'قد ينشأ خلاف حول ما إذا كانت الضريبة تضاف إلى المقابل أو تدخل ضمنه.', 'TIME-R01': 'قد يصعب تحديد موعد التسليم وتقييم الالتزام به.', 'TIME-R02': 'قد يظل مقدم الخدمة مطالبًا بالموعد الأصلي رغم تأخر العميل في تنفيذ التزاماته.', 'TIME-R03': 'قد يصعب تحديد بداية احتساب مدة التنفيذ.', 'CHG-R01': 'قد يتحمل مقدم الخدمة جهدًا إضافيًا دون مقابل مستقل.', 'CHG-R02': 'قد يصعب تقدير عدد التعديلات والوقت اللازم لها.', 'CHG-R03': 'قد ينشأ خلاف حول مقابل العمل الإضافي وطريقة اعتماده.', 'CHG-R04': 'قد تتغير الالتزامات دون اتفاق مشترك واضح.', 'CLIENT-R1': 'قد يصعب تحديد المعلومات أو الدعم المطلوب من العميل ومتى يجب توفيره.', 'CLIENT-R2': 'قد يتأخر اعتماد المخرجات دون موعد واضح للرد.', 'CLIENT-R3': 'قد يتحمل مقدم الخدمة تبعات تأخير لم يكن سببه من جانبه.', 'END-R01': 'قد ينتهي العقد قبل حصول مقدم الخدمة على مقابل العمل الذي أنجزه.', 'END-R02': 'قد يصعب التخطيط لإيقاف العمل وترتيب الالتزامات عند الإنهاء.', 'END-R03': 'قد يصعب تحديد الإجراءات والآثار المترتبة على كل نوع من الإنهاء.', 'CONF-R1': 'ينبغي مراجعة مدى حماية معلومات مقدم الخدمة إذا كان الالتزام بالسرية واقعًا عليه وحده.', 'CONF-R2': 'قد يصعب تحديد متى ينتهي الالتزام بالسرية بعد انتهاء العقد.', 'CONF-R3': 'قد يقيّد الحظر مشاركة المعلومات اللازمة للتنفيذ أو الإفصاح المطلوب؛ ينبغي مراجعة الاستثناءات.', 'IP-R1': 'قد تنتقل ملكية المخرجات قبل ضمان سداد كامل المقابل.', 'IP-R2': 'قد ينشأ خلاف حول حقوق مقدم الخدمة في الأدوات أو الأعمال التي كانت مملوكة له سابقًا.', 'IP-R3': 'قد يحد الشرط من قدرة مقدم الخدمة على عرض أعماله السابقة للعملاء المحتملين.', 'REL-R1': 'قد تختلف الالتزامات المرتبطة بعلاقة العمل عن تلك المرتبطة بتقديم خدمة مستقلة.', 'REL-R2': 'قد تترتب التزامات عند ممارسة صلاحية إلزام العميل؛ ينبغي مراجعة حدودها.', 'REL-R3': 'قد يحد الشرط من فرص مقدم الخدمة في العمل مع عملاء آخرين.', 'LAW-R01': 'قد يصعب توقع القواعد التي ستطبق عند نشوء خلاف.', 'LAW-R02': 'قد تزيد صعوبة أو تكلفة التعامل مع قانون أو جهة أجنبية.', 'LAW-R03': 'قد ينشأ خلاف حول الجهة التي ينبغي اللجوء إليها.', 'DISP-R01': 'قد يتأخر حسم النزاع بسبب عدم وضوح الجهة التي تفصل فيه.', 'DISP-R02': 'قد يصعب بدء إجراءات التحكيم دون آلية واضحة لتشكيل الهيئة أو اختيار المؤسسة.', 'DISP-R03': 'قد ينشأ خلاف حول اختيار القضاء أو التحكيم قبل بحث موضوع النزاع.', 'COPY-R01': 'قد ينشأ خلاف حول النص المعتمد عند اختلاف المعنى بين اللغات.', 'COPY-R02': 'قد يصعب إثبات الالتزامات المتفق عليها إذا اختلف محتوى النسخ.', 'COPY-R03': 'قد يصعب التحقق من أن النسخة المعدلة تعكس اتفاق جميع الأطراف.', 'LIAB-R01': 'قد يتأثر حق المطالبة بالتعويض؛ ينبغي مراجعة نطاق الإسقاط والحالات التي يشملها.', 'LIAB-R02': 'قد لا تكفي المهلة لجمع المعلومات والمستندات اللازمة للمطالبة.', 'LIAB-R03': 'قد يفقد الطرف المعني إمكانية المطالبة بالتعويض وفق الشرط إذا فاتته المهلة.', 'X-1': 'قد يفقد مقدم الخدمة السيطرة على المخرجات قبل استلام كامل أجره.', 'X-2': 'قد ينتهي العمل دون ضمان مقابل الجزء المنجز.', 'X-3': 'قد تزيد تكلفة العمل دون مقابل إضافي محدد.', 'X-4': 'قد يتحمل مقدم الخدمة غرامة رغم أن التأخير مرتبط بالعميل.', 'X-5': 'قد يتأخر الفصل في النزاع بسبب تعارض المسارات المذكورة.'}


# Specific absence descriptions, only for findings already marked absent.
_ABSENCE_DESCRIPTIONS = {
    "PAY-R5": "لم نجد في البنود المحللة شرطًا يحدد أثر التأخر في السداد.",
    "TIME-R02": "لم نجد في البنود المحللة شرطًا يتيح تمديد مدة التنفيذ عند تأخر العميل.",
    "CHG-R02": "لم نجد في البنود المحللة تحديدًا لعدد جولات التعديل.",
    "CHG-R03": "لم نجد في البنود المحللة شرطًا ينظم العمل الإضافي.",
}


def explain_risks(analysis: list[dict]) -> list[dict]:
    """Adds why (what the finding rests on) and review_reason (why it is not shown as established) to found risks."""
    for entry in analysis:
        for risk in entry.get("risks", []):
            if not risk.get("found"):
                continue
            basis = risk.get("basis") or ("clause" if risk.get("quotes") or risk.get("clauses") else "absent")
            risk["basis"] = basis
            if risk.get("risk_id") == "PAY-R1B":
                risk["name"] = "استحقاق الدفعة مرتبط بحدث دون تحديد مهلة للسداد"
            where = "، ".join(str(c) for c in risk.get("clauses") or [])
            risk["why"] = {
                "absent": _ABSENCE_DESCRIPTIONS.get(risk.get("risk_id"), "لم نجد في البنود المحللة شرطًا يعالج هذه النقطة؛ وهذا نقص محتمل وليس اقتباسًا من العقد."),
                "unclear": "العقد يذكر هذه النقطة لكن بصياغة عامة أو غير محددة (انظر النص المقتبس)، فيصعب تطبيقها أو الاحتجاج بها.",
                "clause": f"استندنا إلى النص المقتبس من {'البند ' + where if where else 'العقد'}.",
            }[basis]
            impact = _RISK_IMPACTS.get(risk.get("risk_id"))
            if impact:
                risk["why"] += " " + impact
            if basis == "absent" and risk.get("risk_id") in _ABSENCE_DESCRIPTIONS:
                risk["why"] += " (هذا استنتاج من غياب الشرط، وليس اقتباسًا من العقد.)"
            if risk.get("needs_review"):
                risk["review_reason"] = risk.get("context_note") or (
                    "لم نجد الاقتباس الذي استند إليه التحليل حرفيًا في نص العقد، فلا تعتبر النتيجة مؤكدة قبل مراجعتها.")
    return analysis


def link_blanks(analysis: list[dict] | None, unfilled: list[dict] | None) -> None:
    """Connects unfilled fields to the findings about the same clause, in both directions, so a blank amount or
    date is read together with the risk it causes."""
    by_unit = {str(b.get("unit_id")): b for b in unfilled or []}
    for entry in analysis or []:
        for risk in entry.get("risks", []):
            if not risk.get("found"):
                continue
            ids = [str(c) for c in risk.get("clauses") or [] if str(c) in by_unit]
            if not ids:
                continue
            risk["related_blanks"] = ids
            for c in ids:
                related = by_unit[c].setdefault("related_risks", [])
                if all(r["risk_id"] != risk["risk_id"] for r in related):
                    related.append({"risk_id": risk["risk_id"], "name": risk.get("name")})


def reconcile_categories(units: list[dict]) -> None:
    import re

    for unit in units:
        text = str(unit.get("text") or "")
        normalized = re.sub(r"[\u064b-\u065f\u0670]", "", text)
        normalized = normalized.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
        # Explicit scope headings and concrete service deliverables provide context
        # lost when the classifier sees an isolated list item. Keep other labels.
        title = _fold(unit.get("title") or "").strip()
        scope_heading = re.fullmatch(r"(?:الماده\s+[^:：]+[:：]\s*)?(?:نطاق العمل|نطاق الخدمات|نطاق الاعمال)", title)
        body = _fold(text).strip()
        action = re.match(r"^(?:[-–•]\s*|\d+\s*[-.)]\s*)?(?:تصميم|اعداد|تطوير|تنفيذ|تسليم|انشاء|تقديم|انتاج|ترجمه|برمجه)\s+\S", body)
        if scope_heading and action and not re.match(r"^(?:تقديم|تسليم|اعداد)\s+(?:العميل|الطرف|المستفيد)\b", body):
            labels = list(unit.get("categories") or [])
            labels = [label for label in labels if label != "OTHER"]
            if "SCOPE" not in labels:
                labels.append("SCOPE")
            # Only remove CLIENT for a bare deliverable under an explicit scope
            # heading when no client/party or approval obligation is mentioned.
            if re.match(r"^تسليم\s+(?:الملفات|المخرجات|التصاميم)\b", body) and not re.search(r"العميل|الطرف|المستفيد|صاحب العمل|اعتماد|موافقه|استلام|مراجعه", body):
                labels = [label for label in labels if label != "CLIENT"]
            unit["categories"] = labels
        # Conservative recovery: only otherwise-unclassified explicit service obligations.
        # Do not override a substantive classifier label or infer scope from generic duties.
        labels = unit.get("categories") or []
        if set(labels) == {"OTHER"} and re.match(
            r"^(?:[-–•]\s*|\d+\s*[-.)]\s*)?(?:يلتزم|يتعهد)\s+"
            r"(?:الطرف\s+(?:الاول|الثاني)|مقدم\s+الخدمه|المتعاقد)\s+"
            r"ب(?:الترجمه\s+(?:الفوريه|التحريريه)|تصميم\s+(?:موقع|واجهه|شعار)|"
            r"تطوير\s+(?:موقع|تطبيق|نظام)|اعداد\s+(?:محتوى|تصاميم))(?=\s|[.،؛]|$)", body
        ):
            unit["categories"] = ["SCOPE"]
        termination = re.search(r"(?:يجوز|يحق|له الحق|يمكن)\s+(?:ل[اأإ]ي|لكل|لأحد|لاحد|للطرف|لأي)\s*طرف[^.؛\n]{0,110}?(?:انهاء|فسخ)\s+العقد", normalized)
        notice = re.search(r"(?:اشعار|اخطار)\s+(?:كتابي|مكتوب)[^.؛\n]{0,80}?\(?\s*(?:\d+|سبع|ثلاث|خمسة|خمسه|عشر)\s*\)?\s*(?:ايام|يوم)", normalized)
        if termination and notice:
            labels = list(unit.get("categories") or [])
            if "END" not in labels:
                labels = [label for label in labels if label != "OTHER"]
                labels.append("END")
                unit["categories"] = labels


def _approval_notice(units: list[dict]) -> tuple[str, str, int] | None:
    import re

    for unit in units:
        if "CLIENT" not in (unit.get("categories") or []):
            continue
        text = str(unit.get("text") or "")
        normalized = re.sub(r"[\u064b-\u065f\u0670]", "", text)
        normalized = normalized.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
        pattern = (r"(?:اعتماد|الموافقه|الموافقة|ابداء\s+الملاحظات|إبداء\s+الملاحظات)"
                   r"[^.؛\n]{0,110}?(?:خلال|في\s+مده|في\s+مدة)\s*\(?\s*(\d{1,2}|ثلاثة|ثلاث|سبعة|سبع)\s*\)?\s*(?:ايام|أيام|يوم)")
        match = re.search(pattern, normalized)
        if not match:
            continue
        days_text = match.group(1)
        days = int(days_text) if days_text.isdigit() else (3 if days_text.startswith("ثلاث") else 7)
        if not 1 <= days <= 60:
            continue
        evidence = text[match.start():match.end()]
        return str(unit.get("unit_id") or ""), evidence, days
    return None


def missing_categories(units: list[dict]) -> list[dict]:
    """Important categories that no classified unit belongs to."""
    found = {c for u in units for c in (u.get("categories") or [])}
    return [{"category": code, "name": name} for code, name in IMPORTANT.items() if code not in found]


def extraction_configured() -> bool:
    key = (os.getenv("OPENAI_API_KEY") or "").strip()
    return bool(key) and key.isascii() and " " not in key and key != "KEY_HERE"


def run_extraction(contract_id: str, units: list[dict], **kw) -> dict:
    """{category: result} for every category registered in extraction/registry.py.
    Each unit is sent with its Arabic text and its predicted categories (never reference labels)."""
    from extraction import registry
    clauses = [{"id": u["unit_id"], "text": u["text"], "labels": u["categories"]}
               for u in units if u.get("categories")]
    results = registry.run_contract(contract_id, clauses, **kw)
    _normalize_template_deadline(results, units)
    notice = _approval_notice(units)
    pay = results.get("PAY") or {}
    fields = pay.get("fields")
    if notice and isinstance(fields, dict) and not pay.get("error"):
        from extraction.pay.code.extract import GENERAL_KEYS
        from extraction.pay.code.risks import APPR, run_risks
        if (any(APPR in (item.get("triggers") or []) for item in fields.get("installments") or [])
                and fields.get("approval_response", {}).get("value") == "لا شي"):
            clause, evidence, days = notice
            fields["approval_response"] = {"value": "مدة محددة للرد", "evidence": evidence, "clause": clause}
            fields["approval_days"] = {"value": days, "evidence": evidence, "clause": clause}
            source = "\n".join(str(unit.get("text") or "") for unit in units if "PAY" in (unit.get("categories") or []))
            source += "\n" + evidence
            pay["risks"] = run_risks(fields, source, GENERAL_KEYS)
    return results


def build_analysis(units: list[dict], results: dict | None, clauses: list[dict] | None = None, *, provider: str | None = None) -> list[dict]:
    """One entry per category that has clauses in the contract or a registered extraction module.

    status: ok          extraction succeeded (fields, lists, risks filled)
            pending     the category has clauses but no extraction module yet
            no_clauses  the category has a module but no clause in the contract
            unavailable extraction did not run (not configured or failed as a whole)
            error       extraction of this category failed
    """
    from extraction import cross_clause, registry
    from extraction.common import display
    from extraction.cross_clause import roles
    from extraction.cross_clause.resolve import settled

    unit_ids: dict[str, list[str]] = {}
    for u in units:
        for code in u.get("categories") or []:
            unit_ids.setdefault(code, []).append(u["unit_id"])

    texts = {str(u["unit_id"]): u.get("text") or "" for u in units}
    results = roles.apply(results, provider, unit_ids, texts) if results else results
    resolved = settled(results, units, texts) if results else {}
    shared = cross_clause.evaluate(results, texts, absent=set(registry.CATEGORIES) - set(unit_ids), provider=provider) if results else []

    analysis = []
    for code, name in CATEGORY_NAMES.items():
        ids = unit_ids.get(code, [])
        registered = code in registry.CATEGORIES
        if not ids and not registered:
            continue
        entry = {"category": code, "name": name, "important": code in IMPORTANT, "unit_ids": ids,
                 "status": "", "fields": [], "lists": [], "risks": []}
        if not registered:
            entry["status"] = "pending"
        elif not ids:
            entry["status"] = "no_clauses"
        elif results is None:
            entry["status"] = "unavailable"
        else:
            result = results.get(code) or {}
            if result.get("error") or result.get("fields") is None:
                entry["status"] = "error"
            else:
                entry.update(display.build(result, registry.spec_of(code)), status="ok")
                _withdraw_settled(entry, resolved)
                entry["risks"] += display.build_risks([r for r in shared if r["category"] == code])
                mark_basis(entry, result, units)
        analysis.append(entry)
    return explain_risks(hide_covered(apply_contract_context(analysis, units, clauses)))


def _withdraw_settled(entry: dict, resolved: dict[str, dict]) -> None:
    """Moves the found risks that another category settles from "risks" to "resolved"."""
    kept, settled_here = [], []
    for r in entry["risks"]:
        by = resolved.get(r["risk_id"])
        if r["found"] and by:
            settled_here.append({"risk_id": r["risk_id"], "name": r["name"], "resolved_by": by})
        else:
            kept.append(r)
    entry["risks"] = kept
    if settled_here:
        entry["resolved"] = settled_here
