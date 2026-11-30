"""DISP, COPY and LIAB decide their risks with rules (risks.py), like the other categories."""
import sys
from importlib import import_module
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.mark.parametrize("cat", ["disp", "copy", "liab"])
def test_rules_cover_every_declared_risk(cat):
    risks = import_module(f"extraction.{cat}.code.risks")
    fired = risks.evaluate({})                       # no answers at all must not crash (a rule may fire on a missing term)
    assert set(fired) == set(risks.RISKS)
    assert all(isinstance(v, bool) for v in fired.values())
    for code in risks.RISKS:
        assert code in risks.RISK_EVIDENCE           # every risk says which answer supports it


@pytest.mark.parametrize("cat", ["disp", "copy", "liab"])
def test_risk_ids_use_the_category_code_and_known_levels(cat):
    risks = import_module(f"extraction.{cat}.code.risks")
    spec = import_module(f"extraction.{cat}.code.spec")
    for rid, name, level in risks.RISKS.values():
        assert rid.startswith(spec.CATEGORY + "-") and name.strip()
        assert level in {"خطر", "تنبيه", "فحص"}
