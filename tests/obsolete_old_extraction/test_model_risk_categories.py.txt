"""COPY and LIAB, converted as they are (the model decides the risks): same text as the notebooks, the saved
notebook answers reproduce the notebook results, and extract works end to end (no API key needed)."""
import json
import re
from importlib import import_module
from pathlib import Path

import pytest
from openpyxl import load_workbook

from extraction.common import display

ROOT = Path(__file__).resolve().parents[1] / "extraction"
NOTEBOOK = {"copy": "copy_experiment_v3.ipynb", "liab": "liab_experiment_v2.ipynb"}
RESULTS = {"copy": "copy_results_v3.xlsx", "liab": "liab_results_v2.xlsx"}


def _notebook_ns(cat):
    nb = json.loads((ROOT / cat / NOTEBOOK[cat]).read_text(encoding="utf-8"))
    cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    settings, logic = cells[1], cells[3]
    drop = r"^(import pandas.*|from openai.*|assert GOLD_FILE.*)$"
    ns = {}
    exec(re.sub(drop, "", settings, flags=re.M), ns)
    # the logic cell, without the parts that need the reference file
    logic = re.sub(r"^GOLD_RISKS.*?(?=^SYSTEM = )", "", logic, flags=re.M | re.S)
    exec("import re, unicodedata\n" + logic, ns)
    return ns


@pytest.mark.parametrize("cat", sorted(NOTEBOOK))
def test_same_text_as_the_notebook(cat):
    spec = import_module(f"extraction.{cat}.code.spec")
    ns = _notebook_ns(cat)
    assert spec.SYSTEM == ns["SYSTEM"] and spec.RISKS == ns["RISKS"]
    if "FIELDS" in ns:
        assert spec.FIELDS == ns["FIELDS"]
    else:   # LIAB reads its questions from the guide sheet of the reference file, as the notebook does
        wb = load_workbook(ROOT / cat / f"{cat}_gold.xlsx", read_only=True, data_only=True)
        rows = [r for r in list(wb["طريقة التعبئة"].iter_rows(values_only=True))[1:] if r[0] is not None]
        assert spec.FIELDS == {str(r[0]): (str(r[1]), str(r[3])) for r in rows}
        ns["FIELDS"] = spec.FIELDS
    make = ns.get("make_prompt") or ns.get("prompt_for")
    items = [("C1", "نص البند الأول"), ("C2", "نص البند الثاني")]
    make.__globals__["FIELDS"] = spec.FIELDS
    assert spec.make_prompt("U1", items) == make("U1", items)


@pytest.mark.parametrize("cat", sorted(NOTEBOOK))
def test_saved_notebook_answers_reproduce_the_notebook_results(cat):
    ev = import_module(f"extraction.{cat}.code.eval")
    wb = load_workbook(ROOT / cat / RESULTS[cat], read_only=True, data_only=True)
    rows = list(wb["المخرجات"].iter_rows(values_only=True))
    res = {r[rows[0].index("unit")]: json.loads(r[rows[0].index("json")]) for r in rows[1:] if r[0]}
    units = json.loads((ROOT / cat / "code" / "gold" / f"{cat}_inputs.json").read_text(encoding="utf-8"))
    gold = json.loads((ROOT / cat / "code" / "gold" / f"{cat}_gold.json").read_text(encoding="utf-8"))
    out = ev.compare(units, gold, res)
    for r in out["risks"].values():   # the notebooks: every reference risk found, no false alarm, nothing to review
        assert r == {"correct": 1, "false_alarm": 0, "missed": 0, "needs_review": 0}


class _Client:
    def __init__(self, answer):
        self.chat, self.completions, self.answer = self, self, answer

    def create(self, **kw):
        assert kw["response_format"] == {"type": "json_object"}
        msg = type("M", (), {"content": json.dumps(self.answer, ensure_ascii=False)})
        return type("R", (), {"choices": [type("C", (), {"message": msg})]})


@pytest.mark.parametrize("cat", sorted(NOTEBOOK))
def test_extract_end_to_end(cat):
    spec = import_module(f"extraction.{cat}.code.spec")
    mod = import_module(f"extraction.{cat}.code.extract")
    text = "يحق للطرف الأول تعديل نسخة العقد بعد توقيعها دون موافقة الطرف الثاني."
    first = next(iter(spec.RISKS))
    answer = {"fields": {k: {"value": "لا", "evidence": "", "clause_id": ""} for k in spec.FIELDS},
              "risks": {r: {"detected": r == first, "evidence": "تعديل نسخة العقد" if r == first else "",
                            "clause_id": "C1" if r == first else ""} for r in spec.RISKS}}
    r = mod.extract({"contract_id": "T", "clauses": [{"id": "C1", "text": text}]}, client=_Client(answer))
    status = {x["risk_id"]: x["status"] for x in r["risks"]}
    assert status[first] == "موجود" and list(status.values()).count("غير موجود") == len(spec.RISKS) - 1
    assert all(x["kind"] in ("خطر", "تنبيه") for x in r["risks"])
    assert display.build(r, spec)["fields"]
