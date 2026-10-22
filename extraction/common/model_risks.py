"""Runs a category whose notebook lets the generative AI model decide the risks (COPY, LIAB), as converted.

In these notebooks the model answers the questions and also returns, for each risk, detected / evidence /
clause_id. They are converted without changes (instructions, request and evidence check are the notebook's),
so the notebook's evaluation still describes what the application runs. The other categories keep the risks
as rules in code; moving COPY and LIAB to rules needs new questions and reference answers (next sprint,
decision log).

The category's spec.py provides: CATEGORY, VERSION, MODEL, FIELDS, RISKS {id: name}, RISK_KIND {id: kind},
SYSTEM, make_prompt(unit, items), evidence_ok(quote, clause_id, items), and optionally clean_quote(...).
"""
from __future__ import annotations

from extraction.common.llm import DEFAULT_MODEL, call_json
from extraction.common.risk_types import risk
from extraction.common.units import ContractInput


class ModelRiskCategory:
    def __init__(self, spec):
        self.spec = spec
        self.category = spec.CATEGORY
        self.prompt_version = f"{spec.CATEGORY.lower()}-{spec.VERSION}"

    def _quote(self, item: dict, items) -> str:
        q = str(item.get("evidence") or "").strip()
        clean = getattr(self.spec, "clean_quote", None)
        return clean(q, item.get("clause_id"), items) if clean else q

    def parse(self, obj: dict, contract: ContractInput) -> tuple[dict, list[dict]]:
        items = [(c["id"], c["text"]) for c in contract["clauses"]]
        fields = {}
        for k in self.spec.FIELDS:
            f = obj["fields"].get(k) if isinstance(obj["fields"].get(k), dict) else {}
            fields[k] = {"value": f.get("value"), "evidence": self._quote(f, items), "clause": str(f.get("clause_id") or "")}
        risks = []
        for rid, name in self.spec.RISKS.items():
            r = obj["risks"].get(rid) if isinstance(obj["risks"].get(rid), dict) else {}
            fired = r.get("detected") is True
            quote, cid = self._quote(r, items), str(r.get("clause_id") or "")
            ok = self.spec.evidence_ok(quote, cid, items) if fired else True
            risks.append(risk(rid, name, self.spec.RISK_KIND[rid], fired, ok, [cid] if cid else [], quote))
        return fields, risks

    def extract(self, contract: ContractInput, model: str | None = None, client=None) -> dict:
        model = model or getattr(self.spec, "MODEL", None) or DEFAULT_MODEL
        base = {"category": self.category, "contract_id": contract["contract_id"],
                "prompt_version": self.prompt_version, "model": model, "fields": None, "risks": [], "error": None}
        if not contract["clauses"]:
            return {**base, "error": "لا توجد بنود من هذه الفئة في العقد"}
        items = [(c["id"], c["text"]) for c in contract["clauses"]]
        obj = call_json(self.spec.SYSTEM, self.spec.make_prompt(contract["contract_id"], items), None,
                        self.category.lower(), model=model, client=client)
        if not obj or not isinstance(obj.get("fields"), dict) or not isinstance(obj.get("risks"), dict):
            return {**base, "error": "فشل الاتصال بالنموذج"}
        fields, risks = self.parse(obj, contract)
        return {**base, "fields": fields, "risks": risks}
