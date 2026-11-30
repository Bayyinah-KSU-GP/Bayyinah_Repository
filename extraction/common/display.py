"""Display-ready category results for the interface.

Every category is shown with the same layout, so a new category appears in the interface without
interface changes. The category's spec.py controls what is shown:

    LABELS  {field key: short Arabic label}, in display order. Fields not listed are not shown.
            Without LABELS, every general field is shown with its question text as the label.
    WARN    {field key: [values highlighted as a warning]}  (optional)
    LISTS   [{"key": "installments", "title": "الدفعات",
              "columns": [("clause", "البند"), (("trigger_text", "triggers"), "متى تستحق")]}]  (optional)
            A column key may be a tuple: the first non-empty value is shown.

Output of build(result, spec):
    fields  [{key, label, value, clause, evidence, warn}]   empty, null and «لا ينطبق» answers are skipped
    lists   [{key, title, columns, rows}]                    a cell is null when the contract does not state it
    risks   [{risk_id, name, kind, status, found, needs_review, clauses, quotes}]
"""
from __future__ import annotations

NOT_APPLICABLE = "لا ينطبق"
PRESENT = "موجود"
REVIEW = "يحتاج مراجعة"


def _empty(v) -> bool:
    return v is None or (isinstance(v, str) and v.strip() in ("", NOT_APPLICABLE))


def format_value(v) -> str:
    if isinstance(v, bool):
        return "نعم" if v else "لا"
    if isinstance(v, (int, float)):
        return f"{v:,.0f}" if float(v).is_integer() else f"{v:,.2f}".rstrip("0").rstrip(".")
    if isinstance(v, list):
        return "، ".join(str(x) for x in v) if v else "لا شيء"
    return str(v).strip()


def _labels(spec) -> dict:
    labels = getattr(spec, "LABELS", None)
    if labels:
        return labels
    return {k: q for k, q, t, o in spec.SPEC if "." not in k and t != "قائمة نصوص"}


NOT_STATED = "غير مذكور في العقد"
EXPLICIT_NO = "لا (منصوص عليه صراحة)"


def _is_yes_no(spec, key: str) -> bool:
    """A yes/no question with no «غير مذكور» option: the model can only say «لا» both when the contract denies it
    and when the contract says nothing, and a quote is what tells the two apart."""
    for k, _q, _t, options in getattr(spec, "SPEC", []):
        if k == key:
            return bool(options) and set(options) <= {"نعم", "لا"}
    return False


def build_fields(fields: dict | None, spec) -> list[dict]:
    warn = getattr(spec, "WARN", {})
    out = []
    for key, label in _labels(spec).items():
        f = (fields or {}).get(key)
        if not isinstance(f, dict) or _empty(f.get("value")):
            continue
        raw_value = f["value"]
        display_values = getattr(spec, "DISPLAY_VALUES", {}).get(key, {})
        value = format_value(display_values.get(raw_value, raw_value)) if isinstance(raw_value, str) else format_value(raw_value)
        is_warn = value in warn.get(key, ())
        evidence = f.get("evidence") or ""
        if raw_value == [] and not str(evidence).strip() and any(
            k == key and t == "اختيار متعدد" for k, _q, t, _o in spec.SPEC
        ):
            value = "لم يُذكر في العقد"
        if raw_value == "لا" and _is_yes_no(spec, key):
            value = EXPLICIT_NO if str(evidence).strip() else NOT_STATED
        out.append({"key": key, "label": label, "value": value, "clause": f.get("clause") or "",
                    "evidence": evidence, "warn": is_warn})
    return out


def _cell(item: dict, key):
    for k in key if isinstance(key, tuple) else (key,):
        v = item.get(k)
        if not _empty(v) and v != []:
            return format_value(v)
    return None


def build_lists(fields: dict | None, spec) -> list[dict]:
    out = []
    for spec_list in getattr(spec, "LISTS", []):
        items = (fields or {}).get(spec_list["key"]) or []
        if not items:
            continue
        cols = spec_list["columns"]
        out.append({"key": spec_list["key"], "title": spec_list["title"],
                    "columns": [label for _, label in cols],
                    "rows": [[_cell(it, k) for k, _ in cols] for it in items]})
    return out


def build_risks(risks: list[dict] | None) -> list[dict]:
    out = []
    for r in risks or []:
        status = r.get("status")
        out.append({
            "risk_id": r.get("risk_id"), "name": r.get("name"), "kind": r.get("kind"), "status": status,
            "found": status in (PRESENT, REVIEW), "needs_review": status == REVIEW,
            "clauses": list(dict.fromkeys(c for c in r.get("clauses") or [] if c)),
            "quotes": [q.strip() for q in (r.get("evidence") or "").split(" | ") if q.strip()],
        })
    return out


def build(result: dict, spec) -> dict:
    fields = result.get("fields")
    return {"fields": build_fields(fields, spec), "lists": build_lists(fields, spec),
            "risks": build_risks(result.get("risks"))}
