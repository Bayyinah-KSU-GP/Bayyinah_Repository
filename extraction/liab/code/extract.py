"""Unified interface for LIAB: extract(contract) → {fields, risks, ...} (same shape as the other categories).
The model decides the risks, as in the notebook (extraction/common/model_risks.py)."""
from __future__ import annotations

from extraction.common.model_risks import ModelRiskCategory
from extraction.liab.code import spec

ENGINE = ModelRiskCategory(spec)
CATEGORY = ENGINE.category
PROMPT_VERSION = ENGINE.prompt_version


def extract(contract, model=None, client=None) -> dict:
    return ENGINE.extract(contract, model=model, client=client)
