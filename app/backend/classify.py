"""Clause classification with the final Legal-BERT model (classifier/README.md).

The model, its category order (config.json -> id2label) and its decision threshold
(run_info.json -> threshold) are read from the model folder, so nothing is hard-coded here.
Inference matches the training notebooks and classifier/scripts/verify_model_final.py: English text, truncation at 512
tokens, sigmoid per category; a category is assigned when its probability >= threshold, and a unit
with no category above the threshold is OTHER.

.env: BAYYINAH_MODEL_DIR = path to the model_final folder (kept outside the repository).
"""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

MAX_LEN = 512
BATCH_SIZE = 16
EXPECTED_CATEGORIES = 13

_lock = threading.Lock()
_model = None


def model_dir() -> Path | None:
    value = (os.getenv("BAYYINAH_MODEL_DIR") or "").strip().strip('"')
    return Path(value) if value else None


def configured() -> bool:
    d = model_dir()
    return bool(d and (d / "config.json").exists() and (d / "run_info.json").exists())


class Model:
    """Loads the tokenizer and model once; predict() returns one probability list per text."""

    def __init__(self, folder: Path):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(folder)
        self.model = AutoModelForSequenceClassification.from_pretrained(folder).eval()
        info = json.loads((folder / "run_info.json").read_text(encoding="utf-8"))
        self.threshold = float(info["threshold"])
        self.description = f"Plan {info.get('plan', '?')}, weight x{info.get('weight', '?')}"
        self.categories = [self.model.config.id2label[i] for i in range(self.model.config.num_labels)]
        assert len(self.categories) == EXPECTED_CATEGORIES, self.categories

    def predict(self, texts: list[str]) -> list[list[float]]:
        out = []
        with self.torch.no_grad():
            for i in range(0, len(texts), BATCH_SIZE):
                enc = self.tokenizer(texts[i:i + BATCH_SIZE], truncation=True, max_length=MAX_LEN,
                                     padding=True, return_tensors="pt")
                out += self.torch.sigmoid(self.model(**enc).logits.float()).tolist()
        return out


def get_model() -> Model:
    global _model
    with _lock:
        if _model is None:
            _model = Model(model_dir())
        return _model


def decide(probabilities: list[float], categories: list[str], threshold: float) -> list[str]:
    """Categories at or above the threshold, in the model's order; none -> ["OTHER"]."""
    chosen = [c for c, p in zip(categories, probabilities) if p >= threshold]
    return chosen or ["OTHER"]


def classify_units(units: list[dict], model=None) -> dict:
    """Adds `categories` and `scores` to every unit that has an English text."""
    model = model or get_model()
    todo = [u for u in units if u.get("text_en")]
    probs = model.predict([u["text_en"] for u in todo]) if todo else []
    for u, p in zip(todo, probs):
        u["categories"] = decide(p, model.categories, model.threshold)
        u["scores"] = {c: round(float(x), 3) for c, x in zip(model.categories, p)}
    for u in units:
        u.setdefault("categories", None)
        u.setdefault("scores", None)
    return {"threshold": model.threshold, "model": model.description, "classified": len(todo)}
