"""Ambiguity detection with Model A (final version, modelA_final).

Two models, both Legal-BERT (nlpaueb/legal-bert-base-uncased) on the English text of each unit:

  1. Detection: three fine-tuned copies (seeds 2026, 7, 42). The ambiguity probability is the mean of the
     three; the unit is AMBIGUOUS when it is at least the threshold (detection_thresholds.json ->
     ensemble_threshold, chosen on the validation OOF predictions), or when the model's own lexicon
     (lexicon_original.txt, on the Arabic text) matched the unit (Hybrid).
  2. Type: one multi-label model with outputs TEMP, DISC, STD, INC, REF. For an AMBIGUOUS unit the type comes
     from the matched lexicon phrases when there are any, otherwise the most probable of TEMP/DISC/STD/INC
     (REF had no training examples). This rule was chosen by cross-validation on the ambiguous clauses.

The lexicon and its matching are exactly those used when Model A was evaluated, so the running Hybrid is the
evaluated one. It is separate from review/vague_expressions.json, which still provides the "why" and "question"
shown for unclear wording.

.env: BAYYINAH_AMBIGUITY_DIR = path to the modelA_final folder (kept outside the repository), containing
modelA_detection_seed2026/, modelA_detection_seed7/, modelA_detection_seed42/, modelA_type/ and
detection_thresholds.json. The lexicon file lexicon_original.txt sits next to this module.
"""

from __future__ import annotations

import json
import os
import re
import threading
from pathlib import Path

SEEDS = (2026, 7, 42)
MAX_LEN = 256                       # as in training
BATCH_SIZE = 16
TYPE_LABELS = ["TEMP", "DISC", "STD", "INC"]   # the first four outputs of the type model; REF is not chosen
TYPE_NAMES_AR = {"TEMP": "غموض زمني", "DISC": "تقدير طرف واحد", "STD": "معيار غير محدد",
                 "INC": "معلومة ناقصة", "REF": "إحالة غير واضحة"}
LEXICON_FILE = Path(__file__).with_name("lexicon_original.txt")
LEX_TYPE_MAP = {"OPEN": "INC", "DEFER": "INC"}   # old list tags: open list and deferred agreement = INC

# ---------------- lexicon (same normalization and matching as the evaluation) ----------------
_TASHKEEL = re.compile("[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]")
_NORM = {"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"}


def _normalize_with_map(text: str) -> tuple[str, list[int]]:
    out, idx = [], []
    for i, ch in enumerate(text):
        if _TASHKEEL.match(ch):
            continue
        out.append(_NORM.get(ch, ch))
        idx.append(i)
    return "".join(out), idx


def load_lexicon(path: Path = LEXICON_FILE) -> list[tuple[str, str | None]]:
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        typ = parts[1].strip().upper() if len(parts) > 1 and parts[1].strip() else None
        items.append((_normalize_with_map(parts[0].strip())[0], LEX_TYPE_MAP.get(typ, typ)))
    return sorted(items, key=lambda x: -len(x[0]))   # longest first


def lexicon_match(text_ar: str, lexicon: list[tuple[str, str | None]]) -> list[dict]:
    """Non-overlapping lexicon phrases in the Arabic text: [{text, start, end, type}]."""
    text_ar = str(text_ar or "")
    norm, idx = _normalize_with_map(text_ar)
    taken = [False] * len(norm)
    spans = []
    for pat, typ in lexicon:
        rx = r"(?:(?<![ء-ي])|(?<=[^ء-ي][وفبلك])|(?<=^[وفبلك]))" + re.escape(pat) + r"(?![ء-ي])"
        for m in re.finditer(rx, norm):
            s, e = m.start(), m.end()
            if any(taken[s:e]):
                continue
            for k in range(s, e):
                taken[k] = True
            a, b = idx[s], idx[e - 1] + 1
            spans.append({"text": text_ar[a:b], "start": a, "end": b, "type": typ})
    return sorted(spans, key=lambda x: x["start"])

_lock = threading.Lock()
_model = None


def model_dir() -> Path | None:
    value = (os.getenv("BAYYINAH_AMBIGUITY_DIR") or "").strip().strip('"')
    return Path(value) if value else None


def configured() -> bool:
    d = model_dir()
    return bool(d and (d / "detection_thresholds.json").exists()
                and all((d / f"modelA_detection_seed{s}" / "config.json").exists() for s in SEEDS)
                and (d / "modelA_type" / "config.json").exists())


class Model:
    """Loads the three detection models and the type model once."""

    def __init__(self, folder: Path):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.torch = torch
        info = json.loads((folder / "detection_thresholds.json").read_text(encoding="utf-8"))
        self.threshold = float(info["ensemble_threshold"])
        self.description = "Model A, Legal-BERT x3 + type model"
        self.tokenizer = AutoTokenizer.from_pretrained(folder / f"modelA_detection_seed{SEEDS[0]}")
        load = lambda d: AutoModelForSequenceClassification.from_pretrained(folder / d).eval()  # noqa: E731
        self.detectors = [load(f"modelA_detection_seed{s}") for s in SEEDS]
        self.type_model = load("modelA_type")
        self.lexicon = load_lexicon()

    def _logits(self, model, texts: list[str]):
        out = []
        with self.torch.no_grad():
            for i in range(0, len(texts), BATCH_SIZE):
                enc = self.tokenizer(texts[i:i + BATCH_SIZE], truncation=True, max_length=MAX_LEN,
                                     padding=True, return_tensors="pt")
                out.append(model(**enc).logits.float())
        return self.torch.cat(out)

    def predict(self, texts: list[str]) -> list[float]:
        """Ambiguity probability per text: mean of the three detection models."""
        probs = [self.torch.softmax(self._logits(m, texts), -1)[:, 1] for m in self.detectors]
        return self.torch.stack(probs).mean(0).tolist()

    def predict_types(self, texts: list[str]) -> list[list[float]]:
        """Sigmoid per type output (TEMP, DISC, STD, INC, REF)."""
        return self.torch.sigmoid(self._logits(self.type_model, texts)).tolist()


def get_model() -> Model:
    global _model
    with _lock:
        if _model is None:
            _model = Model(model_dir())
        return _model


def decide_types(type_probs: list[float] | None, spans: list[dict]) -> list[str]:
    """Types of the matched lexicon phrases when they have any, otherwise the most probable model type."""
    from_list = sorted({s["type"] for s in spans if s.get("type")})
    if from_list:
        return from_list
    if type_probs is None:
        return []
    first4 = type_probs[:len(TYPE_LABELS)]
    return [TYPE_LABELS[first4.index(max(first4))]]


def detect_units(units: list[dict], model=None) -> dict:
    """Adds `ambiguity` to every unit that has an English text: Hybrid label, probability, lexicon spans, types."""
    model = model or get_model()
    todo = [u for u in units if u.get("text_en")]
    probs = model.predict([u["text_en"] for u in todo]) if todo else []
    flagged, spans = [], {}
    for u, p in zip(todo, probs):
        hits = spans[u["unit_id"]] = lexicon_match(u.get("text") or "", model.lexicon)
        bert = p >= model.threshold
        u["ambiguity"] = {"label": "AMBIGUOUS" if (bert or hits) else "CLEAR", "p_ambiguous": round(float(p), 3),
                          "by_model": bert, "by_lexicon": bool(hits), "spans": hits, "types": []}
        if u["ambiguity"]["label"] == "AMBIGUOUS":
            flagged.append(u)
    need = [u for u in flagged if not decide_types(None, spans[u["unit_id"]])]
    type_probs = dict(zip([u["unit_id"] for u in need], model.predict_types([u["text_en"] for u in need]))) if need else {}
    for u in flagged:
        types = decide_types(type_probs.get(u["unit_id"]), spans[u["unit_id"]])
        u["ambiguity"]["types"] = [{"type": t, "name": TYPE_NAMES_AR[t]} for t in types]
    for u in units:
        u.setdefault("ambiguity", None)
    return {"threshold": model.threshold, "model": model.description, "checked": len(todo), "ambiguous": len(flagged)}
