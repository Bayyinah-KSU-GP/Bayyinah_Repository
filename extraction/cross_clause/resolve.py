"""Absence risks that another category answers.

A category sees only its own clauses, so «not stated» means «not stated in this category's clauses». When another
category's answer states the missing information, with a quote found in the contract, the risk is withdrawn and
the answer that settles it is recorded. These checks read answers that are already extracted (no extra request).

    PAY-R3    payment after the client's approval with no response period
              settled by CLIENT client_approval = «مهلة محددة»
    TIME-R02  no extension when the client is late
              settled by CLIENT client_delay = «تمديد أو تعديل المواعيد صراحة»
    DISP-R01  no binding forum after amicable settlement
              settled by LAW forum naming courts or arbitration (and no open options)
    LAW-R03   no competent forum (when LAW names none)
              settled by DISP dispute_forum = «القضاء» or «التحكيم», with forum_selection = «محسوم»
    TIME-R01  no completion date
              settled when a SCOPE or TIME clause says the service is provided on request, and TIME did not find
              a single or staged delivery (the rule already excludes continuous services)
"""
from __future__ import annotations

import re

from extraction.common.evidence import found, norm

LAW_FORUMS = ("محاكم أو جهات قضائية سعودية", "تحكيم", "محاكم أو جهات خارج المملكة")
LAW_UNRESOLVED = "خيارات غير محسومة"
DELIVERIES_FOUND = ("تسليم واحد", "أكثر من تسليم أو مراحل")

# «عند الطلب»، «متى ما طلب»، «كلما طلب»، «بناءً على طلب»، «حسب الطلب» (matched after normalization)
ON_REQUEST = re.compile(r"\b(?:عند|حين|متي|كلما)\s+(?:ما\s+)?(?:طلب|يطلب|تطلب|طلبه|طلبت|الطلب|الحاجه)\b"
                        r"|\bبناء\s+علي\s+(?:طلب|الطلب)\b|\bحسب\s+الطلب\b")
SENTENCE_END = re.compile(r"[.؛;\n]+")


def _answer(results: dict, cat: str, key: str) -> dict | None:
    r = results.get(cat)
    if not isinstance(r, dict) or r.get("error") or not isinstance(r.get("fields"), dict):
        return None
    a = r["fields"].get(key)
    return a if isinstance(a, dict) else None


def _quoted(answer: dict | None, clause_texts: dict[str, str]) -> bool:
    return bool(answer) and found(answer.get("evidence") or "", clause_texts.get(str(answer.get("clause") or ""), ""))


def _by(cat: str, answer: dict) -> dict:
    return {"category": cat, "clause": answer.get("clause") or "", "evidence": str(answer.get("evidence") or "").strip()}


def _on_request(units: list[dict]) -> dict | None:
    """The first SCOPE or TIME sentence that says the service is provided on request."""
    for u in units:
        if not {"SCOPE", "TIME"} & set(u.get("categories") or []):
            continue
        for sentence in SENTENCE_END.split(str(u.get("text") or "")):
            if ON_REQUEST.search(norm(sentence)):
                return {"category": "SCOPE" if "SCOPE" in u["categories"] else "TIME",
                        "clause": u.get("unit_id") or "", "evidence": sentence.strip()}
    return None


def settled(results: dict, units: list[dict], clause_texts: dict[str, str]) -> dict[str, dict]:
    """{risk id: the answer that settles it} for the found risks that another category settles."""
    found_ids = {r.get("risk_id") for res in (results or {}).values() if isinstance(res, dict)
                 for r in res.get("risks") or [] if r.get("status") in ("موجود", "يحتاج مراجعة")}
    out: dict[str, dict] = {}

    approval = _answer(results, "CLIENT", "client_approval")
    if "PAY-R3" in found_ids and approval and approval.get("value") == "مهلة محددة" and _quoted(approval, clause_texts):
        out["PAY-R3"] = _by("CLIENT", approval)

    delay = _answer(results, "CLIENT", "client_delay")
    if ("TIME-R02" in found_ids and delay and delay.get("value") == "تمديد أو تعديل المواعيد صراحة"
            and _quoted(delay, clause_texts)):
        out["TIME-R02"] = _by("CLIENT", delay)

    law_forum = _answer(results, "LAW", "forum")
    forums = (law_forum or {}).get("value") or []
    forums = [forums] if isinstance(forums, str) else forums
    if ("DISP-R01" in found_ids and any(f in LAW_FORUMS for f in forums) and LAW_UNRESOLVED not in forums
            and _quoted(law_forum, clause_texts)):
        out["DISP-R01"] = _by("LAW", law_forum)

    disp_forum, selection = _answer(results, "DISP", "dispute_forum"), _answer(results, "DISP", "forum_selection")
    if ("LAW-R03" in found_ids and not forums and disp_forum and disp_forum.get("value") in ("القضاء", "التحكيم")
            and (selection or {}).get("value") == "محسوم" and _quoted(disp_forum, clause_texts)):
        out["LAW-R03"] = _by("DISP", disp_forum)

    deliveries = (_answer(results, "TIME", "delivery_count") or {}).get("value")
    if "TIME-R01" in found_ids and deliveries not in DELIVERIES_FOUND:
        on_request = _on_request(units)
        if on_request:
            out["TIME-R01"] = on_request
    return out
