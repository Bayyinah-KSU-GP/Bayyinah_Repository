"""Checks the ambiguity_model folder with the application's own loader (app/backend/ambiguity.py).

It predicts the Saudi clauses stored in final_probabilities.csv (written by Section 10 of
notebooks/1_training_and_cross_validation.ipynb) and compares the detection and type probabilities with
the saved ones. No labels are read. Run from the repository root, in the environment used for the
backend:

    python ambiguity/scripts/verify_ambiguity_model.py "C:\\path\\to\\ambiguity_model"
"""
import csv
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent                                   # repository root
MODEL = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "ambiguity_model"
sys.path.insert(0, str(ROOT / "app" / "backend"))
os.environ["BAYYINAH_AMBIGUITY_DIR"] = str(MODEL)
import ambiguity  # noqa: E402

TOLERANCE = 1e-3
problems = []

# 1. The folder is complete for the application
if not ambiguity.configured():
    sys.exit("FAIL: detection_seed*/, type_model/ or detection_thresholds.json is missing.")
for name in ("model_card.json", "final_probabilities.csv"):
    if not (MODEL / name).exists():
        sys.exit(f"FAIL: {name} is missing (Section 10 of the notebook writes it).")
card = json.loads((MODEL / "model_card.json").read_text(encoding="utf-8"))

# 2. Loaded exactly as the application loads it
model = ambiguity.Model(MODEL)
print(f"Model: {model.description} | threshold {model.threshold}")
if abs(model.threshold - float(card["threshold"])) > 1e-9:
    problems.append("threshold differs from model_card.json")
if list(ambiguity.SEEDS) != list(card["detection"]["seeds"]):
    problems.append("detection seeds differ from model_card.json")

# 3. Same probabilities as the notebook's final models
with open(MODEL / "final_probabilities.csv", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))
texts = [r["text_en"] for r in rows]

start = time.perf_counter()
probs = model.predict(texts)
print(f"Detection: {len(texts)} clauses in {time.perf_counter() - start:.0f} s")
saved = [float(r["p_ambiguous"]) for r in rows]
max_diff = max(abs(a - b) for a, b in zip(probs, saved))
decision_diffs = sum((a >= model.threshold) != (b >= model.threshold) for a, b in zip(probs, saved))
print(f"Largest detection probability difference: {max_diff:.6f} (allowed {TOLERANCE})")
print(f"Clauses with a different label: {decision_diffs}")
if max_diff > TOLERANCE:
    problems.append("detection probabilities differ from the saved run")
if decision_diffs:
    problems.append("detection labels differ from the saved run")

type_cols = [f"p_{t}" for t in card["type"]["types"]]
if card["type"]["trained"] and all(c in rows[0] for c in type_cols):
    start = time.perf_counter()
    type_probs = model.predict_types(texts)
    print(f"Type model: {len(texts)} clauses in {time.perf_counter() - start:.0f} s")
    type_diff = max(abs(p[j] - float(r[c])) for p, r in zip(type_probs, rows) for j, c in enumerate(type_cols))
    print(f"Largest type probability difference: {type_diff:.6f} (allowed {TOLERANCE})")
    if type_diff > TOLERANCE:
        problems.append("type probabilities differ from the saved run")

print("\nPASS: ambiguity_model is ready for the application." if not problems
      else "\nFAIL: " + "; ".join(problems) + ". Do not send the model.")
