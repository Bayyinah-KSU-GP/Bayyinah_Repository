"""قواعد الأخطار لفئتك — الكود يطبقها على الخيارات، مو النموذج.

كل خطر: رمز داخلي ← (المعرّف الثابت، الاسم بالعربي، النوع: خطر/تنبيه/فحص)
المعرّف الثابت يكون بصيغة <الفئة>-R<رقم> ولا يتغير بعدين (الربط بالتاكسونومي في ids.py).
"""
from __future__ import annotations

from extraction.common.evidence import found
from extraction.common.risk_types import risk

RISKS = {
    "R1": ("XXX-R1", "اسم الخطر بالعربي", "خطر"),
}


def evaluate(d: dict) -> dict[str, bool]:
    """d = {key: value}. يرجع لكل خطر: انطبق أو لا. نفس الدالة تشتغل على الإجابات المرجعية."""
    return {
        "R1": d["example_status"] == "لا",
    }


# أي حقل يعتمد عليه كل خطر — عشان نتحقق إن دليله موجود فعلًا في النص
RISK_FIELD = {"R1": "example_status"}


def run_risks(out: dict, source_text: str) -> list[dict]:
    d = {k: v["value"] for k, v in out.items()}
    fired = evaluate(d)
    result = []
    for code, (rid, name, kind) in RISKS.items():
        f = out[RISK_FIELD[code]]
        ok = found(f["evidence"], source_text) if f["evidence"] else True
        result.append(risk(rid, name, kind, fired[code], ok, [f["clause"]], f["evidence"]))
    return result
