"""Vague or discretionary expressions in clause text (PBI-06, "unclear wording").

The expressions come from vague_expressions.json (a reviewed list, replaceable without code changes).
Matching is done on normalized text: diacritics and tatweel removed, alef/ya/ta marbuta forms unified,
so the list does not need every spelling variant. A phrase matches only as whole words, optionally
preceded by the conjunction و or ف.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

LIST_FILE = Path(__file__).with_name("vague_expressions.json")

_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_MAP = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})


def normalize(text: str) -> tuple[str, list[int]]:
    """Normalized text and, for each normalized character, its index in the original text."""
    out, index = [], []
    for i, ch in enumerate(text):
        if _DIACRITICS.match(ch):
            continue
        ch = ch.translate(_MAP)
        if ch.isspace():
            if out and out[-1] == " ":
                continue
            ch = " "
        out.append(ch)
        index.append(i)
    return "".join(out), index


@lru_cache(maxsize=1)
def load(path: str = str(LIST_FILE)) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    patterns = []
    for e in data["expressions"]:
        for phrase in e["phrases"]:
            norm, _ = normalize(phrase.strip())
            body = r"\s+".join(re.escape(w) for w in norm.split())
            patterns.append((re.compile(rf"(?<![\w])(?:[وف])?{body}(?![\w])"), e))
    # longer phrases first, so the most specific phrase wins an overlap
    patterns.sort(key=lambda p: -len(p[0].pattern))
    return {"kinds": data["kinds"], "version": data.get("version", ""), "patterns": patterns}


def find(text: str) -> list[dict]:
    """Non-overlapping matches: [{id, kind, kind_name, text (as written), start, end, why, question}]."""
    lst = load()
    norm, index = normalize(text or "")
    taken: list[tuple[int, int]] = []
    found = []
    for rx, e in lst["patterns"]:
        for m in rx.finditer(norm):
            a, b = m.start(), m.end()
            if any(a < y and x < b for x, y in taken):
                continue
            taken.append((a, b))
            start, end = index[a], index[b - 1] + 1
            found.append({"id": e["id"], "kind": e["kind"], "kind_name": lst["kinds"][e["kind"]],
                          "text": text[start:end], "start": start, "end": end,
                          "why": e["why"], "question": e["question"]})
    return sorted(found, key=lambda f: f["start"])


def find_in_units(units: list[dict]) -> dict[str, list[dict]]:
    """{unit_id: matches} for units that contain at least one expression."""
    out = {}
    for u in units:
        hits = find(u.get("text") or "")
        if hits:
            out[u["unit_id"]] = hits
    return out
