"""PBI-08: simplified Arabic explanation of the meaning of each analyzed clause.

Hybrid approach: the generative model explains the clause text itself; the taxonomy reference
(legal_reference.json, built from the legal knowledge review sheet) is passed only as optional
background and is never evidence that a risk exists in this contract.

Contract with the rest of the system: build() always returns {unit_id: text | None}. None means
"explanation unavailable" and the interface says so. Nothing here may stop the analysis.
"""
from __future__ import annotations

import json
import logging
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from extraction.common import llm  # noqa: E402

log = logging.getLogger("bayyinah.explain")

CHUNK = 8        # clauses per request: keeps prompts short and one failure from losing everything
MAX_LEN = 600    # characters; a longer "simple" explanation is not simple

SYSTEM = (
    "قد تصلك أمثلة مرجعية عامة من جدول المخاطر، وهي ليست حكمًا على هذا البند ولا دليلًا على وجود خطر. "
    "اشرح معنى كل بند عقد بالعربية الواضحة في جملة أو جملتين، بلغة يفهمها من ليس لديه خلفية قانونية. "
    "التزم بنص البند من حيث المعنى، ولا تضف حقوقًا أو التزامات أو معلومات أو نصائح قانونية غير موجودة فيه. "
    "اكتب المبالغ والنسب والمدد والتواريخ كما وردت في البند تمامًا، ولا تحسب أو تستنتج أرقامًا جديدة. "
    "لا تنقل شرح خطر عام بوصفه معنى البند، ولا تفترض أن الخطر متحقق. "
    "إذا تعذر فهم البند بثقة أرجع null. أجب حسب JSON schema فقط."
)
SCHEMA = {
    "type": "object", "additionalProperties": False,
    "properties": {"items": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "properties": {"unit_id": {"type": "string"}, "explanation": {"type": ["string", "null"]}},
        "required": ["unit_id", "explanation"]}}},
    "required": ["items"],
}

REFERENCE = Path(__file__).with_name("legal_reference.json")
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫٬", "0123456789.,")


def enabled() -> bool:
    return os.getenv("BAYYINAH_EXPLAIN_CLAUSES", "on").strip().lower() not in {"0", "off", "false", "no"}


def reference_for_category(code: str) -> list[dict]:
    """Up to three taxonomy examples of the category: background only, never a finding."""
    if code == "OTHER" or not REFERENCE.is_file():
        return []
    try:
        entries = json.loads(REFERENCE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [{"risk_description": x["risk_description"], "general_explanation": x["general_explanation"]}
            for x in entries if str(x.get("risk_id", "")).split("-")[0] == code][:3]


def _numbers(text: str) -> set[str]:
    """Figures that matter in a contract: amounts, percentages, durations (two digits or more).
    Single digits are ignored because a model may legitimately write 'ثلاثة' as '3'."""
    found = set()
    for token in re.findall(r"\d[\d,.]*", str(text).translate(_DIGITS)):
        token = token.strip(",.").replace(",", "")
        if len(token.replace(".", "")) >= 2:
            found.add(token)
    return found


def faithful(clause_text: str, explanation: str) -> bool:
    """Cheap guard against the worst failure: an explanation that invents or changes a figure."""
    if not explanation or len(explanation) > MAX_LEN:
        return False
    return _numbers(explanation) <= _numbers(clause_text)


def _jobs(units: list[dict]) -> list[tuple[str, list[dict]]]:
    groups: dict[str, list[dict]] = {}
    for u in units:
        if not str(u.get("text") or "").strip():
            continue
        cats = [c for c in (u.get("categories") or []) if c != "OTHER"]
        groups.setdefault(cats[0] if cats else "OTHER", []).append(u)
    return [(code, group[i:i + CHUNK]) for code, group in groups.items() for i in range(0, len(group), CHUNK)]


def build(units: list[dict], client=None, max_workers: int = 4) -> dict[str, str | None]:
    """{unit_id: explanation or None} for every unit. Failures become None and are logged."""
    result: dict[str, str | None] = {str(u["unit_id"]): None for u in units}

    def run(job):
        code, group = job
        payload = {"reference_only_not_verified": reference_for_category(code),
                   "clauses": [{"unit_id": str(u["unit_id"]), "text": u["text"]} for u in group]}
        return llm.call_json(SYSTEM, json.dumps(payload, ensure_ascii=False), SCHEMA,
                             "clause_explanations", client=client)

    jobs = _jobs(units)
    if not jobs:
        return result
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(run, job): job for job in jobs}
        for future in as_completed(futures):
            code, group = futures[future]
            try:
                reply = future.result()
            except Exception:  # noqa: BLE001 - the explanation is optional, the analysis is not
                log.exception("explanation request failed (category %s)", code)
                continue
            if not isinstance(reply, dict):
                log.warning("no explanation reply for category %s (%d clauses)", code, len(group))
                continue
            by_id = {str(u["unit_id"]): u for u in group}
            for item in reply.get("items") or []:
                if not isinstance(item, dict):
                    continue
                uid, value = str(item.get("unit_id")), item.get("explanation")
                unit = by_id.get(uid)
                if unit is None or not isinstance(value, str) or not value.strip():
                    continue
                if faithful(unit["text"], value):
                    result[uid] = value.strip()
                else:
                    log.warning("explanation of %s rejected: figures not found in the clause, or too long", uid)
    return result
