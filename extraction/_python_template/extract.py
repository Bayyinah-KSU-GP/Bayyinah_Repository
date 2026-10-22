"""الواجهة الموحدة: extract(contract) → نفس شكل extraction/pay/code/extract.py بالضبط."""
from __future__ import annotations

from extraction._python_template.risks import run_risks
from extraction._python_template.schema import PROMPT_VERSION, SCHEMA, SCHEMA_NAME, SYSTEM, USER_PREFIX, USER_SUFFIX
from extraction._python_template.spec import CATEGORY
from extraction.common.llm import DEFAULT_MODEL, call_json
from extraction.common.units import ContractInput, clauses_text


def extract(contract: ContractInput, model: str = DEFAULT_MODEL, client=None) -> dict:
    base = {"category": CATEGORY, "contract_id": contract["contract_id"], "prompt_version": PROMPT_VERSION,
            "model": model, "fields": None, "risks": [], "error": None}
    if not contract["clauses"]:
        return {**base, "error": "لا توجد بنود من هذه الفئة في العقد"}
    text = clauses_text(contract)
    out = call_json(SYSTEM, USER_PREFIX + text + USER_SUFFIX, SCHEMA, SCHEMA_NAME, model=model, client=client)
    if out is None:
        return {**base, "error": "فشل الاتصال بالنموذج"}
    return {**base, "fields": out, "risks": run_risks(out, text)}
