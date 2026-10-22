"""Converts the splitter result into the response format agreed with the interface (see README.md).

Any change here changes what the interface receives.
"""

import re

# Splitter and analyzer warnings -> Arabic text shown to the user
WARNING_TRANSLATIONS = [
    (r"No reliable clause structure was detected\.",
     "لم يتم التعرف على بنود العقد بشكل موثوق."),
    (r"More than half of the detected clauses contain no body text\.",
     "أكثر من نصف البنود بدون نص."),
    (r"Several detected clauses contain no body text\.",
     "عدد من البنود بدون نص."),
    (r"Clause bodies are unusually short .*",
     "نصوص البنود قصيرة بشكل غير معتاد؛ ربما اعتُبرت نقاط داخل بند كبنود مستقلة."),
    (r"Clause numbering has weak sequential consistency\.",
     "ترقيم البنود غير متسلسل بشكل كافٍ."),
    (r"Structure confidence is below the automatic-acceptance threshold\.",
     "ثقة التقسيم أقل من الحد المقبول؛ راجع البنود."),
    (r"Text comes from OCR: .*",
     "النص مقروء آلياً من صورة العقد: تأكد من الأرقام والتواريخ مقابل العقد الأصلي."),
    (r"Pages \[(.*)\] need OCR according to the extraction step.*",
     "الصفحات ({0}) قد يكون نصها غير دقيق."),
    (r"Pages \[(.*)\] were not read by OCR.*",
     "الصفحات ({0}) لم تُقرأ لأن حجمها كبير؛ نصها ناقص."),
    (r"Most lines are bold \((\d+%)\).*",
     "أغلب نص العقد عريض ({0})، فلم يُعتمد العريض لتمييز العناوين."),
]

# Automatic corrections reported by splitter v3.7: processing notes, not problems for the user
PROCESSING_NOTES = [
    r"Removed \d+ page header/footer lines.*",
    r"Removed \d+ signature-box lines.*",
    r"Ignored \d+ clause cross-reference.*",
    r"Added \d+ unnumbered heading.*",
]


def translate_warning(warning: str) -> str:
    for pattern, arabic in WARNING_TRANSLATIONS:
        match = re.fullmatch(pattern, warning)
        if match:
            return arabic.format(*(g.replace(", ", "، ") for g in match.groups()))
    return warning                                     # untranslated warning: shown as is


def _is_note(warning: str) -> bool:
    return any(re.fullmatch(p, warning) for p in PROCESSING_NOTES)


def _pages(item: dict) -> list:
    return item.get("location", {}).get("pages", [])


def _subclause(sub: dict) -> dict:
    return {
        "clause_id": sub["clause_id"],
        "number": sub["number"],
        "title": sub["title"],
        "text": sub["text"],
        "pages": _pages(sub),
    }


def _clause(clause: dict) -> dict:
    return {
        "clause_id": clause["clause_id"],
        "number": clause["number"],
        "title": clause["title"],
        "type": clause["section_type"],
        "text": clause["text"],
        "intro": clause.get("intro", ""),
        "pages": _pages(clause),
        "subclauses": [_subclause(s) for s in clause.get("subclauses", [])],
    }


def _extraction_label(input_type: str) -> str:
    return {"pdf": "v18", "ocr": "azure-prebuilt-read"}.get(input_type, "pasted-text")


def to_api(result: dict, contract_id: str, file_name: str, created_at: str) -> dict:
    """Splitter result -> {"ok": true, "contract": {...}}"""
    structure = result["structure"]
    warnings = result["validation"]["warnings"]
    return {
        "ok": True,
        "contract": {
            "contract_id": contract_id,
            "file_name": file_name,
            "created_at": created_at,
            "input_type": result["input_type"],
            "versions": {"extraction": _extraction_label(result["input_type"]), "splitter": result["version"]},
            "clause_count": result["clause_count"],
            "subclause_count": result["subclause_count"],
            "confidence": round(structure["confidence"], 2),
            "needs_review": structure["needs_review"],
            "warnings": [translate_warning(w) for w in warnings if not _is_note(w)],
            "processing_notes": [w for w in warnings if _is_note(w)],
            "clauses": [_clause(c) for c in result["clauses"]],
            "signatures": result["signatures"],
        },
    }


def error(code: str, message: str) -> dict:
    return {"ok": False, "error": {"code": code, "message": message}}
