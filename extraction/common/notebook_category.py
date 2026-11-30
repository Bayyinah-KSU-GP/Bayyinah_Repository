"""Runs a category whose questions and risk rules were written in its experiment notebook.

Each converted category has:
    code/spec.py   the notebook's settings and question cell, unchanged (SPEC, NOTES, RULES_TXT and the
                   GEN, ITM, SCHEMA, SYSTEM it builds), so the system prompt is exactly the one evaluated
    code/risks.py  the notebook's risk cell, unchanged (RISKS, evaluate, RISK_EVIDENCE)
This module sends the request and applies the rules the same way as the notebook's run and evaluation
cells, and returns the unified result shape used by every category (see extraction/pay/code/extract.py).
"""
from __future__ import annotations

from extraction.common.evidence import found, norm
from extraction.common.llm import DEFAULT_MODEL, call_json
from extraction.common.risk_types import risk
from extraction.common.units import ContractInput, clauses_text


def _has(value, option) -> bool:
    """The answer is the option, or a multiple-choice answer that includes it."""
    return option in value if isinstance(value, list) else value == option


class NotebookCategory:
    def __init__(self, spec, risks):
        self.spec, self.risks = spec, risks
        self.category = spec.CATEGORY
        self.version = spec.VERSION
        self.prompt_version = f"{spec.CATEGORY.lower()}-{spec.VERSION}"
        self.schema_name = f"{spec.CATEGORY.lower()}_{spec.VERSION}".replace(".", "_")
        self.items_name = getattr(spec, "ITEMS_NAME", "items")
        # some notebooks require the quote to be found in the clause the model cited (END)
        self.evidence_in_clause = getattr(spec, "EVIDENCE_IN_CLAUSE", False)
        self.general_keys = [k for k, *_ in spec.GEN]

    # ---- request
    def user_message(self, text: str) -> str:
        return f"بنود {self.category}:\n<<<\n" + text + "\n>>>"

    # ---- rules, as in the notebook evaluation cell
    def to_values(self, out: dict) -> dict:
        d = {k: out[k]["value"] for k in self.general_keys}
        d["items"] = [dict(i) for i in out.get(self.items_name, [])] if self.spec.ITM else []
        return d

    def _found(self, contract: ContractInput, evidence: str, clause: str) -> bool:
        if self.evidence_in_clause:
            for c in contract["clauses"]:
                if str(c["id"]).strip() == str(clause).strip() and str(evidence).strip():
                    return norm(evidence) in norm(c["text"])
            return False
        return found(evidence, clauses_text(contract))

    @staticmethod
    def _sources(f, out: dict) -> list[str]:
        """Questions whose quote supports the risk. RISK_EVIDENCE may give one question, or
        {question: value} when the risk can come from several questions: then only the questions whose answer
        is (or, for a multiple-choice question, includes) that value are used, the ones that made it fire."""
        if isinstance(f, dict):
            return [k for k, v in f.items() if _has(out.get(k, {}).get("value"), v)]
        return [f]

    def evidence_ok(self, contract: ContractInput, out: dict, code: str) -> bool:
        f = self.risks.RISK_EVIDENCE[code]
        if f is None:
            return True
        if f == "items":
            return all(self._found(contract, i["evidence"], i.get("clause", "")) for i in out.get(self.items_name, []))
        return all(self._found(contract, out[k].get("evidence", ""), out[k].get("clause", ""))
                   for k in self._sources(f, out))

    def _evidence(self, out: dict, code: str) -> tuple[list[str], str]:
        f = self.risks.RISK_EVIDENCE[code]
        if f is None:
            return [], ""
        if f == "items":
            items = out.get(self.items_name, [])
            return [i.get("clause", "") for i in items], " | ".join(i["evidence"] for i in items if i.get("evidence"))
        keys = self._sources(f, out)
        return ([out[k].get("clause", "") for k in keys],
                " | ".join(out[k]["evidence"] for k in keys if out[k].get("evidence")))

    def run_risks(self, out: dict, contract: ContractInput) -> list[dict]:
        fired = self.risks.evaluate(self.to_values(out))
        result = []
        for code, (rid, name, kind) in self.risks.RISKS.items():
            hit = bool(fired[code])
            clauses, evidence = self._evidence(out, code)
            result.append(risk(rid, name, kind, hit, self.evidence_ok(contract, out, code) if hit else True,
                               clauses, evidence))
        return result

    # ---- unified interface
    def extract(self, contract: ContractInput, model: str | None = None, client=None) -> dict:
        model = model or getattr(self.spec, "MODEL", None) or DEFAULT_MODEL
        base = {"category": self.category, "contract_id": contract["contract_id"],
                "prompt_version": self.prompt_version, "model": model,
                "fields": None, "risks": [], "error": None}
        if not contract["clauses"]:
            return {**base, "error": "لا توجد بنود من هذه الفئة في العقد"}
        out = call_json(self.spec.SYSTEM, self.user_message(clauses_text(contract)), self.spec.SCHEMA,
                        self.schema_name, model=model, client=client)
        if out is None:
            return {**base, "error": "فشل الاتصال بالنموذج"}
        return {**base, "fields": out, "risks": self.run_risks(out, contract)}
