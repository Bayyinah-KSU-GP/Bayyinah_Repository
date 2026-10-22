"""Evaluates COPY on its reference answers with the notebook's comparison (requires the key in app/backend/.env).

    python -m extraction.copy.code.eval            run the model, save results, evaluate
    python -m extraction.copy.code.eval --no-run   evaluate saved results only

Results are saved per model and prompt version (gold/results_<model>_<version>.json).
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path

from extraction.common.llm import DEFAULT_MODEL
from extraction.copy.code import spec
from extraction.copy.code.extract import ENGINE

GOLD = Path(__file__).parent / "gold"


def gold_risks(unit):
    """The notebook's GOLD_RISKS: each risk has one written test unit (C-T01..C-T03)."""
    return {r: unit == {'COPY-R01': 'C-T01', 'COPY-R02': 'C-T02', 'COPY-R03': 'C-T03'}[r] for r in spec.RISKS}


# ---- field comparison, as in the notebook
def clean_value(v):
    if v is None or (isinstance(v,float) and v != v): return None
    if isinstance(v,str): return v.strip()
    return v

def equal_value(field, gold, predicted):
    a,b = clean_value(gold), clean_value(predicted)
    if field == 'copy_count':
        try: return (int(a) if a is not None else None) == (int(b) if b is not None else None)
        except (ValueError,TypeError): return False
    return a == b


def field_ok(field, gold, pred):
    if field == 'copy_count' and pred in ('غير مذكور', '', None):
        pred = None
    if isinstance(gold, str) and gold == '':
        gold = None
    return equal_value(field, gold, pred)


def compare(units, gold, results):
    fields = {k: [0, 0] for k in spec.FIELDS}
    rk = {rid: {"correct": 0, "false_alarm": 0, "missed": 0, "needs_review": 0} for rid in spec.RISKS}
    for u in units:
        out = results.get(u["unit"])
        if not out:
            continue
        contract = {"contract_id": u["unit"], "clauses": [{"id": i, "text": t} for i, t in u["clauses"]]}
        f, risks = ENGINE.parse(out, contract)
        for k in spec.FIELDS:
            fields[k][0] += bool(field_ok(k, gold[u["unit"]][k], f[k]["value"]))
            fields[k][1] += 1
        exp = gold_risks(u["unit"])
        for r in risks:
            pred = r["status"] != "غير موجود"
            rk[r["risk_id"]]["needs_review"] += r["status"] == "يحتاج مراجعة"
            rk[r["risk_id"]]["correct"] += exp[r["risk_id"]] and pred
            rk[r["risk_id"]]["false_alarm"] += (not exp[r["risk_id"]]) and pred
            rk[r["risk_id"]]["missed"] += exp[r["risk_id"]] and not pred
    return {"fields": {k: f"{a}/{n}" for k, (a, n) in fields.items()}, "risks": rk}


def main():
    from extraction.common.llm import call_json
    from extraction.pay.code.eval import load_env
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=None)
    ap.add_argument("--no-run", action="store_true")
    a = ap.parse_args()
    load_env()
    model = a.model or spec.MODEL or DEFAULT_MODEL
    units = json.loads((GOLD / "copy_inputs.json").read_text(encoding="utf-8"))
    gold = json.loads((GOLD / "copy_gold.json").read_text(encoding="utf-8"))
    path = GOLD / f"results_{model}_{ENGINE.prompt_version}.json"
    res = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if not a.no_run:
        todo = [u for u in units if not res.get(u["unit"])]
        print(f"== COPY {ENGINE.prompt_version} / {model}: {len(todo)} of {len(units)} remaining")
        for n, u in enumerate(todo, 1):
            items = [(i, t) for i, t in u["clauses"]]
            obj = call_json(spec.SYSTEM, spec.make_prompt(u["unit"], items), None, "copy", model=model)
            ok = bool(obj) and isinstance(obj.get("fields"), dict) and isinstance(obj.get("risks"), dict)
            res[u["unit"]] = obj if ok else None
            path.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
            print(f"  {n}/{len(todo)} {u['unit']} {'✓' if ok else '✗'}")
    print(json.dumps(compare(units, gold, res), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
