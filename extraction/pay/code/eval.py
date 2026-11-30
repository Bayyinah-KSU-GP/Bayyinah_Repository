"""Evaluates PAY on its reference answers (requires the key in app/backend/.env or OPENAI_API_KEY).

    python -m extraction.pay.code.eval            run the model, save results, evaluate
    python -m extraction.pay.code.eval --no-run   evaluate saved results only

The reference set has 13 development contracts and 20 units written by the team.
The model receives the clause texts only (gold/pay_inputs.json); the reference answers
(gold/pay_gold.json) are opened only for the comparison. The saved answers go through the same
postprocessing and risk rules as in the application (extract.py).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from extraction.common.llm import DEFAULT_MODEL
from extraction.common.units import clauses_text, from_legacy_unit
from extraction.pay.code.extract import GENERAL_KEYS, extract
from extraction.pay.code.postprocess import postprocess
from extraction.common.risk_types import PRESENT, REVIEW
from extraction.pay.code.risks import num, run_risks
from extraction.pay.code.schema import GENERAL, PROMPT_VERSION

HERE = Path(__file__).parent
ENV_FILE = HERE.parents[2] / "app" / "backend" / ".env"


def load_env():
    """Reads the key from the server's .env file when it exists (the key is never written anywhere else)."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    if ENV_FILE.exists():
        load_dotenv(ENV_FILE)


INPUTS = HERE / "gold" / "pay_inputs.json"
GOLD = HERE / "gold" / "pay_gold.json"


def run_model(model: str, results_path: Path) -> dict:
    res = json.loads(results_path.read_text(encoding="utf-8")) if results_path.exists() else {}
    units = json.loads(INPUTS.read_text(encoding="utf-8"))
    todo = [u for u in units if res.get(u["unit"]) is None]
    print(f"== {model}: {len(todo)} of {len(units)} remaining")
    for n, u in enumerate(todo, 1):
        r = extract(from_legacy_unit(u), model=model)
        res[u["unit"]] = r["fields"]
        results_path.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
        print(f"  {n}/{len(todo)} {u['unit']} {'✓' if r['fields'] else '✗'}")
    return res


def eqnum(a, b):
    a, b = num(a), num(b)
    return (a is None and b is None) or (a is not None and b is not None and abs(a - b) < 0.5)


def _money(i):
    return num(i.get("amount")), num(i.get("percent"))


def _inst_scores(gi: list, pi: list) -> dict:
    """Installments are compared by content, not by count: triggers, periods, amounts or percentages."""
    trig = {t for i in gi for t in i["triggers"]} == {t for i in pi for t in i["triggers"]}
    days = sorted(x for x in (num(i["days"]) for i in gi) if x is not None) == \
        sorted(x for x in (num(i["days"]) for i in pi) if x is not None)
    ga = sorted(a for a, _ in map(_money, gi) if a is not None)
    pa = sorted(a for a, _ in map(_money, pi) if a is not None)
    gp = sorted(p for _, p in map(_money, gi) if p is not None)
    pp = sorted(p for _, p in map(_money, pi) if p is not None)
    money = (bool(ga) and ga == pa) or (bool(gp) and gp == pp) or not (ga or gp or pa or pp)
    return {"triggers": trig, "periods": days, "amounts": money}


def compare(res: dict) -> dict:
    """Compares the model answers with the reference answers, with the experiment's measures (notebook cell 16):
    field accuracy, installments, share of quotes found in the text, and risks (correct / false alarm / missed /
    needs review), per source."""
    from extraction.common.evidence import found
    from extraction.pay.code.risks import to_values

    gold = json.loads(GOLD.read_text(encoding="utf-8"))
    units = {u["unit"]: u for u in json.loads(INPUTS.read_text(encoding="utf-8"))}
    report: dict = {}
    for uid, g in gold.items():
        out = res.get(uid)
        if out is None:
            continue
        text = clauses_text(from_legacy_unit(units[uid]))
        out = postprocess(out, text)  # as in extract(), so the raw saved answers are measured the same way
        src = units[uid].get("source", "؟")
        R = report.setdefault(src, {"fields": [0, 0], "installments": {"triggers": [0, 0], "periods": [0, 0], "amounts": [0, 0]},
                                    "evidence": [0, 0],
                                    "risks": {"correct": 0, "false_alarm": 0, "missed": 0, "needs_review": 0}})
        ex = g.get("exclude", {})
        d = to_values(out, GENERAL_KEYS)
        # fields
        for k, q, t, o in GENERAL:
            if k in ex or t == "نص":
                continue
            pv, gv = d[k], g[k]
            ok = set(pv or []) == set(gv or []) if k == "late_effects" else (eqnum(pv, gv) if t == "رقم" else pv == gv)
            R["fields"][0] += ok
            R["fields"][1] += 1
        # installments
        if "inst" not in ex:
            for name, ok in _inst_scores(g["inst"], d["inst"]).items():
                R["installments"][name][0] += ok
                R["installments"][name][1] += 1
        # quotes
        evs = [out[k]["evidence"] for k, *_ in GENERAL if str(out[k]["evidence"]).strip()]
        evs += [i["evidence"] for i in out["installments"]]
        for e in evs:
            R["evidence"][0] += found(e, text)
            R["evidence"][1] += 1
        # risks, exactly as the application decides them
        exp = set(g["expected_risks"])
        for r in run_risks(out, text, GENERAL_KEYS, exclude=ex):
            code = r["risk_id"].removeprefix("PAY-")
            rv, pred = r["status"] == REVIEW, r["status"] == PRESENT
            R["risks"]["needs_review"] += rv
            R["risks"]["correct"] += (code in exp) and pred
            R["risks"]["false_alarm"] += (code not in exp) and pred
            R["risks"]["missed"] += (code in exp) and not pred

    def rate(x):
        return round(x[0] / x[1], 3) if x[1] else None

    return {src: {"field_accuracy": rate(R["fields"]),
                  "installments": {k: rate(v) for k, v in R["installments"].items()},
                  "evidence_found": rate(R["evidence"]),
                  "risks": R["risks"]} for src, R in report.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--no-run", action="store_true")
    a = ap.parse_args()
    load_env()
    # one answers file per prompt version: a run resumes where it stopped and never mixes versions
    path = HERE / "gold" / f"results_{a.model}_{PROMPT_VERSION}.json"
    res = json.loads(path.read_text(encoding="utf-8")) if a.no_run else run_model(a.model, path)
    print(json.dumps(compare(res), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
