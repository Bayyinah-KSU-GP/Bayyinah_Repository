"""Checks the prepared model_final folder with the application's own loader (app/backend/classify.py).

It classifies the 211 LEDGAR test provisions and compares the probabilities with the ones saved by
ledgar_test_evaluation.py (ledgar_test_results/probabilities_bayyinah.csv), which gave micro-F1 0.937.
No labels are read. Run from the repository root, in the environment used for the backend:

    python classifier/scripts/verify_model_final.py "C:\\path\\to\\model_final"
"""
import csv
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent                                   # repository root
MODEL = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "model_final"
DATA = ROOT / "data" / "bscc"
RESULTS = ROOT / "classifier" / "results" / "ledgar_test"
sys.path.insert(0, str(ROOT / "app" / "backend"))
os.environ["BAYYINAH_MODEL_DIR"] = str(MODEL)
import classify  # noqa: E402

TOLERANCE = 1e-3
problems = []

# 1. The folder is complete for the application
if not classify.configured():
    sys.exit("FAIL: config.json or run_info.json is missing in model_final.")
card = json.loads((MODEL / "model_card.json").read_text(encoding="utf-8"))

# 2. Loaded exactly as the application loads it
model = classify.Model(MODEL)
print(f"Model: {model.description} | threshold {model.threshold}")
print(f"Categories: {model.categories}")
if model.categories != card["categories"]:
    problems.append("category order differs from model_card.json")
if model.threshold != float(card["threshold"]):
    problems.append("threshold differs from model_card.json")

# 3. Same probabilities as the saved LEDGAR test run
with open(DATA / "bayyinah_train_v2_split.csv", encoding="utf-8-sig") as f:
    test = [r for r in csv.DictReader(f) if r["split"] == "test"]
with open(RESULTS / "probabilities_bayyinah.csv", encoding="utf-8-sig") as f:
    saved = {r["id"]: r for r in csv.DictReader(f)}
if len(test) != 211 or len(saved) != 211:
    sys.exit(f"FAIL: expected 211 provisions, found {len(test)} texts and {len(saved)} saved rows.")

start = time.perf_counter()
probs = model.predict([r["text"] for r in test])
print(f"Classified {len(test)} provisions in {time.perf_counter() - start:.0f} s")

max_diff, decision_diffs = 0.0, 0
for r, p in zip(test, probs):
    old = [float(saved[r["id"]][c]) for c in card["categories"]]
    max_diff = max(max_diff, max(abs(a - b) for a, b in zip(p, old)))
    if classify.decide(p, model.categories, model.threshold) != classify.decide(old, card["categories"], model.threshold):
        decision_diffs += 1
print(f"Largest probability difference: {max_diff:.6f} (allowed {TOLERANCE})")
print(f"Provisions with different categories: {decision_diffs}")
if max_diff > TOLERANCE:
    problems.append("probabilities differ from the saved run")
if decision_diffs:
    problems.append("assigned categories differ from the saved run")

print("\nPASS: model_final is ready for the application." if not problems
      else "\nFAIL: " + "; ".join(problems) + ". Do not send the model.")
