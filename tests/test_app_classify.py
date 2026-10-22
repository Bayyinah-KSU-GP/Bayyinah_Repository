"""Classification rules (app/backend/classify.py), with a fake model instead of Legal-BERT."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "backend"))

import classify  # noqa: E402

CATS = ["SCOPE", "PAY", "TIME", "CHG", "END", "CLIENT", "REL", "CONF", "IP", "LIAB", "DISP", "LAW", "COPY"]


class FakeModel:
    categories, threshold, description = CATS, 0.5, "fake"

    def __init__(self, probs):
        self.probs, self.seen = probs, []

    def predict(self, texts):
        self.seen += texts
        return [self.probs[t] for t in texts]


def p(**kw):
    return [kw.get(c, 0.1) for c in CATS]


def test_threshold_and_other():
    assert classify.decide(p(PAY=0.9, TIME=0.5), CATS, 0.5) == ["PAY", "TIME"]   # >= threshold, model order
    assert classify.decide(p(PAY=0.49), CATS, 0.5) == ["OTHER"]


def test_only_translated_units_are_classified():
    units = [{"unit_id": "C001", "text_en": "Pay on delivery."}, {"unit_id": "C002", "text_en": None}]
    model = FakeModel({"Pay on delivery.": p(PAY=0.97)})
    info = classify.classify_units(units, model)
    assert model.seen == ["Pay on delivery."]                    # English text only, no labels
    assert units[0]["categories"] == ["PAY"] and units[0]["scores"]["PAY"] == 0.97
    assert units[1]["categories"] is None and info["classified"] == 1


def test_not_configured_without_model_dir(monkeypatch):
    monkeypatch.delenv("BAYYINAH_MODEL_DIR", raising=False)
    assert not classify.configured()
