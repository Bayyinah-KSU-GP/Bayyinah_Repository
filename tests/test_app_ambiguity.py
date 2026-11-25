"""Ambiguity detection rules (app/backend/ambiguity.py), with a fake model instead of Legal-BERT."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "backend"))

import ambiguity  # noqa: E402
from review import clauses  # noqa: E402


class FakeModel:
    threshold, description = 0.45, "fake"
    lexicon = ambiguity.load_lexicon()

    def __init__(self, probs, types=None):
        self.probs, self.types, self.seen, self.typed = probs, types or {}, [], []

    def predict(self, texts):
        self.seen += texts
        return [self.probs[t] for t in texts]

    def predict_types(self, texts):
        self.typed += texts
        return [self.types[t] for t in texts]


def test_lexicon_matching():
    lex = ambiguity.load_lexicon()
    text = "يلتزم المطوّر بالتسليم خلال مدة معقولة، وتشمل الخدمات على سبيل المثال لا الحصر التصميم."
    spans = ambiguity.lexicon_match(text, lex)
    assert [(text[s["start"]:s["end"]], s["type"]) for s in spans] == [
        ("خلال مدة معقولة", "TEMP"), ("على سبيل المثال لا الحصر", "INC")]     # OPEN -> INC
    assert ambiguity.lexicon_match("يحرر العقد من نسختين.", lex) == []


def test_hybrid_label_and_types():
    units = [
        {"unit_id": "C001.1", "text": "يسلم العمل خلال مدة معقولة.", "text_en": "Delivered within a reasonable period."},
        {"unit_id": "C002.1", "text": "يسدد العميل المبلغ.", "text_en": "The client pays a fee to be agreed."},
        {"unit_id": "C003.1", "text": "يحرر العقد من نسختين.", "text_en": "Two copies."},
        {"unit_id": "C004.1", "text": "قصير", "text_en": None},
    ]
    model = FakeModel({"Delivered within a reasonable period.": 0.10, "The client pays a fee to be agreed.": 0.80,
                       "Two copies.": 0.02},
                      {"The client pays a fee to be agreed.": [0.1, 0.2, 0.3, 0.9, 0.95]})
    info = ambiguity.detect_units(units, model)
    by_lexicon, by_model, clear, untranslated = (u["ambiguity"] for u in units)
    assert by_lexicon["label"] == "AMBIGUOUS" and by_lexicon["by_lexicon"] and not by_lexicon["by_model"]
    assert [t["type"] for t in by_lexicon["types"]] == ["TEMP"]          # type from the lexicon phrase
    assert by_lexicon["spans"][0]["text"] == "خلال مدة معقولة"
    assert by_model["label"] == "AMBIGUOUS" and by_model["by_model"] and by_model["spans"] == []
    assert [t["type"] for t in by_model["types"]] == ["INC"]             # top-1 of the first four, REF never chosen
    assert clear["label"] == "CLEAR" and clear["types"] == []
    assert untranslated is None
    assert model.typed == ["The client pays a fee to be agreed."]       # type model only where the lexicon gave no type
    assert info["checked"] == 3 and info["ambiguous"] == 2


def test_review_lists_ambiguous_clauses():
    units = [{"unit_id": "C002.1", "title": "الدفع", "text": "يسدد العميل المبلغ.",
              "ambiguity": {"label": "AMBIGUOUS", "p_ambiguous": 0.8, "by_model": True, "by_lexicon": False,
                            "spans": [], "types": [{"type": "INC", "name": "معلومة ناقصة"}]}},
             {"unit_id": "C003.1", "title": "عام", "text": "يحرر العقد من نسختين.",
              "ambiguity": {"label": "CLEAR", "p_ambiguous": 0.02, "by_model": False, "by_lexicon": False,
                            "spans": [], "types": []}}]
    out = clauses.build(units, None)
    assert [c["unit_id"] for c in out["clauses"]] == ["C002.1"]
    assert out["clauses"][0]["ambiguity"]["types"][0]["type"] == "INC" and out["clauses"][0]["unclear"] == []


def test_not_configured_without_model_dir(monkeypatch):
    monkeypatch.delenv("BAYYINAH_AMBIGUITY_DIR", raising=False)
    assert not ambiguity.configured()
