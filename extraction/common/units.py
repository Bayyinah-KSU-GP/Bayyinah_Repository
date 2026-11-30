"""The unified category input, and the clauses joined into one request text.

The input of every category:
    {"contract_id": "D01",
     "clauses": [{"id": "D01-005", "text": "..."}, ...]}   only this category's clauses, from the whole contract

All of a category's clauses are sent in one request, each prefixed by its ID.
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
    """«[D01-005] clause text» for each clause, separated by a blank line."""
    return "\n\n".join(f"[{c['id']}] {c['text']}" for c in contract["clauses"])


def from_legacy_unit(unit: dict) -> ContractInput:
    """Converts a reference unit {'unit', 'clauses': [[id, text], ...]} to the unified input."""
    return {"contract_id": unit["unit"], "clauses": [{"id": i, "text": t} for i, t in unit["clauses"]]}
