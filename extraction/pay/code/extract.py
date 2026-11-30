"""Unified interface for PAY: extract(contract) → {fields, risks, ...} (the reference implementation).

Example:
    from extraction.pay.code.extract import extract
    result = extract({"contract_id": "D02", "clauses": [{"id": "D02-017", "text": "..."}]})
"""
from __future__ import annotations

from extraction.common.llm import DEFAULT_MODEL, call_json
from extraction.common.units import ContractInput, clauses_text
from extraction.pay.code.postprocess import postprocess
from extraction.pay.code.risks import run_risks
from extraction.pay.code.schema import GENERAL, PROMPT_VERSION, SCHEMA, SCHEMA_NAME, SYSTEM, USER_PREFIX, USER_SUFFIX

CATEGORY = "PAY"
GENERAL_KEYS = [k for k, *_ in GENERAL]


def extract(contract: ContractInput, model: str = DEFAULT_MODEL, client=None) -> dict:
    """One request with all the contract's payment clauses, then the risk rules on the answer."""
    text = clauses_text(contract)
    if not contract["clauses"]:
        return {"category": CATEGORY, "contract_id": contract["contract_id"], "prompt_version": PROMPT_VERSION,
                "model": model, "fields": None, "risks": [], "error": "لا توجد بنود دفع في العقد"}
    out = call_json(SYSTEM, USER_PREFIX + text + USER_SUFFIX, SCHEMA, SCHEMA_NAME, model=model, client=client)
    if out is None:
        return {"category": CATEGORY, "contract_id": contract["contract_id"], "prompt_version": PROMPT_VERSION,
                "model": model, "fields": None, "risks": [], "error": "فشل الاتصال بالنموذج"}
    out = postprocess(out, text)
    return {
        "category": CATEGORY,
        "contract_id": contract["contract_id"],
        "prompt_version": PROMPT_VERSION,
        "model": model,
        "fields": out,  # every field as {value, evidence, clause}, plus installments and other_terms
        "risks": run_risks(out, text, GENERAL_KEYS),
        "error": None,
    }
