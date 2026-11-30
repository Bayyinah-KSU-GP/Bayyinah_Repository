"""Evidence check: the quote the model gave must be found in the clause text.

When a risk rests on something stated in the text and its quote is not found, the risk is marked «يحتاج مراجعة»
instead of «موجود».
"""
from __future__ import annotations

import re
import unicodedata


def norm(s: str) -> str:
    """Arabic normalization: removes diacritics and tatweel, unifies alef forms, ya and ta marbuta, and replaces
    punctuation with spaces."""
    s = unicodedata.normalize("NFKC", str(s))
    s = re.sub(r"[ً-ْـ]", "", s)
    s = re.sub("[إأآا]", "ا", s).replace("ى", "ي").replace("ة", "ه")
    s = re.sub(r"[^\w]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# Separators the model may use when it joins passages from several places (new line, «…», «...», «|»)
_PARTS = re.compile(r"\n+|…|\.\.\.+|\|")
_MIN_PART = 3  # shorter parts (after normalization), such as «1-», are not checked on their own


def found(evidence: str, source_text: str) -> bool:
    """True when the quote is not empty and is found verbatim (after normalization) in the text.

    When the model joined passages from several clauses (separated by a new line or «…»), the quote is accepted
    if every part is found verbatim in the text; at least one part must be long enough to check.
    """
    if not str(evidence).strip():
        return False
    src = norm(source_text)
    if norm(evidence) in src:
        return True
    parts = [norm(x) for x in _PARTS.split(str(evidence))]
    parts = [x for x in parts if len(x) >= _MIN_PART]
    return bool(parts) and all(x in src for x in parts)
