"""Party roles taken from the preamble.

A category sees only its own clauses. When a clause names the parties by their position («الطرف الأول»,
«الطرف الثاني») and not by their role, the category cannot tell which of them is the client. The preamble
identifies the service provider, so the other party is the client.

    IP  ip_owner = «غير واضح», with a quote found in its clause that names only one party,
        or ip_owner = «الطرف الثاني (دوره غير محسوم من البند)»:
        when that party is not the service provider, the answer becomes «العميل» and the IP risks are applied
        again on the new answer (the same rules, in extraction/ip/code/risks.py).

Nothing is changed when the preamble did not identify the service provider, when the quote names both parties
or none, or when the quote is not found in its clause.
"""
from __future__ import annotations

import re

from extraction.common.evidence import found, norm

FIRST, SECOND = "الطرف الأول", "الطرف الثاني"
CLIENT = "العميل"
UNCLEAR = "غير واضح"
SECOND_ROLE_OPEN = "الطرف الثاني (دوره غير محسوم من البند)"

# «الطرف الأول»، «للطرف الثاني»، «والطرف الأول» (matched after normalization)
PARTY = re.compile(r"(?<!\S)[وفب]?(?:ال|لل)طرف\s+(الاول|الثاني)\b")
PARTIES = {"الاول": FIRST, "الثاني": SECOND}


def named_party(quote: str) -> str | None:
    """The party the quote names, when it names exactly one."""
    named = {PARTIES[m] for m in PARTY.findall(norm(quote))}
    return named.pop() if len(named) == 1 else None


def _ip_owner_party(answer: dict, clause_texts: dict[str, str]) -> str | None:
    """The party that ip_owner points to, when the answer or its quote shows it."""
    if answer.get("value") == SECOND_ROLE_OPEN:
        return SECOND
    if answer.get("value") != UNCLEAR:
        return None
    quote, clause = str(answer.get("evidence") or ""), str(answer.get("clause") or "")
    if not quote.strip() or not found(quote, clause_texts.get(clause, "")):
        return None
    return named_party(quote)


def apply(results: dict, provider: str | None, unit_ids: dict[str, list[str]],
          clause_texts: dict[str, str]) -> dict:
    """The results with the answers that the preamble settles; the given results are not changed.

    provider      «الطرف الأول» or «الطرف الثاني» from the preamble, when known
    unit_ids      {category: clause ids of the category}, to check the quotes when the risks are applied again
    """
    ip = (results or {}).get("IP")
    if provider not in (FIRST, SECOND) or not isinstance(ip, dict) or ip.get("error") \
            or not isinstance(ip.get("fields"), dict) or not isinstance(ip["fields"].get("ip_owner"), dict):
        return results
    owner = ip["fields"]["ip_owner"]
    party = _ip_owner_party(owner, clause_texts)
    if party is None or party == provider:
        return results

    from extraction.ip.code.extract import ENGINE
    fields = {**ip["fields"], "ip_owner": {**owner, "value": CLIENT,
                                           "settled_by": {"category": "PRE", "party": party, "provider": provider,
                                                          "answer": owner.get("value")}}}
    contract = {"contract_id": ip.get("contract_id") or "",
                "clauses": [{"id": i, "text": clause_texts.get(str(i), "")} for i in unit_ids.get("IP", [])]}
    return {**results, "IP": {**ip, "fields": fields, "risks": ENGINE.run_risks(fields, contract)}}
