"""Evaluation of a converted category on its reference answers, with the same measures as the notebook.

The model receives the clause texts only (gold/<cat>_inputs.json); the reference answers
(gold/<cat>_gold.json) are opened only for the comparison. Results are saved per prompt version and
model (gold/results_<model>_<version>.json), so a run resumes where it stopped and never mixes versions.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from extraction.common.llm import DEFAULT_MODEL
from extraction.common.units import from_legacy_unit

NOT_A_NUMBER = ("لا ينطبق", "غير مذكور", "null", "None")


def _cell(x):
    return None if x is None or (isinstance(x, float) and x != x) or str(x).strip() == "" else x


def _num(x):
    try:
        if _cell(x) is None or str(x).strip() in NOT_A_NUMBER:
            return None
        return float(str(x).replace(",", ""))
    except (TypeError, ValueError):
        return None


def parse_gold(engine, row: dict) -> dict:
    """Reference answer values in the same form as the model's (notebook parse rules)."""
    g = {}
    for k, q, t, o in engine.spec.GEN:
        x = _cell(row.get(k))
        if t == "رقم":
            g[k] = _num(x)
        elif t == "اختيار متعدد":
            g[k] = [] if x is None else [s.strip() for s in re.split(r"[;؛]", str(x)) if s.strip()]
        elif t != "نص":
            g[k] = None if x is None else str(x).strip()
    return g


def expected_risks(engine, row: dict, g: dict) -> set:
    if "expected_risks" in row:
        return {s.strip() for s in re.split(r"[;؛,]", str(_cell(row.get("expected_risks")) or "")) if s.strip()}
    d = {k: g.get(k) for k, *_ in engine.spec.GEN}
    d["items"] = []
    return {c for c, v in engine.risks.evaluate(d).items() if v}  # END: expected risks follow from the answers


def same(engine, k, pv, gv, aliases) -> bool:
    t = {k_: t_ for k_, q, t_, o in engine.spec.GEN}[k]
    if t == "رقم":
        a, b = _num(pv), _num(gv)
        return (a is None and b is None) or (a is not None and b is not None and abs(a - b) < 0.5)
    if t == "اختيار متعدد":
        return set(pv or []) == set(gv or [])
    alias = aliases.get(k, {})
    return alias.get(pv, pv) == alias.get(gv, gv)


def compare(engine, units: list, gold: dict, results: dict, aliases: dict | None = None) -> dict:
    aliases = aliases or {}
    report: dict = {}
    for u in units:
        uid = u["unit"]
        out = results.get(uid)
        if out is None or uid not in gold:
            continue
        rep = report.setdefault(u.get("source") or "؟", {"fields": [0, 0], "evidence": [0, 0],
                                                         "risks": {"correct": 0, "false_alarm": 0, "missed": 0, "needs_review": 0}})
        contract = from_legacy_unit(u)
        g = parse_gold(engine, gold[uid])
        d = engine.to_values(out)
        for k, q, t, o in engine.spec.GEN:
            if t == "نص":
                continue
            rep["fields"][0] += same(engine, k, d[k], g[k], aliases)
            rep["fields"][1] += 1
            ev = out[k]["evidence"]
            if str(ev).strip():
                rep["evidence"][0] += engine._found(contract, ev, out[k]["clause"])
                rep["evidence"][1] += 1
        fired, exp = engine.risks.evaluate(d), expected_risks(engine, gold[uid], g)
        for c in engine.risks.RISKS:
            rv = bool(fired[c]) and not engine.evidence_ok(contract, out, c)
            pred = bool(fired[c]) and not rv
            rep["risks"]["needs_review"] += rv
            rep["risks"]["correct"] += (c in exp) and pred
            rep["risks"]["false_alarm"] += (c not in exp) and pred
            rep["risks"]["missed"] += (c in exp) and not pred
    rate = lambda x: round(x[0] / x[1], 3) if x[1] else None  # noqa: E731
    return {src: {"field_accuracy": rate(r["fields"]), "evidence_found": rate(r["evidence"]), "risks": r["risks"]}
            for src, r in report.items()}


def check_gold(engine, gold: dict) -> list[str]:
    """Reference answers must use the question options, and (when listed) match the rules' risks."""
    problems = []
    for uid, row in gold.items():
        g = parse_gold(engine, row)
        for k, q, t, o in engine.spec.GEN:
            if t == "اختيار" and g[k] is not None and g[k] not in o:
                problems.append(f"{uid} {k}: {g[k]}")
            if t == "اختيار متعدد" and any(v not in o for v in g[k]):
                problems.append(f"{uid} {k}: {g[k]}")
        if "expected_risks" in row:
            d = {k: g.get(k) for k, *_ in engine.spec.GEN}
            d["items"] = []
            fired = {c for c, v in engine.risks.evaluate(d).items() if v}
            if fired != expected_risks(engine, row, g):
                problems.append(f"{uid}: rules give {sorted(fired)}, expected {sorted(expected_risks(engine, row, g))}")
    return problems


def main(engine, gold_dir: Path, aliases: dict | None = None):
    from extraction.pay.code.eval import load_env  # reads app/backend/.env when present
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=None)
    ap.add_argument("--no-run", action="store_true")
    a = ap.parse_args()
    load_env()
    cat = engine.category.lower()
    model = a.model or getattr(engine.spec, "MODEL", None) or DEFAULT_MODEL
    units = json.loads((gold_dir / f"{cat}_inputs.json").read_text(encoding="utf-8"))
    path = gold_dir / f"results_{model}_{engine.prompt_version}.json"
    res = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if not a.no_run:
        todo = [u for u in units if res.get(u["unit"]) is None]
        print(f"== {engine.category} {engine.prompt_version} / {model}: {len(todo)} of {len(units)} remaining")
        for n, u in enumerate(todo, 1):
            r = engine.extract(from_legacy_unit(u), model=model)
            res[u["unit"]] = r["fields"]
            path.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
            print(f"  {n}/{len(todo)} {u['unit']} {'✓' if r['fields'] else '✗'}")
    gold = json.loads((gold_dir / f"{cat}_gold.json").read_text(encoding="utf-8"))
    print(json.dumps(compare(engine, units, gold, res, aliases), ensure_ascii=False, indent=1))
