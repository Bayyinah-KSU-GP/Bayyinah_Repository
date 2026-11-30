"""Unified interface for SCOPE: extract(contract) → {fields, risks, ...} (same shape as PAY)."""
from __future__ import annotations

import re
from extraction.common.evidence import norm
from extraction.common.notebook_category import NotebookCategory
from extraction.scope.code import risks, spec

ENGINE = NotebookCategory(spec, risks)
CATEGORY = ENGINE.category
PROMPT_VERSION = ENGINE.prompt_version


def extract(contract, model=None, client=None) -> dict:
    result = ENGINE.extract(contract, model=model, client=client)
    recover_named_outputs(result.get("fields"), contract)
    return result


def recover_named_outputs(fields, contract):
    """Recover explicit, standalone file handover terms; leave risk answers unchanged."""
    if not isinstance(fields, dict):
        return
    outputs = fields.get("outputs")
    terms = fields.get("other_terms")
    if not isinstance(outputs, list) or not isinstance(terms, list):
        return
    sources = {str(c["id"]): norm(c["text"]) for c in contract["clauses"]}
    remaining = []
    for term in terms:
        text = str(term.get("text", "")).strip()
        cid = str(term.get("clause", ""))
        # Only standalone affirmative handover of named files; retain mixed conditions.
        match = re.fullmatch(r"(?:يلتزم مقدم الخدمة ب|يجب على مقدم الخدمة |يتم )?تسليم\s+((?:ال)?ملفات\s+[^.،؛!؟\n]+)[.]?", text)
        if not match or not norm(text) or norm(text) not in sources.get(cid, ""):
            remaining.append(term)
            continue
        name = match.group(1).strip()
        if re.search(r"(?:\b(?:إذا|عند|بعد|قبل|بشرط|مقابل|خلال|فقط|للعميل|من العميل|على العميل|أو|حسب|وفق|دون|غير|لا|عدم|وذلك)\b|\sو\s)", name):
            remaining.append(term)
            continue
        if not any(norm(name) == norm(o.get("name", "")) or norm(name) == norm(re.sub(r"^تسليم\s+", "", o.get("name", ""))) for o in outputs):
            outputs.append({"name": name, "kind": "مخرج", "clause": cid, "evidence": text})
    fields["other_terms"] = remaining

