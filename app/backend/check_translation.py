"""Checks that the app translates a development contract exactly as in the evaluation data.

    python check_translation.py <contract.pdf> <contract code, e.g. D06>

Splits, post-processes and translates the PDF, then compares each unit's English text with
data/saudi/saudi_val_text.csv. Development (validation) contracts only: the locked test set is
never used here.
"""

import csv
import sys
from pathlib import Path

from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
load_dotenv(HERE / ".env")

import analyzer      # noqa: E402
import api_format    # noqa: E402
import postprocess   # noqa: E402
import translate     # noqa: E402

REFERENCE = HERE.parents[1] / "data" / "saudi" / "saudi_val_text.csv"


def evaluation_ids(clauses: list, code: str) -> dict:
    """unit_id -> evaluation id. The evaluation data numbered every splitter row in order:
    preamble, clause, clause introduction, sub-clauses (signatures last)."""
    ids, n = {}, 0
    for clause in clauses:
        subs = clause.get("subclauses") or []
        if clause.get("type") == "preamble" or not subs:
            n += 1
            ids[clause["clause_id"]] = f"{code}-{n:03d}"
            continue
        if clause.get("intro"):
            n += 1
        for sub in subs:
            n += 1
            ids[sub["clause_id"]] = f"{code}-{n:03d}"
    return ids


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    pdf, code = Path(sys.argv[1]), sys.argv[2].upper()
    if not code.startswith("D"):
        sys.exit("Development contracts (D..) only.")
    contract = api_format.to_api(analyzer.analyze_pdf(pdf.read_bytes(), pdf.name), "check", pdf.name, "")["contract"]
    units = postprocess.build(contract["clauses"])["units"]
    retranslated = translate.translate_units(units)
    ids = evaluation_ids(contract["clauses"], code)
    with open(REFERENCE, encoding="utf-8-sig") as f:
        reference = {r["id"]: r["text_en"] for r in csv.DictReader(f) if r["contract"] == code}

    same = 0
    for u in units:
        eid = ids[u["unit_id"]]
        ref = " ".join(reference.get(eid, "").split())
        if ref == u["text_en"]:
            same += 1
            print(f"  same       {eid}  {u['unit_id']}")
        else:
            print(f"  DIFFERENT  {eid}  {u['unit_id']}\n     app: {u['text_en'][:160]}\n     ref: {ref[:160]}")
    missing = sorted(set(reference) - {ids[u['unit_id']] for u in units})
    print(f"\n{same}/{len(units)} units identical | evaluation rows not produced: {missing or 'none'}"
          f" | retranslated by sentence: {retranslated or 'none'}")
    print("Units whose Arabic text was filled in after extraction are expected to differ.")


if __name__ == "__main__":
    main()
