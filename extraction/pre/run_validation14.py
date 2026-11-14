"""Run the application's preamble extraction once on the 14 validation contracts, save the predictions, then
compare them with pre_gold_validation14.xlsx.

Usage (from the repository root):
    python extraction/pre/run_validation14.py --units <units file.xlsx>

<units file.xlsx>: the validation units (columns id, contract, unit, text_ar ...), one row per unit in reading order,
including the preamble and signatures. Contracts missing from it (T09) are built from
data/saudi/saudi_validation.xlsx plus extraction/pre/T09_preamble.txt.

The OpenAI key is read from app/backend/.env (OPENAI_API_KEY) by the environment; it is never printed.
Blind: the reference answers are not sent to the model. Predictions are saved before the comparison is made.
Run it once and do not change the prompt because of these results (they are evaluation results).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / "app" / "backend" / ".env")

import pandas as pd  # noqa: E402

from extraction.pre.code import extract as preamble  # noqa: E402
from extraction.pre.code import spec  # noqa: E402

HERE = Path(__file__).resolve().parent
GOLD = HERE / "pre_gold_validation14.xlsx"
VALIDATION = ROOT / "data" / "saudi" / "saudi_validation.xlsx"
T09_PREAMBLE = HERE / "T09_preamble.txt"
OUT = HERE / "results_validation14"
CONTRACTS = [f"D{i:02d}" for i in range(1, 14)] + ["T09"]
AUTO = ["contract_title", "contract_date", "contract_city", "first_party_name", "second_party_name"]
MANUAL = ["first_party_role", "second_party_role"]


def build_contracts(units_path: Path) -> dict[str, list[dict]]:
    units = pd.read_excel(units_path)
    out = {}
    for cid, g in units.groupby("contract", sort=False):
        out[cid] = [{"clause_id": r["id"], "title": "", "text": str(r["text_ar"] or ""),
                     "type": "preamble" if r["unit"] == "preamble" else "clause"} for _, r in g.iterrows()]
    if "T09" not in out:
        v = pd.read_excel(VALIDATION)
        t = v[v["العقد"] == "T09"]
        out["T09"] = [{"clause_id": "T09-001", "title": "", "type": "preamble",
                       "text": T09_PREAMBLE.read_text(encoding="utf-8")}] + \
                     [{"clause_id": r["رقم البند"], "title": "", "type": "clause", "text": str(r["النص العربي"])}
                      for _, r in t.iterrows()]
    missing = [c for c in CONTRACTS if c not in out]
    if missing:
        raise SystemExit(f"Missing contracts: {missing}")
    return out


def run(contracts: dict[str, list[dict]]) -> dict:
    results = {}
    for cid in CONTRACTS:
        t0 = time.time()
        res = preamble.extract(contracts[cid], "pdf")
        res["seconds"] = round(time.time() - t0, 1)
        results[cid] = res
        p = (res.get("provider_party") or {}).get("value")
        s = (res.get("service_stated") or {}).get("value")
        print(f"{cid}: {res['status']} | provider: {p} | service: {s} | {res['seconds']}s")
    return results


# ---------- comparison ----------
_AR = str.maketrans("٠١٢٣٤٥٦٧٨٩أإآىة", "0123456789اااىه")


def norm(s) -> str:
    s = str(s or "")
    s = re.sub(r"[ً-ٰٟـ]", "", s).translate(_AR)
    s = re.sub(r"—\s*النسخة المحسّ?نة v2", "", s)
    s = re.sub(r"[«»\"'()]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def norm_date(s) -> str:
    """The Gregorian date as YYYY/MM/DD when one can be read (day/month/year or year/month/day); else the text."""
    s = norm(s)
    for a, b, c in re.findall(r"(\d{1,4})\s*[/\-.]\s*(\d{1,2})\s*[/\-.]\s*(\d{1,4})", s):
        y, m, d = (a, b, c) if len(a) == 4 else (c, b, a)
        if len(y) == 4 and int(y) >= 1900:
            return f"{int(y):04d}/{int(m):02d}/{int(d):02d}"
    return s


def compare(results: dict) -> list[dict]:
    gold = pd.read_excel(GOLD, header=0, skiprows=[1]).set_index("contract_id")
    rows = []
    for cid in CONTRACTS:
        res, g = results[cid], gold.loc[cid]
        fields = res.get("fields") or {}
        for f in AUTO + MANUAL:
            pred = (fields.get(f) or {}).get("value", "")
            if f in MANUAL:
                match = "يدوي"
            elif f == "contract_date":
                match = "نعم" if norm_date(pred) == norm_date(g[f]) else "لا"
            else:
                a, b = norm(pred), norm(g[f])
                match = "نعم" if a == b else ("يدوي" if a and b and (a in b or b in a) else "لا")
            rows.append({"contract": cid, "field": f, "gold": g[f], "predicted": pred,
                         "status": (fields.get(f) or {}).get("status", ""), "match": match})
        for f, key in (("provider_party", "provider_party"), ("service_stated", "service_stated")):
            rec = res.get(key) or {}
            pred = rec.get("value", "")
            rows.append({"contract": cid, "field": f, "gold": g[f], "predicted": pred,
                         "status": rec.get("status", ""), "match": "نعم" if norm(pred) == norm(g[f]) else "لا"})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", required=True, type=Path)
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    pred_file = OUT / "predictions.json"
    if pred_file.exists():
        raise SystemExit(f"{pred_file} already exists: this evaluation is run once. Delete it only on purpose.")
    contracts = build_contracts(args.units)
    print(f"Model: {spec.MODEL or 'application default'} | contracts: {len(contracts)}")
    results = run(contracts)
    pred_file.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    rows = compare(results)
    with (OUT / "comparison.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    providers = {cid: (results[cid].get("provider_party") or {}).get("value", "") for cid in CONTRACTS}
    (OUT / "provider_by_contract.json").write_text(json.dumps(providers, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nSummary (auto-compared fields; «يدوي» needs a look):")
    df = pd.DataFrame(rows)
    print(df.groupby("field")["match"].value_counts().unstack(fill_value=0).to_string())
    print(f"\nSaved: {pred_file}, {OUT / 'comparison.csv'}, {OUT / 'provider_by_contract.json'}")


if __name__ == "__main__":
    main()
