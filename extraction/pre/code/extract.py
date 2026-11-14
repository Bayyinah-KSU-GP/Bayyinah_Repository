"""Preamble extraction in the application: contract title, date, city, the two parties and their roles,
which party is the service provider, and whether the contract makes the type of service clear (PRE-1).

Same steps as the notebook's text path (extract_contract without page images or the name audit):
  1. One model request on the contract text (the notebook's instructions, plus the team's provider question).
  2. verify_model_fields: a value is kept only if its quoted evidence is found in the text; the blank-date rule.
  3. finalize_fields: clean values and evidence, quality flags.
The provider answer is kept only if it is one of the two parties and its evidence is found in the text.
The service answer «نعم» is kept only if its evidence is found in the text; «لا» raises PRE-1, unless the contract
was longer than the characters sent to the model (then the answer is left for review, since the service may be stated
in the part that was not read).

Input: the clauses of the API response, in order (the preamble is C000). Like the notebook, the model sees the whole
contract text (first 22000 characters), not the preamble alone, because a role is often explained only in the
obligations later in the contract.
"""
from __future__ import annotations

import json
import time

from extraction.common import llm
from extraction.common.risk_types import risk

from . import checks, spec
from .checks import BLANK, FIELDS, MISSING, REVIEW, normalize, record


def contract_text(clauses: list[dict], input_type: str = "pdf") -> str:
    """The contract text in reading order: the preamble, then each clause with its title.
    For text taken from a PDF, the notebook's Arabic repair is applied (as in its read_document)."""
    lines = []
    for c in clauses:
        if c.get("type") != "preamble" and (c.get("title") or "").strip():
            lines.append(c["title"].strip())
        if (c.get("text") or "").strip():
            lines.append(c["text"].strip())
    text = "\n".join(lines)
    return checks.repair_arabic_text(text) if input_type != "text" else text


def _parse(content: str):
    """The notebook's parsing in semantic_extract (json-repair is used only if it is installed)."""
    content = (content or "").strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    try:
        return json.loads(content, strict=False)
    except json.JSONDecodeError:
        from json_repair import repair_json   # ImportError when not installed: the request counts as failed
        return repair_json(content, return_objects=True)


def semantic_extract(text: str, client=None, model: str | None = None, retries: int = 3):
    """One request, as the notebook's semantic_extract. Returns (parsed, error)."""
    client = client or llm.get_client()
    model = model or spec.MODEL or llm.DEFAULT_MODEL
    kw = dict(model=model, response_format={"type": "json_object"}, messages=[
        {"role": "system", "content": spec.SYSTEM_PROMPT + spec.PROVIDER_PROMPT + spec.SERVICE_PROMPT},
        {"role": "user", "content": spec.make_user_message(text)},
    ])
    error = None
    for attempt in range(retries):
        try:
            try:
                response = client.chat.completions.create(**kw, temperature=0)
            except Exception as e:  # some models do not accept temperature
                if "temperature" not in str(e).lower():
                    raise
                response = client.chat.completions.create(**kw)
            parsed = _parse(response.choices[0].message.content or "")
            if not isinstance(parsed, dict):
                raise ValueError("Expected a JSON object with extraction fields")
            if not all(k in parsed and isinstance(parsed[k], dict) for k in FIELDS):
                raise ValueError("Missing or invalid field objects in model response")
            return parsed, None
        except Exception as e:  # noqa: BLE001
            error = type(e).__name__ + ": " + str(e)[:250]
            time.sleep(2 * (attempt + 1))
    return None, error


def verify_provider(raw: dict, text: str) -> dict:
    """The team's provider question, checked the same way as the notebook's fields: kept only with evidence
    found in the text. Otherwise «غير واضح» for review."""
    obj = raw.get(spec.PROVIDER_FIELD) if isinstance(raw, dict) else None
    obj = obj if isinstance(obj, dict) else {}
    value = normalize(obj.get("value"))
    evidence = str(obj.get("evidence") or "").strip()
    if value in (spec.FIRST, spec.SECOND) and evidence and normalize(evidence) in normalize(text):
        rec = record(value, "found", evidence, "semantic_verified_evidence")
    elif value == spec.UNCLEAR:
        rec = record(spec.UNCLEAR, "needs_review", "", "model_unclear")
    else:
        rec = record(spec.UNCLEAR, "needs_review", evidence, "evidence_not_verified")
    rec["evidence"] = checks.clean_evidence(rec["evidence_raw"])
    return rec


def verify_service(raw: dict, text: str) -> dict:
    """The team's service question: «نعم» kept only with evidence found in the text; «لا» kept only if the whole
    contract was sent to the model. Anything else is left for review. The record also holds the short service label."""
    obj = raw.get(spec.SERVICE_FIELD) if isinstance(raw, dict) else None
    obj = obj if isinstance(obj, dict) else {}
    value = normalize(obj.get("value"))
    evidence = str(obj.get("evidence") or "").strip()
    if value == spec.YES and evidence and normalize(evidence) in normalize(text):
        rec = record(spec.YES, "found", evidence, "semantic_verified_evidence")
        rec["service"] = checks.clean_arabic_output(obj.get("service"))
    elif value == spec.NO and len(text) <= spec.MAX_CHARS:
        rec = record(spec.NO, "found", "", "semantic_unverified_absence")
        rec["service"] = ""
    else:
        method = "text_truncated" if value == spec.NO else "evidence_not_verified"
        rec = record(REVIEW, "needs_review", evidence, method)
        rec["service"] = ""
    rec["evidence"] = checks.clean_evidence(rec["evidence_raw"])
    return rec


def preamble_risks(service: dict) -> list[dict]:
    """PRE-1: raised when the contract does not make the type of service clear anywhere (answer «لا»)."""
    risk_id, name, kind = spec.RISKS["R01"]
    fired = service["status"] == "found" and service["value"] == spec.NO
    return [risk(risk_id, name, kind, fired, evidence_ok=True, clauses=["C000"] if fired else None)]


def extract(clauses: list[dict], input_type: str = "pdf", client=None, model: str | None = None) -> dict:
    """{"status", "version", "fields": {...}, "provider_party": {...}, "service_stated": {...}, "risks": [...],
    "notes": [...]}"""
    text = contract_text(clauses, input_type)
    if sum(c.isalpha() for c in text) < 70:          # the notebook's text_quality threshold
        return {"status": "no_text", "version": spec.VERSION, "fields": None, "provider_party": None,
                "service_stated": None, "risks": [], "notes": []}
    notes = []
    raw, error = semantic_extract(text, client=client, model=model)
    if raw is None:
        return {"status": "failed", "version": spec.VERSION, "fields": None, "provider_party": None,
                "service_stated": None, "risks": [], "notes": ["Semantic model unavailable: " + (error or "")]}
    fields = checks.verify_model_fields(raw, text)
    fields = checks.finalize_fields(None, fields, notes)
    service = verify_service(raw, text)
    if len(text) > spec.MAX_CHARS:
        notes.append(f"Contract text longer than {spec.MAX_CHARS} characters; only the first part was read")
    return {"status": "ok", "version": spec.VERSION, "fields": fields,
            "provider_party": verify_provider(raw, text), "service_stated": service,
            "risks": preamble_risks(service), "notes": notes}


__all__ = ["extract", "contract_text", "semantic_extract", "verify_provider", "verify_service", "preamble_risks",
           "BLANK", "MISSING", "REVIEW"]
