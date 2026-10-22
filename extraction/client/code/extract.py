"""Unified interface for CLIENT: extract(contract) → {fields, risks, ...} (same shape as PAY)."""
from __future__ import annotations

from extraction.common.notebook_category import NotebookCategory
from extraction.client.code import risks, spec

ENGINE = NotebookCategory(spec, risks)
CATEGORY = ENGINE.category
PROMPT_VERSION = ENGINE.prompt_version


def extract(contract, model=None, client=None) -> dict:
    return ENGINE.extract(contract, model=model, client=client)
