"""Translation rules (app/backend/translate.py), with a fake translator instead of Azure."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "backend"))

import translate  # noqa: E402


class Fake:
    """Returns one English word per Arabic word, except for texts listed in `drop` (simulates Azure
    dropping a sentence)."""
    def __init__(self, drop=()):
        self.drop, self.calls = set(drop), []

    def __call__(self, texts):
        self.calls.append(list(texts))
        return ["short" if t in self.drop else " ".join(["w"] * len(t.split())) for t in texts]


def units():
    return [
        {"unit_id": "C001.1", "source_parts": ["يلتزم الطرف الأول بما يلي:", "........"]},
        {"unit_id": "C002", "source_parts": ["يدفع العميل المبلغ\nعند التسليم."]},
    ]


def test_parts_translated_separately_and_blank_parts_skipped():
    fake = Fake()
    u = units()
    translate.translate_units(u, translate.Translator(fake, cache_file=None))
    sent = [t for call in fake.calls for t in call]
    assert "........" not in sent                                  # fewer than 5 Arabic letters
    assert "يدفع العميل المبلغ عند التسليم." in sent               # line break replaced by a space
    assert u[0]["text_en"] == "w w w w w"                          # intro only
    assert u[1]["text_en"] == "w w w w w"


def test_short_translation_is_redone_by_sentence():
    text = "يدفع العميل المبلغ. ويلتزم المقدم بالتسليم."
    fake = Fake(drop={text})
    u = [{"unit_id": "C003", "source_parts": [text]}]
    retranslated = translate.translate_units(u, translate.Translator(fake, cache_file=None))
    assert retranslated == ["C003"]
    assert fake.calls[-1] == ["يدفع العميل المبلغ.", "ويلتزم المقدم بالتسليم."]
    assert u[0]["text_en"] == "w w w w w w"


def test_cache_avoids_repeat_calls():
    fake = Fake()
    t = translate.Translator(fake, cache_file=None)
    t.translate_texts(["نص عربي للتجربة"]); t.translate_texts(["نص عربي للتجربة"])
    assert len(fake.calls) == 1


def test_placeholder_or_arabic_key_is_not_configured(monkeypatch):
    for bad in ["", "KEY_HERE", "المفتاح", "abc def"]:
        monkeypatch.setenv("AZURE_TRANSLATOR_KEY", bad)
        assert not translate.configured()
    monkeypatch.setenv("AZURE_TRANSLATOR_KEY", "a1B2c3D4e5F6")
    assert translate.configured()


def test_disk_cache_off_ignores_existing_file(monkeypatch, tmp_path):
    monkeypatch.delenv("BAYYINAH_TRANSLATION_CACHE", raising=False)
    path = tmp_path / "translations.json"
    path.write_text('{"old": "old translation"}', encoding="utf-8")
    before = path.read_bytes()
    fake = Fake()
    t = translate.Translator(fake, cache_file=path)
    assert t.cache == {}
    t.translate_texts(["test text"])
    assert path.read_bytes() == before
    assert len(fake.calls) == 1
    translate.Translator(fake, cache_file=path).translate_texts(["test text"])
    assert len(fake.calls) == 2


def test_disk_cache_off_does_not_create_file(monkeypatch, tmp_path):
    monkeypatch.setenv("BAYYINAH_TRANSLATION_CACHE", "off")
    path = tmp_path / "cache" / "translations.json"
    translate.Translator(Fake(), cache_file=path).translate_texts(["test text"])
    assert not path.parent.exists()


def test_disk_cache_on_reuses_saved_translation(monkeypatch, tmp_path):
    monkeypatch.setenv("BAYYINAH_TRANSLATION_CACHE", "on")
    path = tmp_path / "cache" / "translations.json"
    fake = Fake()
    translate.Translator(fake, cache_file=path).translate_texts(["test text"])
    assert path.exists()
    translate.Translator(fake, cache_file=path).translate_texts(["test text"])
    assert len(fake.calls) == 1
