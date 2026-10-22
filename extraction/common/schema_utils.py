"""بناء الـ JSON schema والتعليمات من «مواصفات الأسئلة» — نفس الطريقة لكل الفئات.

كل فئة تعرّف SPEC كقائمة:
    (key, السؤال, النوع, الخيارات)
والأنواع: 'اختيار' | 'اختيار متعدد' | 'رقم' | 'نص' | 'قائمة نصوص'
والحقول اللي تبدأ بـ 'inst.' (أو أي بادئة قائمة تعرّفينها) تصير عناصر داخل قائمة.

كل حقل عام يرجع بالشكل الموحد: {"value": ..., "evidence": "...", "clause": "..."}
"""
from __future__ import annotations


def value_schema(kind: str, options: list | None) -> dict:
    if kind == "اختيار":
        return {"type": "string", "enum": options}
    if kind == "اختيار متعدد":
        return {"type": "array", "items": {"type": "string", "enum": options}}
    if kind == "رقم":
        return {"type": ["number", "null"]}
    return {"type": "string"}


def field_schema(kind: str, options: list | None) -> dict:
    """الحقل العام: value + evidence + clause."""
    return {
        "type": "object",
        "properties": {
            "value": value_schema(kind, options),
            "evidence": {"type": "string"},
            "clause": {"type": "string"},
        },
        "required": ["value", "evidence", "clause"],
        "additionalProperties": False,
    }


def object_schema(props: dict) -> dict:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def list_of(item_props: dict) -> dict:
    return {"type": "array", "items": object_schema(item_props)}


def question_line(key: str, question: str, options: list | None, note: str = "") -> str:
    line = f"- {key}: {question}"
    if options:
        line += f" (الخيارات: {' / '.join(options)})"
    if note:
        line += f" — {note}"
    return line
