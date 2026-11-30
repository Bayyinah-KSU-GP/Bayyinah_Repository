"""Category registry: the single connection point between classification and extraction.

run_contract takes the contract's clauses with their predicted categories, groups the clauses of each category,
runs every registered category and returns all results in the unified shape.
"""
from __future__ import annotations

from importlib import import_module
import logging
import os
import time

_LOG = logging.getLogger(__name__)

# category code -> module that provides extract(contract)
CATEGORIES: dict[str, str] = {
    "PAY": "extraction.pay.code.extract",
    "CHG": "extraction.chg.code.extract",
    "END": "extraction.end.code.extract",
    "LAW": "extraction.law.code.extract",
    "SCOPE": "extraction.scope.code.extract",
    "TIME": "extraction.time.code.extract",
    "CLIENT": "extraction.client.code.extract",
    "CONF": "extraction.conf.code.extract",
    "IP": "extraction.ip.code.extract",
    "REL": "extraction.rel.code.extract",
    "DISP": "extraction.disp.code.extract",
    "COPY": "extraction.copy.code.extract",
    "LIAB": "extraction.liab.code.extract",
}


def group_by_category(contract_id: str, clauses: list[dict]) -> dict[str, dict]:
    """clauses: [{"id", "text", "labels": ["PAY", "TIME"]}] from the classifier; a clause may belong to several
    categories."""
    groups: dict[str, dict] = {}
    for c in clauses:
        for lab in c.get("labels", []):
            groups.setdefault(lab, {"contract_id": contract_id, "clauses": []})
            groups[lab]["clauses"].append({"id": c["id"], "text": c["text"]})
    return groups


def spec_of(category: str):
    """spec.py of a registered category (same package as its extract module): labels for the interface."""
    return import_module(CATEGORIES[category].rsplit(".", 1)[0] + ".spec")


def run_contract(contract_id: str, clauses: list[dict], **kw) -> dict[str, dict]:
    """Runs every registered category. A category with no clause in the contract returns an empty result.
    Categories run in parallel (one request each), so the time is about that of the slowest category."""
    from concurrent.futures import ThreadPoolExecutor

    groups = group_by_category(contract_id, clauses)
    modules = {cat: import_module(module) for cat, module in CATEGORIES.items()}

    # Retry failed categories independently; successful category outputs are never rerun.
    try:
        max_attempts = min(5, max(1, int(os.getenv("BAYYINAH_CATEGORY_ATTEMPTS", "3"))))
    except ValueError:
        max_attempts = 3

    def run(cat):
        contract = groups.get(cat, {"contract_id": contract_id, "clauses": []})
        # Do not call the provider for categories with no classified clauses.
        if not contract["clauses"]:
            return {"category": cat, "contract_id": contract_id, "fields": None,
                    "risks": [], "error": "لا توجد بنود من هذه الفئة في العقد"}
        last_result = None
        for attempt in range(max_attempts):
            try:
                result = modules[cat].extract(contract, **kw)
                if not isinstance(result, dict):
                    raise TypeError("Category extractor returned a non-dictionary result")
                if not result.get("error") and result.get("fields") is not None:
                    return result
                last_result = result
                _LOG.warning("Category %s extraction attempt %d unsuccessful: %s",
                             cat, attempt + 1, result.get("error", "missing fields"))
            except Exception as exc:  # failures must not stop other categories
                _LOG.exception("Category %s extraction attempt %d raised %s", cat, attempt + 1, type(exc).__name__)
                last_result = {"category": cat, "contract_id": contract_id, "fields": None,
                               "risks": [], "error": f"خطأ أثناء تحليل الفئة: {type(exc).__name__}"}
            if attempt + 1 < max_attempts:
                # Back off between category retries to ease transient rate limits.
                time.sleep(min(12, 2 * (attempt + 1)))
        _LOG.error("Category %s failed after %d attempts; other categories are preserved. Error: %s",
                   cat, max_attempts, (last_result or {}).get("error"))
        return last_result

    # Bound concurrent provider calls to reduce bursts and intermittent throttling.
    # Can be tuned without code changes; never exceed the registered categories.
    try:
        workers = int(os.getenv("BAYYINAH_EXTRACTION_WORKERS", "3"))
    except ValueError:
        workers = 3
    workers = min(len(CATEGORIES), max(1, workers))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {cat: pool.submit(run, cat) for cat in CATEGORIES}
        return {cat: f.result() for cat, f in futures.items()}
