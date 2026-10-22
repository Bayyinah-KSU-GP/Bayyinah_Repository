"""شكل المدخل الموحد لكل الفئات + تجميع البنود في نص واحد.

المدخل لأي فئة:
    {"contract_id": "D01",
     "clauses": [{"id": "D01-005", "text": "..."}, ...]}   ← بنود هذه الفئة فقط من العقد كله

نجمع بنود الفئة من العقد كله في طلب واحد (مثل استخراج الدفع v2)، وكل بند قبله رقمه.
"""
from __future__ import annotations

from typing import TypedDict


class Clause(TypedDict):
    id: str
    text: str


class ContractInput(TypedDict):
    contract_id: str
    clauses: list[Clause]


def clauses_text(contract: ContractInput) -> str:
    """«[D01-005] نص البند» مفصولة بسطر فاضي."""
    return "\n\n".join(f"[{c['id']}] {c['text']}" for c in contract["clauses"])


def from_legacy_unit(unit: dict) -> ContractInput:
    """يحوّل وحدة بصيغة تجربة الدفع القديمة {'unit','clauses':[[id,text],...]} للصيغة الموحدة."""
    return {"contract_id": unit["unit"], "clauses": [{"id": i, "text": t} for i, t in unit["clauses"]]}
