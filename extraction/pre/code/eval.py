"""Evaluates PRE on its reference answers for the 14 development-set contracts (D01–D13, T09)
(requires the key in app/backend/.env or OPENAI_API_KEY).

    python -m extraction.pre.code.eval              run the model once, save results, evaluate
    python -m extraction.pre.code.eval --no-run     evaluate saved results only

The contract text comes from the «units» sheet of data/saudi/Bayyinah_Saudi_Validation_Final.xlsx: every unit of
the 14 contracts in document order. The preamble unit is the preamble, the signatures unit holds the signature lines,
and every other unit (clause, subclause, clause intro or outro) is part of the clauses.

The text is built by the application's own contract_text (extract.py): preamble, signature lines, then clauses.
The model receives the contract text only; the reference answers (gold/pre_gold.json, from
experiments/pre_gold_development.xlsx) are opened only for the comparison, after the results are saved.
The evaluation is run once: it does not run again if the results file exists.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

from extraction.common.llm import DEFAULT_MODEL
from extraction.common.risk_types import ABSENT, PRESENT
from extraction.pre.code import extract as preamble
from extraction.pre.code import spec

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
ENV_FILE = ROOT / "app" / "backend" / ".env"
GOLD = HERE / "gold" / "pre_gold.json"
UNITS = ROOT / "data" / "saudi" / "Bayyinah_Saudi_Validation_Final.xlsx"
CONTRACTS = [f"D{i:02d}" for i in range(1, 14)] + ["T09"]
AUTO = ["contract_title", "contract_date", "contract_city", "first_party_name", "second_party_name"]
MANUAL = ["first_party_role", "second_party_role"]          # free text: compared by reading
CHOICES = ["provider_party", "service_stated"]
REVIEW_MATCH = "يدوي"


def load_env():
    """Reads the key from the server's .env file when it exists (the key is never written anywhere else)."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    if ENV_FILE.exists():
        load_dotenv(ENV_FILE)


def build_contracts(units_path: Path = UNITS) -> dict[str, dict]:
    """contract -> {"clauses": [...], "signatures": [...]}, in the application's input format."""
    import pandas as pd

    out = {}
    for cid, g in pd.read_excel(units_path, sheet_name="units").groupby("contract", sort=False):
        clauses, signatures = [], []
        for _, r in g.iterrows():
            text = "" if pd.isna(r["text_ar"]) else str(r["text_ar"])
            if r["unit"] == "signatures":
                signatures += [line for line in text.splitlines() if line.strip()]
            else:
                clauses.append({"clause_id": r["id"], "title": "", "text": text,
                                "type": "preamble" if r["unit"] == "preamble" else "clause"})
        out[cid] = {"clauses": clauses, "signatures": signatures}
    missing = [c for c in CONTRACTS if c not in out]
    if missing:
        raise SystemExit(f"Missing contracts: {missing}")
    return out


def run_model(contracts: dict[str, dict], model: str, path: Path) -> dict:
    """One request per contract, as in the application; the results are saved before any comparison."""
    from extraction.common.llm import get_client

    client, results = get_client(), {}
    for cid in CONTRACTS:
        c, t0 = contracts[cid], time.time()
        res = preamble.extract(c["clauses"], client=client, model=model, signatures=c["signatures"])
        res["seconds"] = round(time.time() - t0, 1)
        results[cid] = res
        print(f"  {cid}: {res['status']} | signature lines: {len(c['signatures'])} | {res['seconds']}s")
    path.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    return results


# ---------- comparison ----------
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩أإآىة", "0123456789اااىه")


def norm(s) -> str:
    s = str(s or "").translate(_DIGITS)
    s = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", s)     # diacritics and tatweel (not the Arabic-Indic digits)
    s = re.sub(r"—\s*النسخة المحسّ?نة v2", "", s)          # the version mark printed with some titles
    s = re.sub(r"[«»\"'()]", "", s)
    return re.sub(r"\s+", " ", s).strip()


_MONTH_NAMES = [("يناير", "january"), ("فبراير", "february"), ("مارس", "march"), ("ابريل", "إبريل", "أبريل", "april"),
                ("مايو", "may"), ("يونيو", "june"), ("يوليو", "july"), ("اغسطس", "أغسطس", "august"),
                ("سبتمبر", "september"), ("اكتوبر", "أكتوبر", "october"), ("نوفمبر", "november"),
                ("ديسمبر", "december")]
_MONTHS = {norm(name): i for i, names in enumerate(_MONTH_NAMES, 1) for name in names}
_MONTH = "(" + "|".join(sorted(_MONTHS, key=len, reverse=True)) + ")"
_SEP = r"[\s/\-.,،]*"


def norm_date(s) -> str:
    """The Gregorian date as YYYY/MM/DD when one can be read: numbers (day/month/year or year/month/day, any digits,
    any of / - . as separator) or a Gregorian month name (day month year, or month day, year); else the text.
    A Hijri date (year below 1900, or a Hijri month name) is not read as the Gregorian date."""
    s = norm(s)
    for a, b, c in re.findall(r"(\d{1,4})\s*[/\-.]\s*(\d{1,2})\s*[/\-.]\s*(\d{1,4})", s):
        y, m, d = (a, b, c) if len(a) == 4 else (c, b, a)
        if len(y) == 4 and int(y) >= 1900:
            return f"{int(y):04d}/{int(m):02d}/{int(d):02d}"
    low = s.lower()
    for pattern, order in ((rf"(?<!\d)(\d{{1,2}}){_SEP}(?:من\s+)?{_MONTH}{_SEP}(\d{{4}})", "dmy"),
                           (rf"{_MONTH}{_SEP}(\d{{1,2}}){_SEP}(\d{{4}})", "mdy")):
        for groups in re.findall(pattern, low):
            d, month, y = groups if order == "dmy" else (groups[1], groups[0], groups[2])
            if int(y) >= 1900:
                return f"{int(y):04d}/{_MONTHS[month]:02d}/{int(d):02d}"
    return s


def compare(results: dict) -> tuple[list[dict], dict]:
    """Per field: «نعم» / «لا», or «يدوي» when it needs reading (free-text roles, or one value contains the other)."""
    gold = json.loads(GOLD.read_text(encoding="utf-8"))
    rows = []
    for cid in CONTRACTS:
        res, g = results[cid], gold[cid]
        fields = res.get("fields") or {}
        for f in AUTO + MANUAL + CHOICES:
            rec = (res.get(f) if f in CHOICES else fields.get(f)) or {}
            pred = rec.get("value", "")
            a, b = norm(pred), norm(g[f])
            if f in MANUAL:
                match = REVIEW_MATCH
            elif f == "contract_date":
                match = "نعم" if norm_date(pred) == norm_date(g[f]) else "لا"
            elif a == b:
                match = "نعم"
            else:
                match = REVIEW_MATCH if f not in CHOICES and a and b and (a in b or b in a) else "لا"
            rows.append({"contract": cid, "field": f, "gold": g[f], "predicted": pred,
                         "status": rec.get("status", ""), "match": match})
        for r in res.get("risks") or []:
            fired = r["status"] == PRESENT
            expected = r["risk_id"] in g["expected_risks"]
            rows.append({"contract": cid, "field": r["risk_id"], "gold": PRESENT if expected else ABSENT,
                         "predicted": r["status"], "status": "", "match": "نعم" if fired == expected else "لا"})
    summary: dict = {}
    for row in rows:
        s = summary.setdefault(row["field"], {"نعم": 0, "لا": 0, REVIEW_MATCH: 0})
        s[row["match"]] += 1
    return rows, summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", type=Path, default=UNITS)
    ap.add_argument("--model", default=spec.MODEL or DEFAULT_MODEL)
    ap.add_argument("--no-run", action="store_true")
    a = ap.parse_args()
    path = HERE / "gold" / f"results_{a.model}_pre-{spec.VERSION}.json"
    if a.no_run:
        if not path.exists():
            raise SystemExit(f"{path.name} does not exist yet: run the evaluation first.")
        results = json.loads(path.read_text(encoding="utf-8"))
    else:
        if path.exists():
            raise SystemExit(f"{path.name} already exists: this evaluation is run once (use --no-run to compare).")
        if not a.units.exists():
            raise SystemExit(f"{a.units} not found: place the development-set workbook there or pass --units.")
        load_env()
        contracts = build_contracts(a.units)
        print(f"Model: {a.model} | contracts: {len(contracts)}")
        results = run_model(contracts, a.model, path)
    rows, summary = compare(results)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    review = [r for r in rows if r["match"] != "نعم"]
    print(f"\nTo read ({len(review)}):")
    for r in review:
        print(f"  {r['contract']} {r['field']} [{r['match']}]  gold: {r['gold']}  |  predicted: {r['predicted']}")


if __name__ == "__main__":
    main()
