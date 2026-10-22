"""شكل مخرج الأخطار الموحد لكل الفئات.

    {"risk_id": "PAY-R1",
     "name": "غياب موعد استحقاق",
     "kind": "خطر" | "تنبيه" | "فحص",
     "status": "موجود" | "غير موجود" | "يحتاج مراجعة",
     "clauses": ["D01-005"],
     "evidence": "العبارة من النص"}

«يحتاج مراجعة» = القاعدة انطبقت لكن الدليل اللي نقله النموذج مو موجود في النص.
"""
from __future__ import annotations

PRESENT = "موجود"
ABSENT = "غير موجود"
REVIEW = "يحتاج مراجعة"


def risk(risk_id: str, name: str, kind: str, fired: bool, evidence_ok: bool = True,
         clauses: list[str] | None = None, evidence: str = "") -> dict:
    status = ABSENT if not fired else (PRESENT if evidence_ok else REVIEW)
    return {
        "risk_id": risk_id,
        "name": name,
        "kind": kind,
        "status": status,
        "clauses": [c for c in (clauses or []) if c] if fired else [],
        "evidence": evidence if fired else "",
    }
