"""Runs the full pipeline (split, translate, classify) on a contract of the Saudi training subset and shows each
unit's predicted categories next to its reference labels.

    python check_classification.py <contract.pdf> <contract code, e.g. D06>

This is a working check, not an evaluation: the final model was trained on all 14 contracts of the
Saudi training subset, so close agreement is expected. The evaluation is in classifier/README.md
(cross-validation, and the Saudi test subset, which is never used here).
"""

import csv
import sys
from pathlib import Path

from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
load_dotenv(HERE / ".env")

import analyzer      # noqa: E402
import api_format    # noqa: E402
import classify      # noqa: E402
import postprocess   # noqa: E402
import translate     # noqa: E402
from check_translation import evaluation_ids  # noqa: E402

GOLD = HERE.parents[1] / "data" / "saudi" / "saudi_val_gold.csv"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    pdf, code = Path(sys.argv[1]), sys.argv[2].upper()
    if not code.startswith("D"):
        sys.exit("Development contracts (D..) only.")
    if not classify.configured():
        sys.exit("BAYYINAH_MODEL_DIR in .env does not point to the model folder.")
    contract = api_format.to_api(analyzer.analyze_pdf(pdf.read_bytes(), pdf.name), "check", pdf.name, "")["contract"]
    units = postprocess.build(contract["clauses"])["units"]
    translate.translate_units(units)
    info = classify.classify_units(units)
    ids = evaluation_ids(contract["clauses"], code)
    with open(GOLD, encoding="utf-8-sig") as f:
        gold = {r["id"]: set(r["labels"].split(";")) for r in csv.DictReader(f)}

    print(f"Model: {info['model']} | threshold {info['threshold']}\n")
    same = 0
    for u in units:
        eid = ids[u["unit_id"]]
        pred, ref = set(u["categories"]), gold.get(eid, set())
        same += pred == ref
        top = sorted(u["scores"].items(), key=lambda x: -x[1])[:3]
        print(f"  {'same' if pred == ref else 'DIFF'}  {eid}  {u['unit_id']:<8} predicted: {';'.join(u['categories']):<16} "
              f"reference: {';'.join(sorted(ref)):<16} | " + ", ".join(f"{c} {p:.2f}" for c, p in top))
    print(f"\n{same}/{len(units)} units with exactly the reference labels "
          "(the model was trained on this contract: a working check, not an evaluation).")


if __name__ == "__main__":
    main()
