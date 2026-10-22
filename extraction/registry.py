"""سجل الفئات: نقطة الدمج الوحيدة بين التصنيف والاستخراج.

كل فئة تضيف سطرًا هنا لما تجهز. الدالة run_contract تاخذ بنود العقد مع تصنيفها،
وتجمع بنود كل فئة، وتشغّل استخراجها، وترجع النتائج كلها بالشكل الموحد.
"""
from __future__ import annotations

from importlib import import_module

# رمز الفئة ← مسار الموديول اللي فيه extract(contract)
CATEGORIES: dict[str, str] = {
    "PAY": "extraction.pay.code.extract",
    "CHG": "extraction.chg.code.extract",
    "END": "extraction.end.code.extract",
    "LAW": "extraction.law.code.extract",
    "SCOPE": "extraction.scope.code.extract",
    "TIME": "extraction.time.code.extract",
    "CLIENT": "extraction.client.code.extract",
    "CONF": "extraction.conf.code.extract",
    "IP": "extraction.ip.code.extract",
    "REL": "extraction.rel.code.extract",
    "DISP": "extraction.disp.code.extract",
    "COPY": "extraction.copy.code.extract",
    "LIAB": "extraction.liab.code.extract",
}


def group_by_category(contract_id: str, clauses: list[dict]) -> dict[str, dict]:
    """clauses: [{"id", "text", "labels": ["PAY", "TIME"]}] ← من المصنّف. البند ممكن يروح لأكثر من فئة."""
    groups: dict[str, dict] = {}
    for c in clauses:
        for lab in c.get("labels", []):
            groups.setdefault(lab, {"contract_id": contract_id, "clauses": []})
            groups[lab]["clauses"].append({"id": c["id"], "text": c["text"]})
    return groups


def spec_of(category: str):
    """spec.py of a registered category (same package as its extract module): labels for the interface."""
    return import_module(CATEGORIES[category].rsplit(".", 1)[0] + ".spec")


def run_contract(contract_id: str, clauses: list[dict], **kw) -> dict[str, dict]:
    """يشغّل استخراج كل فئة جاهزة. الفئات اللي ما لها بنود في العقد ترجع نتيجة فاضية
    (عشان أخطار «البند المفقود» تقدر تنحسب).
    الفئات تشتغل بالتوازي (طلب واحد لكل فئة)، فوقت التحليل تقريبًا وقت أبطأ فئة، مو مجموعها."""
    from concurrent.futures import ThreadPoolExecutor

    groups = group_by_category(contract_id, clauses)
    modules = {cat: import_module(module) for cat, module in CATEGORIES.items()}

    def run(cat):
        contract = groups.get(cat, {"contract_id": contract_id, "clauses": []})
        try:
            return modules[cat].extract(contract, **kw)
        except Exception as exc:  # one category failing must not stop the others
            return {"category": cat, "contract_id": contract_id, "fields": None, "risks": [],
                    "error": f"خطأ أثناء تحليل الفئة: {type(exc).__name__}"}

    with ThreadPoolExecutor(max_workers=max(1, len(CATEGORIES))) as pool:
        futures = {cat: pool.submit(run, cat) for cat in CATEGORIES}
        return {cat: f.result() for cat, f in futures.items()}
