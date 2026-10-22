"""Preamble extraction in the application: contract title, date, city, the two parties and their roles,
and which party is the service provider.

Same steps as the notebook's text path (extract_contract without page images or the name audit):
  1. One model request on the contract text (the notebook's instructions, plus the team's provider question).
  2. verify_model_fields: a value is kept only if its quoted evidence is found in the text; the blank-date rule.
  3. finalize_fields: clean values and evidence, quality flags.
The provider answer is kept only if it is one of the two parties and its evidence is found in the text.

Input: the clauses of the API response, in order (the preamble is C000). Like the notebook, the model sees the whole
contract text (first 22000 characters), not the preamble alone, because a role is often explained only in the
obligations later in the contract.
"""
from __future__ import annotations

import json
import time

from extraction.common import llm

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
        {"role": "system", "content": spec.SYSTEM_PROMPT + spec.PROVIDER_PROMPT},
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


def extract(clauses: list[dict], input_type: str = "pdf", client=None, model: str | None = None) -> dict:
    """{"status", "version", "fields": {...}, "provider_party": {...}, "notes": [...]}"""
    text = contract_text(clauses, input_type)
    if sum(c.isalpha() for c in text) < 70:          # the notebook's text_quality threshold
        return {"status": "no_text", "version": spec.VERSION, "fields": None, "provider_party": None, "notes": []}
    notes = []
    raw, error = semantic_extract(text, client=client, model=model)
    if raw is None:
        return {"status": "failed", "version": spec.VERSION, "fields": None, "provider_party": None,
                "notes": ["Semantic model unavailable: " + (error or "")]}
    fields = checks.verify_model_fields(raw, text)
    fields = checks.finalize_fields(None, fields, notes)
    return {"status": "ok", "version": spec.VERSION, "fields": fields,
            "provider_party": verify_provider(raw, text), "notes": notes}


__all__ = ["extract", "contract_text", "semantic_extract", "verify_provider", "BLANK", "MISSING", "REVIEW"]
