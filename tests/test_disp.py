"""DISP: same questions and instructions as disp_experiment_v2.ipynb (minus the risk lines), rules reproduce the
reference risks, and the unified extract interface works end to end (no API key needed)."""
import json
import re
from pathlib import Path

from extraction.common import display
from extraction.disp.code import eval as ev
from extraction.disp.code import extract as E
from extraction.disp.code import risks, spec

ROOT = Path(__file__).resolve().parents[1] / "extraction" / "disp"
RISK_LINES = ("DISP-R0", "لا تُطلق خطرًا")   # notebook lines about the risks, removed on purpose


def _notebook():
    nb = json.loads((ROOT / "disp_experiment_v2.ipynb").read_text(encoding="utf-8"))
    cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    ns = {}
    exec(re.sub(r"^(import pandas.*|from openai.*|assert GOLD_FILE.*)$", "", next(c for c in cells if "FIELDS = {" in c),
                flags=re.M), ns)
    system = re.search(r'SYSTEM = """(.*?)"""', next(c for c in cells if "SYSTEM = " in c), re.S).group(1)
    return ns["FIELDS"], system


def test_questions_and_instructions_match_the_notebook():
    fields, system = _notebook()
    assert spec.FIELDS == fields
    nb_lines = [l for l in system.splitlines() if not l.startswith(RISK_LINES)]
    ours = spec.SYSTEM.splitlines()
    changed = {"لكل حقل أرجع value وevidence وclause_id.",
               "أرجع كائن JSON بمفتاح fields فقط. الأدلة اقتباسات حرفية قصيرة من البند."}
    assert [l for l in ours if l not in changed] == [l for l in nb_lines if "risks" not in l and "detected" not in l]
    assert "DISP-R" not in spec.SYSTEM and "الأخطار" not in spec.make_prompt("X", [("1", "نص")])


def test_rules_reproduce_the_reference_risks():
    gold = json.loads((ROOT / "code" / "gold" / "disp_gold.json").read_text(encoding="utf-8"))
    counts = {r: 0 for r in ("DISP-R01", "DISP-R02", "DISP-R03")}
    for answer in gold.values():
        fired = risks.evaluate(answer)
        exp = ev.reference_risks(answer)
        assert {risks.RISKS[k][0]: v for k, v in fired.items()} == exp
        for rid, v in exp.items():
            counts[rid] += v
    assert counts == {"DISP-R01": 2, "DISP-R02": 2, "DISP-R03": 4}   # as in the notebook's results


class _Client:
    def __init__(self, answer):
        self.chat, self.completions, self.answer, self.calls = self, self, answer, []

    def create(self, **kw):
        self.calls.append(kw)
        msg = type("M", (), {"content": json.dumps(self.answer, ensure_ascii=False)})
        return type("R", (), {"choices": [type("C", (), {"message": msg})]})


def test_extract_end_to_end():
    text = "عند تعذر الحل الودي يحال النزاع إلى القضاء أو التحكيم حسب ما يتفق عليه الطرفان."
    answer = {"fields": {k: {"value": "غير مذكور", "evidence": "", "clause_id": ""} for k in spec.FIELDS}}
    answer["fields"]["dispute_forum"] = {"value": "القضاء أو التحكيم", "evidence": "القضاء أو التحكيم", "clause_id": "C9"}
    answer["fields"]["forum_selection"] = {"value": "بدائل غير محسومة", "evidence": "القضاء أو التحكيم", "clause_id": "C9"}
    client = _Client(answer)
    r = E.extract({"contract_id": "T", "clauses": [{"id": "C9", "text": text}]}, client=client)
    assert client.calls[0]["response_format"] == {"type": "json_object"}
    status = {x["risk_id"]: x["status"] for x in r["risks"]}
    assert status == {"DISP-R01": "غير موجود", "DISP-R02": "موجود", "DISP-R03": "موجود"}
    shown = display.build(r, spec)
    assert {f["key"] for f in shown["fields"]} >= {"dispute_forum", "forum_selection"}
