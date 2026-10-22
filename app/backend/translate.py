"""Arabic -> English translation of the classifier units (Azure AI Translator).

Reproduces the translation used to build the evaluation data (Bayyinah_split_translate notebook):

  - Azure AI Translator, Text Translation API v3.0, standard model, from "ar" to "en", no glossary.
  - Each source part is translated separately: a unit made of a clause introduction and its first
    sub-clause is translated as two texts and the English parts are joined.
  - A part with fewer than 5 Arabic letters is not translated (empty English).
  - Line breaks inside a part are replaced by a space before translation.
  - If a translation has fewer English words than Arabic words (Azure sometimes drops a sentence), the
    part is translated again sentence by sentence and the sentences are joined.

Translations are cached on disk (.cache/translations.json) to save the monthly quota.
Settings in .env: AZURE_TRANSLATOR_KEY, AZURE_TRANSLATOR_REGION.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import uuid
from pathlib import Path

URL = "https://api.cognitive.microsofttranslator.com/translate"
DEFAULT_REGION = "uaenorth"
MAX_ITEMS, MAX_CHARS = 50, 20000
CACHE_FILE = Path(__file__).resolve().parent / ".cache" / "translations.json"

ARABIC_WORD = re.compile(r"[ء-ي]+")
ARABIC_LETTER = re.compile(r"[ء-ي]")


class TranslationNotConfigured(RuntimeError):
    """AZURE_TRANSLATOR_KEY is missing in .env"""


def _valid_key(key: str | None) -> bool:
    """A real key is plain ASCII (letters and digits); rejects empty values and placeholders."""
    key = (key or "").strip()
    return bool(key) and key.isascii() and key.isalnum() and key != "KEY_HERE"


def configured() -> bool:
    return _valid_key(os.getenv("AZURE_TRANSLATOR_KEY"))


def _azure(texts: list[str], retries: int = 8) -> list[str]:
    import requests
    key = (os.getenv("AZURE_TRANSLATOR_KEY") or "").strip()
    if not _valid_key(key):
        raise TranslationNotConfigured(
            "AZURE_TRANSLATOR_KEY in .env is missing or not a real key (it must be the key copied from Azure, "
            "English letters and digits only)")
    region = (os.getenv("AZURE_TRANSLATOR_REGION") or DEFAULT_REGION).strip()
    if not region.isascii():
        raise TranslationNotConfigured("AZURE_TRANSLATOR_REGION in .env must be a region name such as uaenorth")
    response = None
    for attempt in range(retries):
        response = requests.post(
            URL, params={"api-version": "3.0", "from": "ar", "to": "en"},
            headers={"Ocp-Apim-Subscription-Key": key, "Ocp-Apim-Subscription-Region": region,
                     "Content-Type": "application/json", "X-ClientTraceId": str(uuid.uuid4())},
            json=[{"text": t} for t in texts], timeout=60)
        if response.status_code == 429:                       # per-minute limit of the free tier
            time.sleep(min(int(response.headers.get("Retry-After", 30)), 60))
            continue
        if response.status_code >= 500:
            time.sleep(2 ** attempt)
            continue
        response.raise_for_status()
        return [x["translations"][0]["text"] for x in response.json()]
    raise RuntimeError(f"Azure Translator failed: {response.status_code if response else 'no response'}")


class Translator:
    def __init__(self, backend=_azure, cache_file: Path | None = CACHE_FILE):
        self.backend = backend
        self.cache_file = cache_file
        self.cache = {}
        if cache_file and cache_file.exists():
            self.cache = json.loads(cache_file.read_text(encoding="utf-8"))

    @staticmethod
    def _key(text: str) -> str:
        return hashlib.sha1(text.encode("utf-8")).hexdigest()

    def _save(self):
        if self.cache_file:
            self.cache_file.parent.mkdir(exist_ok=True)
            self.cache_file.write_text(json.dumps(self.cache, ensure_ascii=False), encoding="utf-8")

    def translate_texts(self, texts: list[str]) -> list[str]:
        todo = [t for t in dict.fromkeys(texts) if self._key(t) not in self.cache]
        batch, size = [], 0

        def flush():
            nonlocal batch, size
            if batch:
                for src, out in zip(batch, self.backend(batch)):
                    self.cache[self._key(src)] = out
                batch, size = [], 0

        for t in todo:
            if batch and (size + len(t) > MAX_CHARS or len(batch) >= MAX_ITEMS):
                flush()
            batch.append(t)
            size += len(t)
        flush()
        if todo:
            self._save()
        return [self.cache[self._key(t)] for t in texts]


def mt_input(text: str) -> str:
    return re.sub(r"\s*\n\s*", " ", str(text)).strip()


def _segments(text: str) -> list[str]:
    text = re.sub(r"\s*\n\s*", "\n", str(text)).strip()
    parts = re.split(r"\n|(?<=[.؛:!؟])\s+|،\s+(?=و)", text)
    return [p.strip() for p in parts if p and p.strip()]


def _word_ratio(arabic: str, english: str) -> float:
    return len(str(english).split()) / max(len(ARABIC_WORD.findall(str(arabic))), 1)


def _translatable(part: str) -> bool:
    return len(ARABIC_LETTER.findall(str(part))) >= 5


def translate_units(units: list[dict], translator: Translator | None = None) -> list[str]:
    """Adds text_en to each unit (from its source_parts) and returns the ids retranslated by sentence."""
    translator = translator or Translator()
    parts = [p for u in units for p in u["source_parts"] if _translatable(p)]
    english = dict(zip(parts, translator.translate_texts([mt_input(p) for p in parts])))

    retranslated, checked = [], set()
    for u in units:
        for p in u["source_parts"]:
            if p in english and p not in checked:
                checked.add(p)
                if _word_ratio(p, english[p]) < 1.0:
                    english[p] = " ".join(translator.translate_texts(_segments(p)))
                    retranslated.append(u["unit_id"])
        u["text_en"] = " ".join(" ".join(english[p].split()) for p in u["source_parts"] if p in english)
    return retranslated
