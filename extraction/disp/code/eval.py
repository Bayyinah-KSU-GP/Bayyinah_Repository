"""Evaluates DISP on its reference answers with the notebook's comparison (requires the key in app/backend/.env).

    python -m extraction.disp.code.eval            run the model, save results, evaluate
    python -m extraction.disp.code.eval --no-run   evaluate saved results only

Fields are compared as in disp_experiment_v2.ipynb (durations, forum and institution normalized); risks are the
code rules applied to the model's answers, compared with the reference risks the notebook built from the
reference answers. Results are saved per model and prompt version (gold/results_<model>_<version>.json).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from extraction.common.evidence import norm
from extraction.common.llm import DEFAULT_MODEL
from extraction.disp.code import extract as E
from extraction.disp.code import risks, spec

GOLD = Path(__file__).parent / "gold"


def _clean(v):
    if v is None or (isinstance(v, float) and v != v):
        return None
    return v.strip() if isinstance(v, str) else v


def _duration(value):
    s = norm(value)
    if s in ("غير مذكور", "غير مذكوره", ""):
        return None
    business = bool(re.search(r"\b(?:عمل|العمل)\b", s))
    if re.fullmatch(r"(?:اسبوع|اسبوع واحد|اسبوعا|اسبوعا واحدا)", s):
        return (7, business)
    m = re.search(r"(?<!\d)(\d+)(?!\d)\s*(?:يوم|ايام|يوما|يومي)", s)
    return (int(m.group(1)), business) if m else s


def _forum(value):
    s = norm(value)
    return "القضاء والتحكيم" if "القضاء" in s and "التحكيم" in s else s


def same(field, gold, pred):
    a, b = _clean(gold), _clean(pred)
    if a is None or b is None:
        return a is None and b is None
    if field == "amicable_deadline":
        return _duration(a) == _duration(b)
    if field == "dispute_forum":
        return _forum(a) == _forum(b)
    if field == "arbitration_institution":
        strip = lambda x: norm(re.sub(r"\(\s*SCCA\s*\)", "", str(x), flags=re.I))  # noqa: E731
        return strip(a) == strip(b)
    return norm(a) == norm(b)


def reference_risks(answer: dict) -> dict:
    """The notebook's GOLD_RISKS, from the reference answers."""
    forum, selection, inst = str(answer["dispute_forum"]), str(answer["forum_selection"]), str(answer["arbitration_institution"])
    return {"DISP-R01": forum == "غير مذكور",
            "DISP-R02": "التحكيم" in forum and inst == "غير مذكور" and selection == "بدائل غير محسومة",
            "DISP-R03": selection == "بدائل غير محسومة"}


def compare(units, gold, results):
    fields = {k: [0, 0] for k in spec.FIELDS}
    rk = {rid: {"correct": 0, "false_alarm": 0, "missed": 0, "needs_review": 0} for rid, *_ in risks.RISKS.values()}
    for u in units:
        out = results.get(u["unit"])
        if not out:
            continue
        for k in spec.FIELDS:
            fields[k][0] += same(k, gold[u["unit"]][k], out[k]["value"])
            fields[k][1] += 1
        contract = {"contract_id": u["unit"], "clauses": [{"id": i, "text": t} for i, t in u["clauses"]]}
        exp = reference_risks(gold[u["unit"]])
        for r in E.run_risks(out, contract):
            pred = r["status"] == "موجود"
            rk[r["risk_id"]]["needs_review"] += r["status"] == "يحتاج مراجعة"
            rk[r["risk_id"]]["correct"] += exp[r["risk_id"]] and pred
            rk[r["risk_id"]]["false_alarm"] += (not exp[r["risk_id"]]) and pred
            rk[r["risk_id"]]["missed"] += exp[r["risk_id"]] and not pred
    return {"fields": {k: f"{a}/{n}" for k, (a, n) in fields.items()}, "risks": rk}


def main():
    from extraction.pay.code.eval import load_env
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=None)
    ap.add_argument("--no-run", action="store_true")
    a = ap.parse_args()
    load_env()
    model = a.model or spec.MODEL or DEFAULT_MODEL
    units = json.loads((GOLD / "disp_inputs.json").read_text(encoding="utf-8"))
    gold = json.loads((GOLD / "disp_gold.json").read_text(encoding="utf-8"))
    path = GOLD / f"results_{model}_{E.PROMPT_VERSION}.json"
    res = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if not a.no_run:
        todo = [u for u in units if not res.get(u["unit"])]
        print(f"== DISP {E.PROMPT_VERSION} / {model}: {len(todo)} of {len(units)} remaining")
        for n, u in enumerate(todo, 1):
            r = E.extract({"contract_id": u["unit"], "clauses": [{"id": i, "text": t} for i, t in u["clauses"]]},
                          model=model)
            res[u["unit"]] = r["fields"]
            path.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
            print(f"  {n}/{len(todo)} {u['unit']} {'✓' if r['fields'] else '✗'}")
    print(json.dumps(compare(units, gold, res), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
