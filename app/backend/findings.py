"""Contract-level findings built from the classified units.

  missing_categories  PBI-07: important categories with no clause in the contract.
  run_extraction      PBI-03 / PBI-05: sends each category's units to its extraction module through
                      extraction/registry.py (one generative AI request per category), which returns
                      the extracted fields and the rule-based risks with their evidence.
  build_analysis      One display-ready entry per category for the interface (same layout for all
                      categories; labels come from each category's spec.py through extraction/common/display.py).
                      A risk that another found risk already covers is not shown twice (COVERED_BY).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:                  # the shared extraction package lives at the repository root
    sys.path.insert(0, str(REPO_ROOT))

# Categories whose absence makes a service contract incomplete (initial list, agreed with the team)
IMPORTANT = {
    "SCOPE": "نطاق العمل",
    "PAY": "الدفع",
    "TIME": "المدة والتسليم",
    "END": "إنهاء العقد",
}


# All classifier categories in display order (OTHER is not shown as a category)
CATEGORY_NAMES = {
    "SCOPE": "نطاق العمل",
    "PAY": "الدفع",
    "TIME": "المدة والتسليم",
    "CHG": "التعديلات",
    "END": "إنهاء العقد",
    "CLIENT": "التزامات العميل",
    "REL": "علاقة الطرفين",
    "CONF": "السرية",
    "IP": "الملكية الفكرية",
    "LIAB": "الضمان والمسؤولية",
    "DISP": "تسوية النزاعات",
    "LAW": "القانون الواجب التطبيق",
    "COPY": "نسخ العقد واللغة",
}


# A risk is hidden when one of the risks that cover it is found in the same contract, so the user does not
# get two findings for one problem. It is listed in the category's "covered" entry instead.
#   CLIENT-R2 (client approval without a response period) is covered by PAY-R3 (a payment that depends on that
#   approval without a response period): when payment depends on the approval, PAY-R3 says the same thing
#   and adds that the money is delayed. Cross-clause risks will add their entries here (next sprint).
COVERED_BY: dict[str, list[str]] = {
    "CLIENT-R2": ["PAY-R3"],
}


def hide_covered(analysis: list[dict]) -> list[dict]:
    """Remove found risks whose covering risk is also found; record them under "covered"."""
    found = {r["risk_id"] for e in analysis for r in e.get("risks", []) if r.get("found")}
    for e in analysis:
        kept, covered = [], []
        for r in e.get("risks", []):
            by = [c for c in COVERED_BY.get(r.get("risk_id"), []) if c in found]
            if r.get("found") and by:
                covered.append({"risk_id": r["risk_id"], "name": r.get("name"), "covered_by": by})
            else:
                kept.append(r)
        e["risks"] = kept
        if covered:
            e["covered"] = covered
    return analysis


def missing_categories(units: list[dict]) -> list[dict]:
    """Important categories that no classified unit belongs to."""
    found = {c for u in units for c in (u.get("categories") or [])}
    return [{"category": code, "name": name} for code, name in IMPORTANT.items() if code not in found]


def extraction_configured() -> bool:
    key = (os.getenv("OPENAI_API_KEY") or "").strip()
    return bool(key) and key.isascii() and " " not in key and key != "KEY_HERE"


def run_extraction(contract_id: str, units: list[dict], **kw) -> dict:
    """{category: result} for every category registered in extraction/registry.py.
    Each unit is sent with its Arabic text and its predicted categories (never reference labels)."""
    from extraction import registry
    clauses = [{"id": u["unit_id"], "text": u["text"], "labels": u["categories"]}
               for u in units if u.get("categories")]
    return registry.run_contract(contract_id, clauses, **kw)


def build_analysis(units: list[dict], results: dict | None) -> list[dict]:
    """One entry per category that has clauses in the contract or a registered extraction module.

    status: ok          extraction succeeded (fields, lists, risks filled)
            pending     the category has clauses but no extraction module yet
            no_clauses  the category has a module but no clause in the contract
            unavailable extraction did not run (not configured or failed as a whole)
            error       extraction of this category failed
    """
    from extraction import registry
    from extraction.common import display

    unit_ids: dict[str, list[str]] = {}
    for u in units:
        for code in u.get("categories") or []:
            unit_ids.setdefault(code, []).append(u["unit_id"])

    analysis = []
    for code, name in CATEGORY_NAMES.items():
        ids = unit_ids.get(code, [])
        registered = code in registry.CATEGORIES
        if not ids and not registered:
            continue
        entry = {"category": code, "name": name, "important": code in IMPORTANT, "unit_ids": ids,
                 "status": "", "fields": [], "lists": [], "risks": []}
        if not registered:
            entry["status"] = "pending"
        elif not ids:
            entry["status"] = "no_clauses"
        elif results is None:
            entry["status"] = "unavailable"
        else:
            result = results.get(code) or {}
            if result.get("error") or result.get("fields") is None:
                entry["status"] = "error"
            else:
                entry.update(display.build(result, registry.spec_of(code)), status="ok")
        analysis.append(entry)
    return hide_covered(analysis)
