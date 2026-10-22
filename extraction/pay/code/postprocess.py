"""تصحيحات بالكود على جواب النموذج قبل قواعد الأخطار — أشياء مضمونة ما نعتمد فيها على التزام النموذج.

1. دفعة وحدة بدون مبلغ ولا نسبة، والمبلغ مقطوع ← مبلغها هو المبلغ الإجمالي.
   (التعليمات تطلب هذا، بس النموذج أحيانًا يتركه فاضي — S01 و S17 في تجربة v2.)
   ما ينطبق على الأجر بالزيارة أو الساعة أو الشهر، لأن المبلغ هناك معدل مو إجمالي.

الدالة ما تغيّر الجواب الأصلي، ترجع نسخة. وتشتغل أكثر من مرة بنفس النتيجة.
"""
from __future__ import annotations

import copy

LUMP_SUM = "مبلغ مقطوع"


def postprocess(out: dict) -> dict:
    out = copy.deepcopy(out)
    inst = out.get("installments") or []
    total = out.get("total_amount", {}).get("value")
    if (len(inst) == 1 and out.get("pricing_basis", {}).get("value") == LUMP_SUM and total is not None
            and inst[0].get("amount") is None and inst[0].get("percent") is None):
        inst[0]["amount"] = total
    return out
