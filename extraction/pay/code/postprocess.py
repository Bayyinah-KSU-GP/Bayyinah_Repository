"""Deterministic corrections of the model answer before the risk rules, for cases the rules must not depend on.

1. A single installment with no amount or percentage, and a lump-sum price: its amount is the total.
   (The prompt asks for this, but the model sometimes leaves it empty: S01 and S17 in the v2 experiment.)
   Not applied to pay per visit, hour or month, where the amount is a rate, not a total.
2. The currency answer is not «ريال سعودي» but its quote, found in the text, names the riyal («ريال», «ر.س»)
   and no other currency: the currency is the Saudi riyal.

The function returns a corrected copy and gives the same result when applied again.
"""
from __future__ import annotations

import copy
import re

from extraction.common.display import format_value

LUMP_SUM = "مبلغ مقطوع"
EMPTY_TOTAL = "فاضي أو أصفار"
FROM_PERCENT = "محسوب من النسبة"
# Template amounts such as 000,000 / ٠٠٠٬٠٠٠ are an unfilled field, not an agreed price
PLACEHOLDER_AMOUNT_RE = re.compile(r"(?<![\d٠-٩])[0٠]{2,3}\s*[,،٫٬.]\s*[0٠]{3}(?![\d٠-٩])")
SAUDI_RIYAL_RE = re.compile(r"(?<![\w\u0600-\u06FF])(?:ريال(?:اً|ا|ات)?|ر\s*\.\s*س)(?![\w\u0600-\u06FF])")
OTHER_CURRENCY_RE = re.compile(r"دولار|درهم|دينار|يورو|جنيه|روبية|ليرة|ريال\s+(?:قطري|عماني|يمني|إيراني|ايراني)")


def _number(value):
    try:
        return float(str(value).replace(",", "")) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def postprocess(out: dict, source_text: str = "") -> dict:
    out = copy.deepcopy(out)
    inst = out.get("installments") or []
    status = out.get("total_status")
    amount = out.get("total_amount") or {}
    if isinstance(status, dict) and isinstance(amount, dict):
        evidence = f"{amount.get('evidence') or ''} {status.get('evidence') or ''}"
        try:
            zero = amount.get("value") not in (None, "") and float(str(amount.get("value")).replace(",", "")) == 0
        except (TypeError, ValueError):
            zero = False
        template = bool(PLACEHOLDER_AMOUNT_RE.search(evidence))
        if status.get("value") == EMPTY_TOTAL or (zero and template) or template:
            status["value"] = EMPTY_TOTAL
            # A template 000,000 is not an agreed price of zero.
            amount["value"] = None
            amount["review_note"] = "المبلغ خانة نموذجية غير معبأة، وليس صفرًا متفقًا عليه."
            for item in inst:
                if isinstance(item, dict) and item.get("amount") == 0:
                    item["amount"] = None
    total = amount.get("value")
    if (len(inst) == 1 and out.get("pricing_basis", {}).get("value") == LUMP_SUM and total is not None
            and inst[0].get("amount") is None and inst[0].get("percent") is None):
        inst[0]["amount"] = total
    # Display-only computed amounts from the latest extraction bundle. Never replace source amount.
    # Do not compute from placeholder or missing totals.
    total_number = _number(total)
    if out.get("pricing_basis", {}).get("value") == LUMP_SUM and total_number and total_number > 0:
        for item in inst:
            if not isinstance(item, dict):
                continue
            pct = _number(item.get("percent"))
            if _number(item.get("amount")) is None and pct is not None and 0 <= pct <= 100:
                item["amount_from_percent"] = f"{format_value(total_number * pct / 100)} ({FROM_PERCENT})"
    currency = out.get("currency")
    if isinstance(currency, dict) and currency.get("value") != "ريال سعودي":
        evidence = currency.get("evidence") or ""
        if (evidence and evidence in source_text and SAUDI_RIYAL_RE.search(evidence)
                and not OTHER_CURRENCY_RE.search(evidence)):
            currency["value"] = "ريال سعودي"
    return out
