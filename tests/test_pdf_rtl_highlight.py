import importlib.util
from pathlib import Path

import pytest


def test_arabic_pdf_token_normalization():
    try:
        from app.backend.main import _pdf_tokens
    except (ImportError, ModuleNotFoundError) as exc:
        pytest.skip(f"Backend dependencies unavailable: {exc}")
    assert _pdf_tokens("إِنَّ الأَتعابَ  (١٠) أيام") == ["ان", "الاتعاب", "١٠", "ايام"]


def test_pdf_match_reverse_word_order():
    try:
        import pymupdf
        from app.backend.main import _matching_word_rects
    except (ImportError, ModuleNotFoundError) as exc:
        pytest.skip(f"PDF dependencies unavailable: {exc}")
    doc = pymupdf.open()
    page = doc.new_page()
    # The PDF word order is reversed relative to the requested clause.
    clause = "alpha bravo charlie delta echo foxtrot golf hotel india juliet"
    page.insert_text((50, 80), " ".join(reversed(clause.split())))
    assert len(_matching_word_rects(page, clause)) >= 8
    assert _matching_word_rects(page, "unrelated completely different contract text here and elsewhere") == []
    doc.close()
