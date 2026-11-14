"""تصحيحات بالكود على جواب النموذج قبل قواعد الأخطار — أشياء مضمونة ما نعتمد فيها على التزام النموذج.

1. دفعة وحدة بدون مبلغ ولا نسبة، والمبلغ مقطوع ← مبلغها هو المبلغ الإجمالي.
   (التعليمات تطلب هذا، بس النموذج أحيانًا يتركه فاضي — S01 و S17 في تجربة v2.)
   ما ينطبق على الأجر بالزيارة أو الساعة أو الشهر، لأن المبلغ هناك معدل مو إجمالي.

الدالة ما تغيّر الجواب الأصلي، ترجع نسخة. وتشتغل أكثر من مرة بنفس النتيجة.
"""
from __future__ import annotations

import copy
import re

LUMP_SUM = "مبلغ مقطوع"
SAUDI_RIYAL_RE = re.compile(r"(?<![\w\u0600-\u06FF])(?:ريال(?:اً|ا|ات)?|ر\s*\.\s*س)(?![\w\u0600-\u06FF])")
OTHER_CURRENCY_RE = re.compile(r"دولار|درهم|دينار|يورو|جنيه|روبية|ليرة|ريال\s+(?:قطري|عماني|يمني|إيراني|ايراني)")


def postprocess(out: dict, source_text: str = "") -> dict:
    out = copy.deepcopy(out)
    inst = out.get("installments") or []
    total = out.get("total_amount", {}).get("value")
    if (len(inst) == 1 and out.get("pricing_basis", {}).get("value") == LUMP_SUM and total is not None
            and inst[0].get("amount") is None and inst[0].get("percent") is None):
        inst[0]["amount"] = total
    currency = out.get("currency")
    if isinstance(currency, dict) and currency.get("value") != "ريال سعودي":
        evidence = currency.get("evidence") or ""
        if (evidence and evidence in source_text and SAUDI_RIYAL_RE.search(evidence)
                and not OTHER_CURRENCY_RE.search(evidence)):
            currency["value"] = "ريال سعودي"
    return out
