"""Categories converted from the experiment notebooks: same prompt as the notebook, rules reproduce the
reference answers' risks, and the unified extract interface works end to end (no API key needed)."""
import json
import re
from importlib import import_module
from pathlib import Path

import pytest

from extraction.common import display
from extraction.common.notebook_eval import check_gold

ROOT = Path(__file__).resolve().parents[1] / "extraction"
CONVERTED = {"chg": "chg_experiment.ipynb", "end": "end_experiment.ipynb", "law": "law_experiment.ipynb",
             "scope": "scope_experiment.ipynb", "time": "time_experiment.ipynb",
             "client": "client_experiment_v3.ipynb",
             "conf": "conf_experiment_v2.ipynb",
             "ip": "ip_experiment_v2.ipynb",
             "rel": "rel_experiment_v2.ipynb"}


def notebook_prompt(cat, notebook):
    """SYSTEM and SCHEMA as the notebook builds them (settings and question cells executed as written)."""
    nb = json.loads((ROOT / cat / notebook).read_text(encoding="utf-8"))
    cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    settings = next(c for c in cells if re.search(r"^CATEGORY\s*=", c, re.M))
    spec_cell = next(c for c in cells if "SPEC = [" in c)
    settings = "\n".join(line for line in settings.splitlines() if "pandas" not in line)
    ns = {"print": lambda *a, **k: None}
    exec(settings, ns)
    exec(spec_cell, ns)
    return ns["SYSTEM"], ns["SCHEMA"]


PROMPT_REVISIONS = {
    "law": {
        "forum": ("الجهة القضائية المختصة بنظر النزاع في المملكة",),
        "law_text": ("لا تكررها ضمن other_terms",),
    },
    "scope": {
        "quality": ("وليس الضوابط الإدارية أو التنظيمية", "غير مذكور"),
    },
    "time": {
        "delivery_count": ("الخدمة تُقدَّم عند الطلب", "عبارة «عند الطلب» وحدها لا تكفي"),
    },
}


def _prompt_questions(system):
    return {line.split(":", 1)[0][2:]: line for line in system.splitlines()
            if line.startswith("- ") and ":" in line}


@pytest.mark.parametrize("cat", sorted(CONVERTED))
def test_prompt_identical_to_notebook(cat):
    spec = import_module(f"extraction.{cat}.code.spec")
    system, schema = notebook_prompt(cat, CONVERTED[cat])
    assert spec.SCHEMA == schema
    revised = PROMPT_REVISIONS.get(cat, {})
    if not revised:
        assert spec.SYSTEM == system
        return

    original_lines = system.splitlines()
    current_lines = spec.SYSTEM.splitlines()
    assert len(current_lines) == len(original_lines)
    for before, after in zip(original_lines, current_lines):
        if before == after:
            continue
        assert before.startswith("- ") and after.startswith("- ")
        field = before.split(":", 1)[0][2:]
        assert field in revised
        assert after.split(":", 1)[0] == before.split(":", 1)[0]
    original_questions = _prompt_questions(system)
    updated_questions = _prompt_questions(spec.SYSTEM)
    assert original_questions.keys() == updated_questions.keys()
    for field, phrases in revised.items():
        assert original_questions[field] != updated_questions[field]
        assert all(phrase in updated_questions[field] for phrase in phrases)


@pytest.mark.parametrize("cat", sorted(CONVERTED))
def test_rules_reproduce_reference_risks(cat):
    engine = import_module(f"extraction.{cat}.code.extract").ENGINE
    gold = json.loads((ROOT / cat / "code" / "gold" / f"{cat}_gold.json").read_text(encoding="utf-8"))
    assert check_gold(engine, gold) == []


class _Client:
    """Fake generative AI client answering with the reference answers of one unit."""
    def __init__(self, answer):
        self.chat, self.completions, self.answer, self.prompts = self, self, answer, []

    def create(self, **kw):
        self.prompts.append(kw["messages"])
        msg = type("M", (), {"content": json.dumps(self.answer, ensure_ascii=False)})
        return type("R", (), {"choices": [type("C", (), {"message": msg})]})


@pytest.mark.parametrize("cat", sorted(CONVERTED))
def test_extract_end_to_end(cat):
    from extraction.common.notebook_eval import parse_gold
    mod = import_module(f"extraction.{cat}.code.extract")
    engine = mod.ENGINE
    units = json.loads((ROOT / cat / "code" / "gold" / f"{cat}_inputs.json").read_text(encoding="utf-8"))
    gold = json.loads((ROOT / cat / "code" / "gold" / f"{cat}_gold.json").read_text(encoding="utf-8"))
    u = units[0]
    g = parse_gold(engine, gold[u["unit"]])
    answer = {k: {"value": g.get(k, ""), "evidence": "", "clause": ""} for k, *_ in engine.spec.GEN}
    answer["other_terms"] = []
    client = _Client(answer)
    contract = {"contract_id": u["unit"], "clauses": [{"id": i, "text": t} for i, t in u["clauses"]]}
    r = mod.extract(contract, client=client)
    assert r["error"] is None and r["category"] == engine.category
    assert client.prompts[0][0]["content"] == engine.spec.SYSTEM
    assert client.prompts[0][1]["content"].startswith(f"بنود {engine.category}:\n<<<\n[")
    assert {x["risk_id"] for x in r["risks"]} == {v[0] for v in engine.risks.RISKS.values()}
    shown = display.build(r, engine.spec)
    assert all(f["label"] for f in shown["fields"])


def test_client_general_wording_risk_quotes_the_general_question():
    """CLIENT-R1 fires from either question; its quote comes from the one answered «عام أو غير محدد»."""
    engine = import_module("extraction.client.code.extract").ENGINE
    text = "يلتزم العميل بتقديم الدعم والمعلومات اللازمة لأداء المهام."
    q = "تقديم الدعم والمعلومات اللازمة"
    out = {"client_information": {"value": "التزام صريح", "evidence": "بتقديم الدعم", "clause": "C4"},
           "client_support": {"value": "التزام عام أو غير محدد", "evidence": q, "clause": "C4"},
           "client_approval": {"value": "غير مذكور", "evidence": "", "clause": ""},
           "client_delay": {"value": "غير مذكور", "evidence": "", "clause": ""}, "other_terms": []}
    contract = {"contract_id": "T", "clauses": [{"id": "C4", "text": text}]}
    r1 = next(r for r in engine.run_risks(out, contract) if r["risk_id"] == "CLIENT-R1")
    assert r1["status"] == "موجود" and r1["evidence"] == q and r1["clauses"] == ["C4"]
