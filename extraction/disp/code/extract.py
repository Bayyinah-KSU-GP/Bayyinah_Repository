"""Unified interface for DISP: extract(contract) → {fields, risks, ...} (same shape as the other categories).

The model answers the notebook's questions (JSON object, as in the notebook); the risks are rules in code.
A quote counts as found when it is in the clause the model cited (as in the notebook's evidence check).
"""
from __future__ import annotations

from extraction.common.evidence import norm
from extraction.common.llm import DEFAULT_MODEL, call_json
from extraction.common.risk_types import risk
from extraction.common.units import ContractInput
from extraction.disp.code import risks, spec

CATEGORY = spec.CATEGORY
PROMPT_VERSION = f"disp-{spec.VERSION}"


def _fields(obj: dict) -> dict:
    out = {}
    raw = (obj or {}).get("fields") or {}
    for k in spec.FIELDS:
        f = raw.get(k) if isinstance(raw.get(k), dict) else {}
        out[k] = {"value": f.get("value"), "evidence": f.get("evidence") or "", "clause": str(f.get("clause_id") or "")}
    return out


def _found(contract: ContractInput, quote: str, clause: str) -> bool:
    if not str(quote).strip() or not clause:
        return False
    for c in contract["clauses"]:
        if str(c["id"]) == str(clause):
            return norm(quote) in norm(c["text"])
    return False


def run_risks(fields: dict, contract: ContractInput) -> list[dict]:
    values = {k: f["value"] for k, f in fields.items()}
    fired = risks.evaluate(values)
    out = []
    for code, (rid, name, kind) in risks.RISKS.items():
        src = risks.RISK_EVIDENCE[code]
        clause, quote = (fields[src]["clause"], fields[src]["evidence"]) if src else ("", "")
        ok = True if src is None else _found(contract, quote, clause)
        out.append(risk(rid, name, kind, fired[code], ok if fired[code] else True, [clause] if clause else [], quote))
    return out


def extract(contract: ContractInput, model: str | None = None, client=None) -> dict:
    model = model or spec.MODEL or DEFAULT_MODEL
    base = {"category": CATEGORY, "contract_id": contract["contract_id"], "prompt_version": PROMPT_VERSION,
            "model": model, "fields": None, "risks": [], "error": None}
    if not contract["clauses"]:
        return {**base, "error": "لا توجد بنود من هذه الفئة في العقد"}
    items = [(c["id"], c["text"]) for c in contract["clauses"]]
    obj = call_json(spec.SYSTEM, spec.make_prompt(contract["contract_id"], items), None, "disp", model=model,
                    client=client)
    if obj is None or not isinstance(obj.get("fields"), dict):
        return {**base, "error": "فشل الاتصال بالنموذج"}
    fields = _fields(obj)
    return {**base, "fields": fields, "risks": run_risks(fields, contract)}
