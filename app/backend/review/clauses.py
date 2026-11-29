"""Clauses that need a closer look before signing (PBI-06).

  unclear     the clause contains an expression from the reviewed list of vague or discretionary wording
              (review/vague_expressions.json), shown with why it needs clarifying and a question to ask the client
  concerning  a risk or warning was found in the clause by the category rules (from the analysis)

Shown only when BAYYINAH_REVIEW_UNCLEAR is on in .env (see enabled()); the interface has no switch for it.
"""
from __future__ import annotations

import os

from review import vague

ON = ("1", "on", "true", "yes")


def enabled() -> bool:
    return (os.getenv("BAYYINAH_REVIEW_UNCLEAR") or "").strip().lower() in ON


def build(units: list[dict], analysis: list[dict] | None) -> dict:
    unclear = vague.find_in_units(units)
    concerning: dict[str, list[dict]] = {}
    for entry in analysis or []:
        if entry.get("status") != "ok":
            continue
        for r in entry.get("risks", []):
            if not r.get("found"):
                continue
            for unit_id in r.get("clauses") or []:
                items = concerning.setdefault(unit_id, [])
                if all(x["risk_id"] != r["risk_id"] for x in items):
                    items.append({"risk_id": r["risk_id"], "name": r.get("name"), "kind": r.get("kind"),
                                  "category": entry["category"], "category_name": entry.get("name")})
    clauses = []
    for u in units:
        uid = u["unit_id"]
        if uid not in unclear and uid not in concerning:
            continue
        clauses.append({
            "unit_id": uid, "title": u.get("title") or "", "subtitle": u.get("subtitle") or "", "text": u.get("text") or "",
            "unclear": [{k: m[k] for k in ("text", "start", "end", "kind_name", "why", "question")}
                        for m in unclear.get(uid, [])],
            "concerning": concerning.get(uid, []),
        })
    return {"list_version": vague.load()["version"], "clauses": clauses}
