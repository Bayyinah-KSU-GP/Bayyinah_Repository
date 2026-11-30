"""JSON schema and question lines built from a category's question list (used by PAY).

A category defines SPEC as a list of (key, question, type, options), where the type is one of
'اختيار' (single choice) | 'اختيار متعدد' (multiple choice) | 'رقم' (number) | 'نص' (text) | 'قائمة نصوص' (text list).
Keys with a list prefix such as 'inst.' become the fields of each item in a list.

Every general field is answered in the unified shape {"value": ..., "evidence": "...", "clause": "..."}.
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
    """A general field: value, evidence and clause."""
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
