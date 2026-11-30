#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Bayyinah Contract Structure Engine
==================================
Version: 3.1.0

كود الزميلة لتقسيم البنود كما أُرسل (نفس المنطق حرفياً؛ فقط تنسيق الأسطر مضغوط).

Text-first contract splitter for Arabic and English contracts.

Pipeline:
    TXT -> Decode -> Normalize while preserving legal text -> Generate heading candidates
    -> Analyze document-wide structure -> Select main heading level -> Segment main clauses
    -> Validate -> Confidence + warnings -> JSON

Important:
- Heading density is diagnostic only.
- It does NOT reduce confidence.
- Explicit headings such as المادة / Article are stronger evidence.
- Numbered lists are not automatically treated as main clauses.
- Hierarchical numbering is recognized but is not automatically
  exported as subclauses.
- Confidence is a heuristic structural-confidence score,
  NOT a statistical probability.
"""

from __future__ import annotations

import json
import math
import re
import sys
import traceback

from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median
from typing import Optional


# ============================================================
# 0. CONFIGURATION
# ============================================================

VERSION = "3.8.0"
# v3.8: - تعريف الأطراف المرقم في التمهيد ("أولاً: ... ويشار إليه") ما ينحسب بنوداً إذا رجع الترقيم يبدأ من 1 بعد التمهيد
#       - مربع التواقيع في آخر العقد (الطرف الأول/الثاني، الاسم، التوقيع، التاريخ) ينفصل عن آخر بند
#       - "الشركة:" و"المؤسسة:" تنحسب أسطر توقيع
# v3.7: - إشارة لبند داخل جملة انكسرت لسطر جديد ("... على غير ذلك في / البند العاشر .") ما تنحسب عنوان:
#         عنوان صريح بلا عنوان نصي، والسطر قبله ما خلص جملته، ورقمه خارج التسلسل أو يتكرر بعده
#       - عنوان صريح قبله رمز تعداد ("* البند السابع : ...") ينعرف عنواناً
#       - عقد بعناوين صريحة (المادة/البند): سطر عريض قصير بنفس شكل العناوين (نفس الحجم) بعد أول بند
#         ينحسب بنداً حتى لو بلا رقم ("الاختصاص والنسخ")
#       - أسطر تتكرر في كل صفحة تنحذف من النص: ترويسة الصفحة ("عقد اتفاق / Contract")، "يتبع"،
#         "صفحة N من M" كسطر كامل، وأسطر رموز بس ("=")
#       - مربع التواقيع أسفل كل صفحة (مو بس آخر العقد) ينحذف من البنود
#       - التواقيع: "الإسم" بالهمزة، سطر اسم بعد التعبئة ("خالد عبدالله الشهري")، وقسم يبدأ بسطر "التوقيع" لحاله
# v3.6: - تذييل "صفحة N من M" يُحذف من النص (OCR / ملصوق) إذا كان سطراً كاملاً عند حدود صفحة
#         أو متكرراً بترقيم متسلسل، فتنفصل التواقيع أيضاً
#       - عنوان قصير (5 كلمات أو أقل) ينتهي بنقطة يبقى عنواناً
#       - ہ ە ← ه
# v3.5: - "المادة 1 - نطاق الخدمة: يلتزم ..." (عنوان ونص في سطر واحد، شائع في OCR والنص الملصوق):
#         العنوان قبل أول ":" والباقي نص البند، لكل العناوين الصريحة (المادة/البند/أولاً)
#       - ی و ک الفارسية (تطلع من OCR وبعض ملفات Word) ← ي و ك العربية
#       - سطر رابط المنصة بعد التواقيع ("watheeq.sa") لا يمنع فصل التواقيع
#       - علامات الصفحات في النص ("===== PAGE 2 =====" / "===== صفحة 2 ...") تعطي رقم صفحة كل بند
#       - input_type="ocr": نص من OCR، مع تنبيه لتأكيد الأرقام والتواريخ
# v3.4: مدخلان مختلفان:
#   - "pdf": ملف JSON من كود الاستخراج → يُستخدم معه شكل الصفحة (المسافة فوق السطر، حجم الخط،
#            العريض، الجداول) لتأكيد العناوين، ويحمل كل بند مكانه (الصفحة ورقم السطر في الـ PDF)
#   - "text": نص ملصوق من المستخدم → لا شكل، فقط ما في النص نفسه (الترقيم، الأسطر الفاضية، طول السطر)
# v3.3: كل بند رئيسي تنقسم نقاطه المرقمة (1. 2. / •) لبنود فرعية C003.1 ... مع عنوان البند
#       الرئيسي والجملة التمهيدية؛ مستوى واحد فقط (أ. ب. ت. تبقى داخل النقطة)
# v3.2 (تعديلات على نسخة الزميلة 3.1):
#   1. النص قبل أول بند (العنوان، التاريخ، الأطراف) يُحفظ كبند أول "الديباجة" بدل ما يُحذف
#   2. "أولاً / ثانياً ... عاشراً / حادي عشر" تُعرف كعناوين (مع الفواصل : / - .)
#   3. أسطر الجداول ("| أولاً : ... |") تُقرأ بعد حذف حدود الجدول
#   4. العريض دليل على العنوان فقط إذا كان نادراً في العقد (بعض العقود كلها عريضة)
#   5. عقود عناوينها عريضة بدون ترقيم: العناوين العريضة القصيرة تصير بنوداً
#   6. عنوان طويل بعد "المادة ..:" يُقسم عند أول ":" (العنوان قبلها والباقي نص البند)
#   7. التواقيع في آخر العقد تُفصل عن آخر بند
BOLD_DISTINCTIVE_MAX_RATIO = 0.5   # إذا أكثر من نص الأسطر عريضة، العريض ليس دليلاً على العنوان
BOLD_HEADING_MAX_LEN = 60
LARGE_FONT_RATIO = 1.15            # v3.4: خط أكبر من المتن بهالنسبة = عنوان محتمل (ملف PDF فقط)
HEADING_GAP_FACTOR = 1.5           # v3.4: مسافة فوق العنوان ≥ 1.5 × المسافة المعتادة فوق النص
PLAIN_HEADING_MIN_NEXT_LEN = 60    # v3.4 (نص ملصوق): العنوان يتبعه سطر أطول من هذا (فقرة)
MIN_MAIN_HEADINGS = 2
MAX_HEADING_TEXT_LEN = 220
SHORT_HEADING_LEN = 100
MIN_ACCEPTABLE_CONFIDENCE = 0.58
MIN_AVERAGE_CLAUSE_CHARS = 40
ENCODINGS = ("utf-8-sig", "utf-8", "cp1256", "cp1252")
DEBUG = False


# ============================================================
# 1. DATA MODELS
# ============================================================

@dataclass
class LineInfo:
    index: int
    raw: str
    text: str
    bold: bool = False
    # v3.4: من ملف الاستخراج (None في النص الملصوق)
    page: Optional[int] = None
    row_id: Optional[str] = None
    gap_ratio: Optional[float] = None      # المسافة فوق السطر ÷ حجم الخط
    size_ratio: Optional[float] = None     # حجم الخط ÷ حجم خط المتن
    in_table: bool = False
    # v3.4: من النص الملصوق
    blank_before: int = 0                  # عدد الأسطر الفاضية قبل السطر


@dataclass
class HeadingCandidate:
    line_index: int
    number: str
    title: str
    family: str
    source_type: str
    level: int = 1
    bold: bool = False
    score: float = 0.0
    reasons: list[str] = field(default_factory=list)


@dataclass
class ValidationResult:
    confidence: float
    needs_review: bool
    warnings: list[str]
    metrics: dict


# ============================================================
# 2. DIGIT NORMALIZATION
# ============================================================

ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")


def normalize_digits(text: str) -> str:
    return text.translate(ARABIC_DIGITS).translate(PERSIAN_DIGITS)


# ============================================================
# 3. ARABIC ORDINALS
# ============================================================

ORDINAL_MAP = {
    "الأول": 1, "الأولى": 1, "الاول": 1, "الاولى": 1,
    "الثاني": 2, "الثانية": 2,
    "الثالث": 3, "الثالثة": 3,
    "الرابع": 4, "الرابعة": 4,
    "الخامس": 5, "الخامسة": 5,
    "السادس": 6, "السادسة": 6,
    "السابع": 7, "السابعة": 7,
    "الثامن": 8, "الثامنة": 8,
    "التاسع": 9, "التاسعة": 9,
    "العاشر": 10, "العاشرة": 10,
    "الحادي عشر": 11, "الحادية عشرة": 11,
    "الثاني عشر": 12, "الثانية عشرة": 12,
    "الثالث عشر": 13, "الثالثة عشرة": 13,
    "الرابع عشر": 14, "الرابعة عشرة": 14,
    "الخامس عشر": 15, "الخامسة عشرة": 15,
    "السادس عشر": 16, "السادسة عشرة": 16,
    "السابع عشر": 17, "السابعة عشرة": 17,
    "الثامن عشر": 18, "الثامنة عشرة": 18,
    "التاسع عشر": 19, "التاسعة عشرة": 19,
    "العشرون": 20,
    "الحادي والعشرون": 21, "الحادية والعشرون": 21,
    "الثاني والعشرون": 22, "الثانية والعشرون": 22,
    "الثالث والعشرون": 23, "الثالثة والعشرون": 23,
    "الرابع والعشرون": 24, "الرابعة والعشرون": 24,
    "الخامس والعشرون": 25, "الخامسة والعشرون": 25,
    "السادس والعشرون": 26, "السادسة والعشرون": 26,
    "السابع والعشرون": 27, "السابعة والعشرون": 27,
    "الثامن والعشرون": 28, "الثامنة والعشرون": 28,
    "التاسع والعشرون": 29, "التاسعة والعشرون": 29,
    "الثلاثون": 30,
}

# v3.2: الترقيم الوصفي بالحال "أولاً، ثانياً..." (مع/بدون تنوين وهمزة)
_ADVERBIAL = {
    1: ("أولا", "اولا"), 2: ("ثانيا",), 3: ("ثالثا",), 4: ("رابعا",), 5: ("خامسا",),
    6: ("سادسا",), 7: ("سابعا",), 8: ("ثامنا",), 9: ("تاسعا",), 10: ("عاشرا",),
}
for _n, _forms in _ADVERBIAL.items():
    for _f in _forms:
        ORDINAL_MAP[_f] = _n
        ORDINAL_MAP[_f + "ً"] = _n
        ORDINAL_MAP[_f[:-1] + "ًا"] = _n
_TEENS = {11: ("حادي", "الحادي"), 12: ("ثاني", "الثاني"), 13: ("ثالث", "الثالث"),
          14: ("رابع", "الرابع"), 15: ("خامس", "الخامس"), 16: ("سادس", "السادس"),
          17: ("سابع", "السابع"), 18: ("ثامن", "الثامن"), 19: ("تاسع", "التاسع")}
for _n, _forms in _TEENS.items():
    for _f in _forms:
        ORDINAL_MAP.setdefault(_f + " عشر", _n)

ORDINAL_PATTERN = "|".join(sorted(map(re.escape, ORDINAL_MAP.keys()), key=len, reverse=True))


# ============================================================
# 4. ROMAN NUMERALS
# ============================================================

ROMAN_RE = re.compile(
    r"^(?=[IVXLCDM]+$)"
    r"M{0,4}"
    r"(CM|CD|D?C{0,3})"
    r"(XC|XL|L?X{0,3})"
    r"(IX|IV|V?I{0,3})$",
    re.IGNORECASE
)


def roman_to_int(value: str) -> Optional[int]:
    value = value.upper()
    if not ROMAN_RE.fullmatch(value):
        return None
    values = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    result = 0
    previous = 0
    for char in reversed(value):
        current = values[char]
        if current < previous:
            result -= current
        else:
            result += current
            previous = current
    return result


# ============================================================
# 5. FAMILY NORMALIZATION
# ============================================================

TYPE_FAMILIES = {
    "المادة": "article", "مادة": "article", "article": "article",
    "البند": "clause", "بند": "clause", "clause": "clause",
    "القسم": "section", "قسم": "section", "section": "section",
    "الفصل": "chapter", "فصل": "chapter", "chapter": "chapter",
    "الباب": "chapter", "باب": "chapter",
    "الجزء": "part", "جزء": "part", "part": "part",
}


def normalize_family(value: str) -> str:
    return TYPE_FAMILIES.get(value.lower(), value.lower())


# ============================================================
# 6. LINE PREPROCESSING
# ============================================================

PAGE_SEPARATOR_RE = re.compile(r"^=+\s*(?:صفحة|page)\s*\d+.*=+$", re.IGNORECASE)


PAGE_NUMBER_IN_MARKER_RE = re.compile(r"(?:صفحة|page)\s*(\d+)", re.IGNORECASE)
# v3.5: ی و ک الفارسية ← ي و ك العربية ("التوقیع" من OCR لا تطابق "التوقيع")
# v3.6: + ہ ە (هاء أردية/كردية من OCR: "التمہيد") ← ه
PERSIAN_LETTERS = str.maketrans({"ی": "ي", "ک": "ك", "ہ": "ه", "ە": "ه"})


def parse_line(raw_line: str, index: int) -> Optional[LineInfo]:
    raw = raw_line.strip().translate(PERSIAN_LETTERS)
    if not raw:
        return None
    # Ignore known header/footer marker
    if "[ترويسة/تذييل]" in raw:
        return None
    if "[header/footer]" in raw.lower():
        return None
    # Ignore page separator
    if PAGE_SEPARATOR_RE.match(raw):
        return None
    # Preserve bold as optional evidence
    bold = ("[عريض]" in raw or "[bold]" in raw.lower())
    text = raw.replace("[عريض]", "")
    text = re.sub(r"\[bold\]", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+", " ", text).strip()
    # v3.2: حدود خلايا الجدول من كود الاستخراج ("| أولاً : نطاق العقد |")
    if text.startswith("|"):
        text = re.sub(r"^\|\s*|\s*\|$", "", text).strip()
        text = re.sub(r"^\|\s*", "", text).strip()          # خلية أولى فاضية "|  | نص |"
    if not text or re.fullmatch(r"\[جدول \d+\]", text):     # v3.2: علامة بداية جدول من كود الاستخراج
        return None
    normalized = normalize_digits(text)
    # Standalone page number
    if re.fullmatch(r"\d{1,4}", normalized):
        return None
    return LineInfo(index=index, raw=raw, text=text, bold=bold)


def read_lines(text: str) -> list[LineInfo]:
    """نص ملصوق (أو ملف نص): كل سطر غير فاضي، مع عدد الأسطر الفاضية قبله."""
    result = []
    blanks = 0
    page = None
    for index, raw in enumerate(text.splitlines()):
        # v3.5: "===== PAGE 2 =====" (OCR) أو "===== صفحة 2 [ok] =====" (ملف نص الاستخراج)
        if PAGE_SEPARATOR_RE.match(raw.strip()):
            m = PAGE_NUMBER_IN_MARKER_RE.search(raw)
            page = int(m.group(1)) if m else page
            continue
        parsed = parse_line(raw, index)
        if parsed:
            parsed.blank_before = blanks
            parsed.page = page
            result.append(parsed)
            blanks = 0
        elif not raw.strip():
            blanks += 1
    return drop_page_footers(result)


# v3.6: "صفحة 2 من 4" / "Page 2 of 4" كسطر كامل لحاله (مو داخل جملة)
PAGE_FOOTER_RE = re.compile(r"^\W*(?:صفحة|الصفحة|page)\s*(\d+)\s*(?:من|/|of)\s*(\d+)\W*$", re.IGNORECASE)


def drop_page_footers(lines: list[LineInfo]) -> list[LineInfo]:
    """
    v3.6: يحذف تذييل رقم الصفحة من النص (OCR / ملصوق)، بشرطين حتى لا يُحذف كلام من بند:
      - السطر كله "صفحة N من M" فقط؛
      - وعند حدود صفحة (آخر سطر في صفحته أو أولها) إذا النص فيه علامات صفحات،
        أو يتكرر بترقيم متسلسل (صفحة 1 من 4، صفحة 2 من 4 ...) إذا ما فيه علامات.
    """
    matches = {i: PAGE_FOOTER_RE.match(normalize_digits(l.text)) for i, l in enumerate(lines)}
    matches = {i: m for i, m in matches.items() if m}
    if not matches:
        return lines
    drop = set()
    if any(l.page is not None for l in lines):
        for i in matches:
            prev_page = lines[i - 1].page if i > 0 else None
            next_page = lines[i + 1].page if i + 1 < len(lines) else None
            if prev_page != lines[i].page or next_page != lines[i].page:
                drop.add(i)
    else:
        by_total = defaultdict(list)
        for i, m in matches.items():
            by_total[m.group(2)].append((int(m.group(1)), i))
        for items in by_total.values():
            numbers = [n for n, _ in sorted(items, key=lambda x: x[1])]
            if len(items) >= 2 and numbers == sorted(numbers) and len(set(numbers)) == len(numbers):
                drop.update(i for _, i in items)
    return [l for i, l in enumerate(lines) if i not in drop]


CONTINUED_RE = re.compile(r"^\W*(يتبع|تابع|يتبع\s*في\s*الصفحة\s*التالية)\W*$")
NAME_LIKE_MAX_WORDS = 5


def _key(text: str) -> str:
    return re.sub(r"[\s\W_]+", "", normalize_digits(text)).lower()


def drop_page_furniture(lines: list[LineInfo]) -> tuple[list[LineInfo], int]:
    """
    v3.7: أسطر مو من نص العقد:
      - سطر رموز بس ("=")، و"يتبع"، و"صفحة N من M" كسطر كامل في أي مكان
      - ترويسة الصفحة: من الصفحة الثانية وطالع، أول 3 أسطر في الصفحة إذا نفس السطر موجود
        في أول 3 أسطر من صفحة ثانية ("عقد اتفاق / Contract")
    """
    if not lines:
        return lines, 0
    drop = set()
    for i, l in enumerate(lines):
        if re.fullmatch(r"[=~*#»«]+", l.text.replace(" ", "")):      # "=" من OCR (النقاط والخطوط فراغات تعبئة، تبقى)
            drop.add(i)
        elif CONTINUED_RE.match(l.text) or PAGE_FOOTER_RE.match(normalize_digits(l.text)):
            drop.add(i)
    pages = sorted({l.page for l in lines if l.page is not None})
    if len(pages) >= 2:
        tops = {}
        for p in pages:
            idx = [i for i, l in enumerate(lines) if l.page == p and i not in drop][:3]
            tops[p] = idx
        for p in pages[1:]:
            others = {_key(lines[j].text) for q in pages if q != p for j in tops[q]}
            for i in tops[p]:
                k = _key(lines[i].text)
                if k and k in others and len(lines[i].text) <= 60:
                    drop.add(i)
                else:
                    break
    return [l for i, l in enumerate(lines) if i not in drop], len(drop)


def _is_signature_line(text: str) -> bool:
    t = text.strip()
    # "التوقيع عليها." بقية جملة انكسرت، مو سطر توقيع
    if re.search(r"[\u0621-\u064A]\s*\.$", t) and ":" not in t:
        return False
    return bool(SIGNATURE_LINE_RE.match(t))


def _is_name_line(text: str) -> bool:
    """سطر اسم بعد التعبئة: 2-5 كلمات عربية بلا أرقام ولا علامات نهاية جملة."""
    t = text.strip()
    words = t.split()
    return (2 <= len(words) <= NAME_LIKE_MAX_WORDS and not re.search(r"[0-9٠-٩.،,:;؛!؟?]", t)
            and bool(re.fullmatch(r"[\u0621-\u064A\u0640\s]+", t)))


def drop_page_signature_blocks(lines: list[LineInfo]) -> tuple[list[LineInfo], int]:
    """
    v3.7: مربع التواقيع أسفل كل صفحة ("الطرف الأول (العميل) / الاسم: / التوقيع:") يتكرر في عقود كثيرة.
    ينحذف إذا: 3 أسطر توقيع أو أكثر متتالية، فيها "توقيع"، وتنتهي عند آخر الصفحة، والصفحة مو الأخيرة
    (تواقيع آخر العقد تنفصل في split_signatures).
    """
    pages = sorted({l.page for l in lines if l.page is not None})
    if len(pages) < 2:
        return lines, 0
    drop = set()
    for p in pages[:-1]:
        idx = [i for i, l in enumerate(lines) if l.page == p]
        if not idx:
            continue
        k = len(idx)
        while k > 0 and (_is_signature_line(lines[idx[k - 1]].text)
                         or (_is_name_line(lines[idx[k - 1]].text) and k - 2 >= 0
                             and _is_signature_line(lines[idx[k - 2]].text))):
            k -= 1
        block = idx[k:]
        if len(block) >= 3 and any(re.search(r"توقيع", lines[i].text) for i in block):
            drop.update(block)
    return [l for i, l in enumerate(lines) if i not in drop], len(drop)


def read_lines_from_extraction(extraction: dict) -> list[LineInfo]:
    """
    v3.4: أسطر العقد من ملف JSON الناتج من كود الاستخراج، بنفس ترتيب ملف النص،
    مع شكل كل سطر. الترويسات والتذييلات وأرقام الصفحات تُحذف، والجدول يُقرأ صفاً صفاً
    من خلاياه (أسطر الصفحة داخل الجدول تخلط الأعمدة).
    """
    result = []
    for page in extraction.get("pages", []):
        printed = set()
        for row in page.get("rows", []):
            if row.get("is_header_footer") or row.get("is_page_number"):
                continue
            t_id = row.get("in_table")
            if t_id is not None:
                if t_id in printed:
                    continue
                printed.add(t_id)
                table = next((t for t in page.get("tables", []) if t.get("id") == t_id), None)
                for k, cells in enumerate(table["rows"] if table else []):
                    text = " | ".join(re.sub(r"\s+", " ", c).strip() for c in cells if c and c.strip())
                    if text:
                        result.append(LineInfo(
                            index=len(result), raw=text, text=text, page=page["page"],
                            row_id=f"p{page['page']}_t{t_id}_r{k}", in_table=True))
                continue
            text = re.sub(r"\s+", " ", row.get("text", "")).strip()
            if not text or re.fullmatch(r"\d{1,4}", normalize_digits(text)):
                continue
            result.append(LineInfo(
                index=len(result), raw=row.get("text", ""), text=text, bold=bool(row.get("bold")),
                page=page["page"], row_id=row.get("id"), gap_ratio=row.get("gap_ratio"),
                size_ratio=row.get("size_ratio")))
    return result


# ============================================================
# 7. HEADING REGEXES
# ============================================================

NAMED_NUMERIC_RE = re.compile(
    r"^\s*"
    r"(المادة|مادة|البند|بند|"
    r"الفصل|فصل|القسم|قسم|"
    r"الباب|باب|الجزء|جزء|"
    r"Article|Clause|Section|Chapter|Part)"
    r"\s*"
    r"(?:رقم\s*)?"
    r"\(?\s*"
    r"([0-9٠-٩۰-۹]+"
    r"(?:\s*[./-]\s*[0-9٠-٩۰-۹]+)*)"
    r"\s*\)?"
    r"\s*"
    r"[:.\-–—/]?"
    r"\s*"
    r"(.*?)"
    r"\s*$",
    re.IGNORECASE
)

NAMED_ORDINAL_RE = re.compile(
    rf"^\s*"
    rf"(المادة|مادة|البند|بند|"
    rf"الفصل|فصل|القسم|قسم|"
    rf"الباب|باب|الجزء|جزء)"
    rf"\s+"
    rf"({ORDINAL_PATTERN})"
    rf"\s*"
    rf"[:.\-–—/]?"
    rf"\s*"
    rf"(.*?)"
    rf"\s*$"
)

ENGLISH_ROMAN_RE = re.compile(
    r"^\s*"
    r"(Article|Clause|Section|Chapter|Part)"
    r"\s+"
    r"([IVXLCDM]+)"
    r"\s*"
    r"[:.\-–—/]?"
    r"\s*"
    r"(.*?)"
    r"\s*$",
    re.IGNORECASE
)

PLAIN_HIERARCHICAL_RE = re.compile(
    r"^\s*"
    r"([0-9٠-٩۰-۹]+"
    r"(?:\.[0-9٠-٩۰-۹]+)+)"
    r"\s*"
    r"[.)\-:–—]?"
    r"\s+"
    r"(.+?)"
    r"\s*$"
)

PLAIN_NUMBERED_RE = re.compile(
    r"^\s*"
    r"([0-9٠-٩۰-۹]+)"
    r"\s*"
    r"[.)\-:–—]"
    r"\s+"
    r"(.+?)"
    r"\s*$"
)

ARABIC_ORDINAL_ONLY_RE = re.compile(
    rf"^\s*"
    rf"({ORDINAL_PATTERN})"
    rf"\s*"
    rf"[:.\-–—/]"
    rf"\s*"                 # v3.2: "خامسا/مدة العقد" بدون مسافة بعد الفاصل
    rf"(.+?)"
    rf"\s*$"
)


# ============================================================
# 8. HEADING HELPERS
# ============================================================

def hierarchy_level(number: str) -> int:
    normalized = normalize_digits(number)
    parts = re.split(r"[./-]", normalized)
    return max(1, len(parts))


def numeric_root(number: str) -> Optional[int]:
    normalized = normalize_digits(number)
    first = re.split(r"[./-]", normalized)[0]
    try:
        return int(first)
    except ValueError:
        return None


def heading_text_quality(title: str) -> float:
    title = title.strip()
    if not title:
        return 0.6
    length = len(title)
    if length <= 60:
        return 1.0
    if length <= 100:
        return 0.85
    if length <= 160:
        return 0.55
    if length <= MAX_HEADING_TEXT_LEN:
        return 0.25
    return 0.0


def sentence_like(text: str) -> bool:
    text = text.strip()
    if not text:
        return False
    if len(text) > 150:
        return True
    if re.search(r"[.!؟?؛;]$", text):
        return True
    lower = text.lower()
    arabic_starters = (
        "يلتزم ", "يتعهد ", "يجب ", "يحق ", "يقوم ",
        "على الطرف ", "يتعين ", "يوافق ", "يتوجب ",
    )
    if any(lower.startswith(x) for x in arabic_starters):
        return True
    english_starters = (
        "the party shall ", "the client shall ", "the contractor shall ",
        "the freelancer shall ", "the parties shall ", "shall ", "must ",
    )
    if any(lower.startswith(x) for x in english_starters):
        return True
    return False


# ============================================================
# 9. GENERATE HEADING CANDIDATES
# ============================================================

LEADING_BULLET_RE = re.compile(r"^[*•●▪◦■]\s*")


def detect_candidate(line: LineInfo) -> Optional[HeadingCandidate]:
    text = line.text
    # v3.7: "* البند السابع : ..." → رمز التعداد قبل العنوان الصريح ما يمنع التعرف عليه
    bare = LEADING_BULLET_RE.sub("", text, count=1)
    if bare != text and (NAMED_NUMERIC_RE.match(bare) or NAMED_ORDINAL_RE.match(bare)):
        text = bare

    # Named numeric: المادة 1 / المادة (1) / Article 1
    match = NAMED_NUMERIC_RE.match(text)
    if match:
        family_raw = match.group(1)
        number = normalize_digits(match.group(2))
        title = match.group(3).strip()
        candidate = HeadingCandidate(
            line_index=line.index, number=number, title=title,
            family=normalize_family(family_raw), source_type="named_numeric",
            level=hierarchy_level(number), bold=line.bold)
        candidate.score += 5.0
        candidate.reasons.append("explicit named heading")
        return candidate

    # Arabic named ordinal: المادة الأولى
    match = NAMED_ORDINAL_RE.match(text)
    if match:
        family_raw = match.group(1)
        ordinal = match.group(2)
        title = match.group(3).strip()
        number = ORDINAL_MAP.get(ordinal)
        candidate = HeadingCandidate(
            line_index=line.index, number=str(number), title=title,
            family=normalize_family(family_raw), source_type="named_ordinal",
            level=1, bold=line.bold)
        candidate.score += 5.0
        candidate.reasons.append("explicit Arabic ordinal heading")
        return candidate

    # English Roman numeral: ARTICLE IV
    match = ENGLISH_ROMAN_RE.match(text)
    if match:
        family_raw = match.group(1)
        roman = match.group(2)
        number = roman_to_int(roman)
        if number is not None:
            candidate = HeadingCandidate(
                line_index=line.index, number=str(number), title=match.group(3).strip(),
                family=normalize_family(family_raw), source_type="named_roman",
                level=1, bold=line.bold)
            candidate.score += 5.0
            candidate.reasons.append("explicit Roman-numeral heading")
            return candidate

    # Hierarchical: 3.1 Payment
    match = PLAIN_HIERARCHICAL_RE.match(text)
    if match:
        number = normalize_digits(match.group(1))
        title = match.group(2).strip()
        if len(title) <= MAX_HEADING_TEXT_LEN:
            candidate = HeadingCandidate(
                line_index=line.index, number=number, title=title,
                family="hierarchical", source_type="hierarchical",
                level=hierarchy_level(number), bold=line.bold)
            candidate.score += 2.4
            candidate.reasons.append("hierarchical numbering")
            return candidate

    # Plain numbered: 1. Definitions
    match = PLAIN_NUMBERED_RE.match(text)
    if match:
        number = normalize_digits(match.group(1))
        title = match.group(2).strip()
        if len(title) <= MAX_HEADING_TEXT_LEN:
            candidate = HeadingCandidate(
                line_index=line.index, number=number, title=title,
                family="numbered", source_type="numbered",
                level=1, bold=line.bold)
            candidate.score += 1.5
            candidate.reasons.append("plain numbering")
            return candidate

    # Arabic ordinal-only: أولاً: التمهيد
    match = ARABIC_ORDINAL_ONLY_RE.match(text)
    if match:
        ordinal = match.group(1)
        number = ORDINAL_MAP.get(ordinal)
        title = match.group(2).strip()
        candidate = HeadingCandidate(
            line_index=line.index, number=str(number), title=title,
            family="ordinal", source_type="ordinal_only",
            level=1, bold=line.bold)
        candidate.score += 2.2
        candidate.reasons.append("Arabic ordinal structure")
        return candidate

    return None


DOCUMENT_TITLE_RE = re.compile(r"^(عقد|اتفاقية|نموذج)\s")
SIGNATURE_START_RE = re.compile(r"^(توقيع|التوقيع|الطرف الأول|الطرف الثاني|الاسم|الإسم|التاريخ|الختم|الصفة)")


def looks_like_heading_text(text: str) -> bool:
    """نص قصير لا يشبه الجملة، وليس عنوان العقد ولا توقيعاً (شرط مشترك لكل العناوين بلا ترقيم)."""
    if len(text) > BOLD_HEADING_MAX_LEN or not re.search(r"[A-Za-zء-ي]", text):
        return False
    if re.search(r"[.،,;؛]$", text) or re.match(r"^[0-9٠-٩(\[•\-–—|]", text) or "|" in text:
        return False
    if DOCUMENT_TITLE_RE.match(text) or SIGNATURE_START_RE.match(text):
        return False
    lower = text.lower()
    if any(lower.startswith(x) for x in ("يلتزم ", "يتعهد ", "يجب ", "يحق ", "يقوم ", "يتعين ", "يوافق ")):
        return False
    return True


def is_large(line: Optional[LineInfo]) -> bool:
    return line is not None and line.size_ratio is not None and line.size_ratio >= LARGE_FONT_RATIO


def is_bold_heading(line: LineInfo, next_line: Optional[LineInfo]) -> bool:
    """
    v3.2: عنوان عريض بدون ترقيم ("محل العقد ونطاقه"): سطر عريض قصير لا يشبه الجملة،
    وبعده سطر عادي (نص البند). عنوان العقد نفسه والتواقيع ليست بنوداً.
    v3.4 (ملف PDF): الخط الأكبر من المتن يقوم مقام العريض (عقود تميّز العناوين بالحجم).
    """
    if next_line is None or line.in_table:
        return False
    marked = line.bold or is_large(line)
    next_marked = next_line.bold or is_large(next_line)
    if not marked or next_marked:
        return False
    return looks_like_heading_text(line.text)


def is_plain_heading(line: LineInfo, next_line: Optional[LineInfo], first: bool) -> bool:
    """
    v3.4 (نص ملصوق، بلا عريض ولا أحجام): سطر قصير لا يشبه الجملة، قبله سطر فاضي
    (أو أول النص)، وبعده فقرة طويلة. دليل ضعيف، فالنتيجة دائماً تحتاج مراجعة.
    """
    if next_line is None or not (first or line.blank_before > 0):
        return False
    if len(next_line.text) <= PLAIN_HEADING_MIN_NEXT_LEN:
        return False
    return looks_like_heading_text(line.text)


def generate_candidates(lines: list[LineInfo], input_type: str = "text") -> list[HeadingCandidate]:
    candidates = []
    for i, line in enumerate(lines):
        next_line = lines[i + 1] if i + 1 < len(lines) else None
        candidate = detect_candidate(line)
        if candidate:
            candidates.append(candidate)
        elif is_bold_heading(line, next_line):
            candidate = HeadingCandidate(
                line_index=line.index, number="", title=line.text.rstrip(" :："),
                family="bold", source_type="bold_heading", level=1, bold=True)
            candidate.score += 2.0
            candidate.reasons.append("short bold/large line followed by body text")
            candidates.append(candidate)
        elif input_type in ("text", "ocr") and is_plain_heading(line, next_line, i == 0):
            candidate = HeadingCandidate(
                line_index=line.index, number="", title=line.text.rstrip(" :："),
                family="plain", source_type="plain_heading", level=1)
            candidate.score += 1.5
            candidate.reasons.append("short line after a blank line, followed by a paragraph")
            candidates.append(candidate)
    return candidates


def confirm_with_layout(candidates: list[HeadingCandidate], lines: list[LineInfo]) -> float:
    """
    v3.4 (ملف PDF): العنوان العريض يتأكد إذا فوقه مسافة أكبر بوضوح من المعتاد فوق أسطر النص،
    أو خطه أكبر. يرجع نسبة العناوين المؤكدة (None إذا ما فيه عناوين عريضة).
    المسافة وحدها لا تصنع عنواناً (بداية كل فقرة فوقها مسافة)، هي تأكيد فقط.
    """
    bold = [c for c in candidates if c.family == "bold"]
    if not bold:
        return None
    heading_lines = {c.line_index for c in bold}
    body_gaps = sorted(l.gap_ratio for l in lines
                       if l.gap_ratio is not None and l.gap_ratio > 0 and l.index not in heading_lines)
    if not body_gaps:
        return None
    usual = body_gaps[len(body_gaps) // 2]
    by_index = {l.index: l for l in lines}
    confirmed = 0
    for c in bold:
        line = by_index[c.line_index]
        # 0.3 × حجم الخط: أقل مسافة تُعتبر فراغاً فعلياً (العقود المتلاصقة المسافة المعتادة فيها صغيرة جداً)
        gap_ok = line.gap_ratio is not None and line.gap_ratio >= max(0.3, HEADING_GAP_FACTOR * usual)
        if gap_ok or is_large(line):
            confirmed += 1
            c.score += 1.0
            c.reasons.append("layout confirms heading (space above / larger font)")
    return confirmed / len(bold)


# ============================================================
# 10. SCORE INDIVIDUAL CANDIDATES
# ============================================================

def score_candidate(candidate: HeadingCandidate) -> None:
    quality = heading_text_quality(candidate.title)
    candidate.score += quality
    if quality >= 0.85:
        candidate.reasons.append("heading-like length")
    if candidate.bold:
        candidate.score += 0.6
        candidate.reasons.append("bold formatting")
    if candidate.title:
        if sentence_like(candidate.title):
            if candidate.source_type.startswith("named_"):
                candidate.score -= 0.3
            else:
                candidate.score -= 1.4
            candidate.reasons.append("sentence-like text penalty")
    if candidate.level > 1:
        candidate.score -= (0.25 * (candidate.level - 1))


# ============================================================
# 11. SEQUENCE ANALYSIS
# ============================================================

def sequence_consistency(candidates: list[HeadingCandidate]) -> float:
    values = []
    for candidate in candidates:
        root = numeric_root(candidate.number)
        if root is not None:
            values.append(root)
    if len(values) < 2:
        return 0.0
    good = 0.0
    total = 0
    for a, b in zip(values, values[1:]):
        total += 1
        if b == a + 1:
            good += 1.0
        elif b > a and b - a <= 2:
            good += 0.5
        elif b > a:
            good += 0.15
    return good / total if total else 0.0


# ============================================================
# 12. FAMILY GROUPING
# ============================================================

def group_candidates(candidates: list[HeadingCandidate]):
    groups = defaultdict(list)
    for candidate in candidates:
        key = (candidate.family, candidate.level)
        groups[key].append(candidate)
    return groups


# ============================================================
# 13. DOCUMENT STRUCTURE SCORING
# ============================================================

def group_structure_score(candidates: list[HeadingCandidate], total_lines: int) -> tuple[float, dict]:
    count = len(candidates)
    if count < MIN_MAIN_HEADINGS:
        return (-999.0, {})
    sequence = sequence_consistency(candidates)
    avg_candidate_score = sum(c.score for c in candidates) / count
    positions = [c.line_index for c in candidates]
    gaps = [b - a for a, b in zip(positions, positions[1:])]
    median_gap = median(gaps) if gaps else 0

    # IMPORTANT: Density is kept ONLY for diagnostics. It does not reduce the score.
    density = count / max(total_lines, 1)

    score = 0.0
    score += avg_candidate_score * 1.4          # Candidate quality
    score += sequence * 3.0                     # Sequential consistency
    score += min(math.log2(count + 1), 4.0)     # Repeated pattern bonus
    # Some spacing between headings is useful evidence, but absence is NOT treated as an error.
    if median_gap >= 2:
        score += 0.5
    if median_gap >= 4:
        score += 0.5

    metrics = {
        "count": count,
        "sequence_consistency": round(sequence, 4),
        "average_candidate_score": round(avg_candidate_score, 4),
        "median_line_gap": median_gap,
        "density": round(density, 4),          # Diagnostic only
        "density_role": "diagnostic_only",
        "structure_score": round(score, 4),
    }
    return (score, metrics)


# ============================================================
# 14. SELECT MAIN STRUCTURE
# ============================================================

NAMED_FAMILIES = {"article", "clause", "section", "chapter", "part"}


def drop_cross_reference_headings(structure: dict, lines: list[LineInfo]) -> int:
    """
    v3.7: "... ما لم يتم الاتفاق على غير ذلك في" ثم سطر "البند الحادي عشر." = إشارة لبند، مو عنوان.
    يُحذف العنوان الصريح إذا: ما له عنوان نصي، والسطر قبله ما ينتهي بنهاية جملة،
    ورقمه خارج التسلسل أو يتكرر في عنوان بعده.
    """
    selected = structure.get("candidates") or []
    if structure.get("family") not in NAMED_FAMILIES or len(selected) < 3:
        return 0
    by_index = {l.index: k for k, l in enumerate(lines)}
    keep, removed = [], 0
    for n, c in enumerate(selected):
        title_empty = not re.sub(r"[\W_]+", "", c.title)
        k = by_index.get(c.line_index)
        prev = lines[k - 1].text.strip() if k else ""
        prev_open = bool(prev) and not re.search(r"[.:؛!؟?)\]»]$", prev)
        prev_num = numeric_root(keep[-1].number) if keep else None
        this = numeric_root(c.number)
        later = [numeric_root(x.number) for x in selected[n + 1:]]
        out_of_seq = prev_num is not None and this is not None and this != prev_num + 1
        if title_empty and prev_open and this is not None and (out_of_seq or this in later):
            removed += 1
            continue
        keep.append(c)
    structure["candidates"] = keep
    return removed


def add_styled_unnumbered_headings(structure: dict, candidates: list[HeadingCandidate],
                                   lines: list[LineInfo]) -> int:
    """
    v3.7 (ملف PDF): في عقد عناوينه صريحة ومميزة بحجم الخط، السطر العريض القصير اللي بنفس حجم
    العناوين وبعد أول بند ينحسب بنداً حتى لو بلا رقم ("الاختصاص والنسخ" بعد "المادة السابعة").
    """
    selected = structure.get("candidates") or []
    if structure.get("family") not in NAMED_FAMILIES or not selected:
        return 0
    by_index = {l.index: l for l in lines}
    sizes = [by_index[c.line_index].size_ratio for c in selected
             if by_index.get(c.line_index) is not None and by_index[c.line_index].size_ratio]
    if len(sizes) < 3:
        return 0
    head_size = median(sizes)
    if head_size < LARGE_FONT_RATIO:
        return 0
    first = min(c.line_index for c in selected)
    taken = {c.line_index for c in selected}
    added = []
    for c in candidates:
        line = by_index.get(c.line_index)
        if (c.family == "bold" and c.line_index > first and c.line_index not in taken and line is not None
                and line.size_ratio and abs(line.size_ratio - head_size) <= 0.05):
            added.append(c)
    if added:
        structure["candidates"] = sorted(selected + added, key=lambda c: c.line_index)
    return len(added)


def select_main_structure(candidates: list[HeadingCandidate], lines: list[LineInfo]) -> dict:
    if not candidates:
        return {"mode": "unknown", "family": None, "level": None, "candidates": [], "metrics": {}}

    for candidate in candidates:
        score_candidate(candidate)

    groups = group_candidates(candidates)
    ranked = []
    for key, group in groups.items():
        score, metrics = group_structure_score(group, len(lines))
        ranked.append((score, key, group, metrics))
    ranked.sort(key=lambda item: item[0], reverse=True)

    # v3.2: العناوين العريضة بلا ترقيم احتياط فقط: تُستخدم إذا ما فيه أي ترقيم صالح في العقد
    numbered = [item for item in ranked if item[1][0] not in ("bold", "plain") and item[0] > -999.0]
    if numbered:
        ranked = numbered

    if not ranked:
        return {"mode": "unknown", "family": None, "level": None, "candidates": [], "metrics": {}}

    (best_score, key, group, metrics) = ranked[0]
    family, level = key

    # Explicit named structures such as المادة / Article / Section are preferred
    # when their score is reasonably close to the best ambiguous structure.
    explicit = [item for item in ranked
                if item[1][0] in {"article", "clause", "section", "chapter", "part"}]
    if explicit:
        explicit_best = explicit[0]
        if explicit_best[0] >= best_score - 1.5:
            (best_score, key, group, metrics) = explicit_best
            family, level = key

    mode = ("named" if family in {"article", "clause", "section", "chapter", "part"} else family)

    return {
        "mode": mode,
        "family": family,
        "level": level,
        "candidates": group,
        "metrics": metrics,
        "raw_structure_score": round(best_score, 4),
    }


# ============================================================
# 15. TITLE / BODY DECISION
# ============================================================

def split_heading_content(candidate: HeadingCandidate) -> tuple[str, list[str]]:
    title = candidate.title.strip()
    if not title:
        return ("", [])
    # v3.5: العنوان الصريح ونصه في سطر واحد ("المادة 1 - نطاق الخدمة: يلتزم الطرف الثاني ...")
    # → العنوان قبل أول ":" والباقي نص البند، حتى لو السطر لا يشبه الجملة (ينقطع قبل نهايتها)
    if candidate.source_type in {"named_numeric", "named_ordinal", "named_roman", "ordinal_only"}:
        head, sep, rest = title.partition(":")
        if sep and rest.strip() and len(head.strip()) <= BOLD_HEADING_MAX_LEN and not sentence_like(head):
            return (head.strip(), [rest.strip()])
    # For plain numeric/hierarchical headings, detected text is treated as title.
    if candidate.source_type in {"numbered", "hierarchical", "ordinal_only", "bold_heading", "plain_heading"}:
        # v3.4: "ثالثا: التزامات الطرف الأول: يلتزم الطرف الأول ..." (عنوان ونص في سطر واحد، شائع
        # في النص الملصوق) → العنوان قبل أول ":" والباقي نص البند
        if candidate.source_type == "ordinal_only" and (len(title) > BOLD_HEADING_MAX_LEN or sentence_like(title)):
            head, sep, rest = title.partition(":")
            if sep and rest.strip() and len(head.strip()) <= BOLD_HEADING_MAX_LEN:
                return (head.strip(), [rest.strip()])
        return (title, [])
    # Explicit named heading:
    #   المادة الأولى: نطاق العمل      => title
    #   المادة الأولى: يلتزم الطرف...  => body
    # v3.6: عنوان قصير بنقطة في آخره ("المادة الرابعة: التزامات الطرف الثاني." من OCR) يبقى عنواناً:
    # النقطة وحدها لا تجعل ثلاث كلمات جملة
    stripped = title.rstrip(" .").strip()
    if title.endswith(".") and stripped and len(stripped.split()) <= 5 and not sentence_like(stripped):
        return (stripped, [])
    if len(title) <= SHORT_HEADING_LEN and not sentence_like(title):
        return (title, [])
    # v3.2: "البند العاشر: الخلافات والنزاعات: (التحكيم أو ...)" → العنوان قبل أول ":" والباقي نص
    head, sep, rest = title.partition(":")
    if sep and rest.strip() and len(head.strip()) <= BOLD_HEADING_MAX_LEN and not sentence_like(head):
        return (head.strip(), [rest.strip()])
    return ("", [title])


# ============================================================
# 15b. PREAMBLE + SIGNATURES (v3.2)
# ============================================================

SIGNATURE_LINE_RE = re.compile(
    r"^(توقيع|التوقيع|الطرف الأول|الطرف الثاني|الاسم|الإسم|التاريخ|الختم|الصفة|أ\s*\.|شركة\s*:|الشركة\s*:|المؤسسة\s*:|الأستاذ\s*:"
    r"|وصلى الله|[._\-–—\s|:]+$)")


URL_LINE_RE = re.compile(r"https?://|www\.|\b[\w-]+\.(?:sa|com|net|org)\b", re.IGNORECASE)


def _fix_initial_party_headings(lines: list[LineInfo], structure: dict) -> None:
    """Keep party introductions in the preamble when ordinal numbering restarts."""
    selected = structure.get("candidates", [])
    if structure.get("family") != "ordinal" or len(selected) < 3:
        return
    for i in range(1, len(selected)):
        if selected[i].number != "1" or selected[i - 1].number == "1":
            continue
        prefix = " ".join(line.text for line in lines
                          if selected[0].line_index <= line.index < selected[i].line_index)
        if re.search(r"يشار\s+(?:إليه|إليها|اليها)", prefix) and "التمهيد" in prefix:
            structure["candidates"] = selected[i:]
            return


def _detach_final_signature_lines(lines: list[LineInfo]) -> tuple[list[LineInfo], list[str]]:
    """Identify signature blocks at the end of a contract."""
    if not lines:
        return lines, []
    tail_start = max(0, len(lines) - 12)
    for i in range(tail_start, len(lines)):
        tail = [line.text for line in lines[i:]]
        if (re.search(r"الطرف\s+(?:الأول|الثاني)", lines[i].text)
                and sum(bool(re.search(r"التوقيع|توقيع", t)) for t in tail) >= 1
                and sum(bool(re.search(r"الطرف|الاسم|االسم|الشركة|التوقيع|التاريخ|توقيع", t)) for t in tail) >= 3
                and all(re.search(r"الطرف|الاسم|االسم|الشركة|المؤسسة|التوقيع|التاريخ|توقيع|^[.\s:]+$", t) for t in tail)):
            return lines[:i], tail
    return lines, []


def collect_preamble(lines: list[LineInfo], structure: dict) -> list[LineInfo]:
    """النص قبل أول بند: عنوان العقد، التاريخ، الأطراف، التمهيد غير المرقّم."""
    selected = structure["candidates"]
    if not selected:
        return []
    first = min(candidate.line_index for candidate in selected)
    return [line for line in lines if line.index < first]


SIGNATURE_SECTION_RE = re.compile(r"^(التوقيع|التواقيع|التوقيعات|توقيع الطرفين)\s*:?$")


def split_signatures(clauses: list[dict]) -> list[str]:
    """
    أسطر التواقيع في آخر العقد ("الطرف الأول / الاسم: ... / التوقيع: ...") تنفصل عن آخر بند.
    تُقطع فقط إذا كانت كل الأسطر من نقطة القطع لآخر العقد أسطر توقيع، وفيها "توقيع" أو "الطرف".
    """
    if not clauses:
        return []
    body = clauses[-1]["text"].split("\n")
    cut = len(body)
    # v3.5: سطر رابط موقع/منصة في آخر العقد ("تم إنشاء هذا النموذج عبر منصة وثّق - watheeq.sa")
    while cut > 0 and URL_LINE_RE.search(body[cut - 1]):
        cut -= 1
    while cut > 0 and (SIGNATURE_LINE_RE.match(body[cut - 1].strip())
                       # v3.7: سطر اسم بعد التعبئة، فوقه سطر توقيع ("الاسم:" ثم "خالد عبدالله الشهري")
                       or (cut >= 2 and _is_name_line(body[cut - 1])
                           and SIGNATURE_LINE_RE.match(body[cut - 2].strip()))):
        cut -= 1
    # v3.7: قسم التواقيع يبدأ بسطر "التوقيع" لحاله وبعده أسطر قصيرة ("تم التوقيع عليها نيابة عن ...")
    for j in range(max(0, len(body) - 10), cut):
        if SIGNATURE_SECTION_RE.match(body[j].strip()) and all(len(x.split()) <= 20 for x in body[j + 1:]):
            cut = j
            break
    block = body[cut:]
    if not block or not any(re.search(r"توقيع|الطرف", line) for line in block):
        return []
    clauses[-1]["text"] = "\n".join(body[:cut]).strip()
    return block


# ============================================================
# 15c. SUBCLAUSES — مستوى واحد تحت البند الرئيسي (v3.3)
# ============================================================
#
# "ثانياً: التزامات الطرف الثاني" → C003.1 ... C003.6 كل نقطة بند فرعي مستقل،
# ويبقى معه عنوان البند الرئيسي والجملة التمهيدية ("يلتزم الطرف الأول بما يلي:")
# لأن النقطة كثيراً ما تكتمل بها. المستوى الثاني (أ. ب. ت.) يبقى داخل نص النقطة.

# رقم في أول السطر، أو داخل السطر بعد نهاية جملة ("... المناسب. 2. اعتماد ...")
NUMERIC_MARKER_RE = re.compile(
    r"(?:^|(?<=[.؛:]\s))"
    r"\(?([0-9٠-٩]{1,2})\s*[.)\-–]\s*(?![0-9٠-٩])",
    re.MULTILINE,
)
# نقاط التعداد: • ▪ ● ◦ ■ ورموز Wingdings اللي يطلعها Word في منطقة الاستخدام الخاص
BULLET_MARKER_RE = re.compile(r"[•▪●◦■]\s*")
MIN_SUBCLAUSES = 2


def _numeric_markers(text: str) -> list[tuple[int, int, str]]:
    """
    الأرقام اللي فعلاً ترقيم: 1 ثم 2 ثم 3 بالتسلسل. أي رقم آخر ("31 بعد استلام"،
    "خلال 15 يوماً") يُتجاهل. رجوع الترقيم لـ 1 مسموح فقط في أول السطر (قائمة جديدة).
    """
    found, expected = [], 1
    for m in NUMERIC_MARKER_RE.finditer(text):
        n = int(normalize_digits(m.group(1)))
        at_line_start = m.start() == 0 or text[m.start() - 1] == "\n"
        if n == expected or (n == 1 and at_line_start and found):
            found.append((m.start(), m.end(), str(n)))
            expected = n + 1
    return found


def _bullet_markers(text: str) -> list[tuple[int, int, str]]:
    return [(m.start(), m.end(), "•") for m in BULLET_MARKER_RE.finditer(text)]


def split_subclauses(clause: dict) -> None:
    """يضيف للبند: intro (النص قبل أول نقطة) و subclauses (النقاط) إذا فيه نقطتان أو أكثر."""
    clause["intro"] = ""
    clause["subclauses"] = []
    text = clause.get("text", "")
    if not text:
        return

    numeric, bullets = _numeric_markers(text), _bullet_markers(text)
    options = [m for m in (numeric, bullets) if len(m) >= MIN_SUBCLAUSES]
    if not options:
        return
    # نوع الترقيم اللي يبدأ أول هو المستوى الأول، والنوع الثاني يبقى داخل النقاط
    # (مثل نقاط • تحت "2. تدفع الأتعاب ... وفقاً للآتي:")
    markers = min(options, key=lambda m: m[0][0])

    clause["intro"] = text[:markers[0][0]].strip()
    for k, (start, end, number) in enumerate(markers):
        stop = markers[k + 1][0] if k + 1 < len(markers) else len(text)
        body = text[end:stop].strip()
        title = ""
        # "1. تعديل العقد:" ثم فقرة → النقطة لها عنوان. الجملة التمهيدية الطويلة
        # ("تدفع الأتعاب ... وفقاً للآتي:") ليست عنواناً فتبقى في النص
        first, _, rest = body.partition("\n")
        if rest.strip() and first.rstrip().endswith(":") and len(first.split()) <= 5:
            title, body = first.strip().rstrip(":").strip(), rest.strip()
        clause["subclauses"].append({
            "clause_id": f"{clause['clause_id']}.{k + 1}",
            "parent_id": clause["clause_id"],
            "parent_title": clause.get("title", ""),
            "number": number,
            "title": title,
            "text": body,
            "location": location_of(lines_in_range(clause, start, stop)),     # v3.4
        })


# ============================================================
# 16. SEGMENT DOCUMENT
# ============================================================

def segment_clauses(lines: list[LineInfo], structure: dict) -> list[dict]:
    selected = structure["candidates"]
    if not selected:
        return []
    candidate_map = {candidate.line_index: candidate for candidate in selected}
    clauses = []
    current = None
    started = False
    for line in lines:
        candidate = candidate_map.get(line.index)
        if candidate:
            if current:
                finish_clause_text(current)
                clauses.append(current)
            (title, initial_body) = split_heading_content(candidate)
            current = {
                "clause_id": f"C{len(clauses) + 1:03d}",
                "number": candidate.number,
                "title": title,
                "section_type": candidate.family,
                "heading_source": candidate.source_type,
                # v3.4: (النص، السطر) لكل قطعة، لربط البند والنقاط بمكانها في الملف
                "_pieces": [(b, line) for b in initial_body] + ([] if initial_body else [("", line)]),
            }
            started = True
            continue
        if not started:
            continue
        if current:
            current["_pieces"].append((line.text, line))
    if current:
        finish_clause_text(current)
        clauses.append(current)
    return clauses


def finish_clause_text(clause: dict) -> None:
    """نص البند من قطعه، ومدى كل سطر داخل النص (_spans) لتحديد مكان أي جزء منه."""
    pieces = [(t, l) for t, l in clause["_pieces"] if t] or clause["_pieces"][:1]
    heading_line = clause["_pieces"][0][1] if clause["_pieces"] else None
    spans, offset = [], 0
    for text, line in pieces:
        spans.append((offset, offset + len(text), line))
        offset += len(text) + 1
    clause["text"] = "\n".join(t for t, _ in pieces).strip()
    clause["_spans"] = spans
    clause["_heading_line"] = heading_line
    del clause["_pieces"]


def location_of(lines: list[LineInfo]) -> dict:
    """مكان مجموعة أسطر: الصفحات وأرقام الأسطر في ملف الاستخراج، أو أرقام الأسطر في النص الملصوق."""
    lines = [l for l in lines if l is not None]
    if not lines:
        return {}
    if any(l.row_id for l in lines):
        return {"pages": sorted({l.page for l in lines if l.page is not None}),
                "rows": list(dict.fromkeys(l.row_id for l in lines if l.row_id))}
    location = {"lines": sorted({l.index + 1 for l in lines})}
    pages = sorted({l.page for l in lines if l.page is not None})
    if pages:                                    # v3.5: علامات الصفحات في النص
        location = {"pages": pages, **location}
    return location


def lines_in_range(clause: dict, start: int, stop: int) -> list[LineInfo]:
    return [line for a, b, line in clause.get("_spans", []) if a < stop and b > start]


# ============================================================
# 17. VALIDATION + CONFIDENCE
# ============================================================

def validate_result(lines: list[LineInfo], clauses: list[dict], structure: dict) -> ValidationResult:
    warnings = []
    if not clauses:
        return ValidationResult(confidence=0.0, needs_review=True,
                                warnings=["No reliable clause structure was detected."], metrics={})

    clause_count = len(clauses)
    empty_clauses = sum(1 for clause in clauses if not clause["text"].strip())
    body_lengths = [len(clause["text"]) for clause in clauses]
    average_length = sum(body_lengths) / len(body_lengths) if body_lengths else 0.0
    sequence = sequence_consistency(structure["candidates"])
    candidate_scores = [candidate.score for candidate in structure["candidates"]]
    average_heading_score = (sum(candidate_scores) / len(candidate_scores)
                             if candidate_scores else 0.0)
    # Diagnostic metric ONLY. It does not affect confidence.
    heading_density = clause_count / max(len(lines), 1)

    # CONFIDENCE MODEL: heuristic score representing structural evidence strength.
    # It is NOT a statistical probability.
    mode = structure.get("mode")
    if mode == "named":
        confidence = 0.62      # المادة / Article / Section / Clause ...
    elif mode == "ordinal":
        confidence = 0.46      # أولاً / ثانياً ...
    elif mode == "numbered":
        confidence = 0.40      # 1. / 2. / 3.
    elif mode == "hierarchical":
        confidence = 0.38      # 1.1 / 1.2 ...
    elif mode == "bold":
        # v3.2: عناوين عريضة بلا ترقيم (دليل أضعف من الترقيم)
        # v3.4: إذا شكل الصفحة أكّد أغلبها (مسافة فوقها / خط أكبر) صارت بقوة الترقيم الصريح
        confirmed = structure.get("layout_confirmed_ratio")
        confidence = 0.60 if confirmed is not None and confirmed >= 0.8 else 0.45
    elif mode == "plain":
        confidence = 0.35      # v3.4: نص ملصوق بعناوين بلا ترقيم ولا تنسيق: يحتاج مراجعة دائماً
    else:
        confidence = 0.20

    # Sequence evidence
    confidence += min(sequence, 1.0) * 0.18
    # Heading quality evidence
    heading_quality = min(average_heading_score / 7.0, 1.0)
    confidence += heading_quality * 0.12
    # Repetition evidence
    if clause_count >= 3:
        confidence += 0.04
    if clause_count >= 5:
        confidence += 0.02

    # PENALTIES
    empty_ratio = empty_clauses / clause_count
    if empty_ratio > 0.50:
        confidence -= 0.15
        warnings.append("More than half of the detected clauses contain no body text.")
    elif empty_ratio > 0.30:
        confidence -= 0.08
        warnings.append("Several detected clauses contain no body text.")

    # Short body penalty (not for explicit named structures)
    if average_length < MIN_AVERAGE_CLAUSE_CHARS and mode != "named":
        confidence -= 0.08
        warnings.append("Clause bodies are unusually short for an unlabelled structure; "
                        "numbered list items may have been interpreted as clauses.")

    # Weak sequence
    if sequence < 0.45 and clause_count >= 3 and mode not in ("bold", "plain"):     # العناوين بلا أرقام أصلاً
        confidence -= 0.10
        warnings.append("Clause numbering has weak sequential consistency.")

    confidence = max(0.0, min(confidence, 1.0))
    needs_review = confidence < MIN_ACCEPTABLE_CONFIDENCE
    if needs_review:
        warnings.append("Structure confidence is below the automatic-acceptance threshold.")

    metrics = {
        "clause_count": clause_count,
        "empty_clause_count": empty_clauses,
        "empty_clause_ratio": round(empty_ratio, 4),
        "average_clause_chars": round(average_length, 2),
        "sequence_consistency": round(sequence, 4),
        "average_heading_score": round(average_heading_score, 4),
        "heading_density": round(heading_density, 4),       # Diagnostic only
        "heading_density_role": "diagnostic_only",
    }
    return ValidationResult(confidence=round(confidence, 4), needs_review=needs_review,
                            warnings=warnings, metrics=metrics)


# ============================================================
# 18. ENCODING QUALITY
# ============================================================

READABLE_RE = re.compile(
    r"[؀-ۿ"
    r"A-Za-z0-9"
    r"\s"
    r".,:;!?؟"
    r"()\[\]{}"
    r"/\\"
    r"\-_+=%]"
)


def readability_score(text: str) -> float:
    sample = text[:10000]
    if not sample:
        return 0.0
    readable = sum(1 for char in sample if READABLE_RE.match(char))
    return readable / len(sample)


def decode_bytes(file_bytes: bytes) -> tuple[str, str]:
    # charset_normalizer
    try:
        from charset_normalizer import from_bytes
        result = from_bytes(file_bytes)
        best = result.best()
        if best is not None:
            decoded = str(best)
            score = readability_score(decoded)
            if score >= 0.85:
                return (decoded, best.encoding or "charset_normalizer")
    except ImportError:
        pass
    except Exception:
        if DEBUG:
            traceback.print_exc()

    # Fallback encodings
    candidates = []
    for encoding in ENCODINGS:
        try:
            decoded = file_bytes.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
        score = readability_score(decoded)
        candidates.append((score, encoding, decoded))
    if not candidates:
        raise ValueError("Unable to decode text file.")
    candidates.sort(key=lambda x: x[0], reverse=True)
    (score, encoding, decoded) = candidates[0]
    if score < 0.80:
        print("⚠️ Encoding quality warning: " f"{encoding} readability=" f"{score:.0%}")
    return (decoded, encoding)


# ============================================================
# 19. CORE ENGINE
# ============================================================

def analyze_contract(text: str, source_file: str = "", input_type: str = "text") -> dict:
    """
    نص ملصوق من المستخدم (أو ملف نص): التقسيم من النص وحده.
    v3.5: input_type="ocr" لنص من OCR (مثل Azure): نفس التقسيم، مع تنبيه لتأكيد الأرقام والتواريخ.
    """
    result = _analyze(read_lines(text), source_file, input_type=input_type)
    if input_type == "ocr":
        result["validation"]["warnings"].append(
            "Text comes from OCR: numbers and dates may be misread (e.g. 00 read as 10); "
            "confirm them against the original document.")
    return result


def analyze_extraction(extraction: dict, source_file: str = "") -> dict:
    """
    v3.4: عقد مرفوع كـ PDF: المدخل ملف JSON من كود الاستخراج، فيُستخدم شكل الصفحة
    (المسافة فوق السطر، حجم الخط، العريض، الجداول) ويحمل كل بند صفحته وأسطره.
    """
    result = _analyze(read_lines_from_extraction(extraction), source_file or extraction.get("file", ""),
                      input_type="pdf")
    bad_pages = [p["page"] for p in extraction.get("pages", []) if p.get("status") != "ok"]
    if bad_pages:
        result["validation"]["warnings"].append(
            f"Pages {bad_pages} need OCR according to the extraction step; their text may be unreliable.")
        result["structure"]["needs_review"] = True
    return result


def _analyze(lines: list[LineInfo], source_file: str, input_type: str) -> dict:
    # v3.7: ترويسات الصفحات و"يتبع" ومربعات التواقيع أسفل الصفحات مو من نص البنود
    lines, furniture_removed = drop_page_furniture(lines)
    lines, page_signature_lines = drop_page_signature_blocks(lines)
    # v3.2: بعض العقود نصها كله عريض، فالعريض فيها لا يميّز العنوان عن النص
    bold_ratio = sum(line.bold for line in lines) / max(len(lines), 1)
    bold_is_evidence = bold_ratio <= BOLD_DISTINCTIVE_MAX_RATIO
    if not bold_is_evidence:
        for line in lines:
            line.bold = False
    lines, final_signatures = _detach_final_signature_lines(lines)
    candidates = generate_candidates(lines, input_type)
    confirmed = confirm_with_layout(candidates, lines) if input_type == "pdf" else None
    structure = select_main_structure(candidates, lines)
    cross_refs = drop_cross_reference_headings(structure, lines)                         # v3.7
    styled = add_styled_unnumbered_headings(structure, candidates, lines) if input_type == "pdf" else 0
    structure["layout_confirmed_ratio"] = confirmed if structure.get("family") == "bold" else None
    _fix_initial_party_headings(lines, structure)
    clauses = segment_clauses(lines, structure)
    signatures = split_signatures(clauses) + final_signatures
    validation = validate_result(lines, clauses, structure)
    if not bold_is_evidence:
        validation.warnings.append(
            f"Most lines are bold ({bold_ratio:.0%}); bold formatting was ignored as heading evidence.")
    validation.metrics["bold_line_ratio"] = round(bold_ratio, 4)
    # v3.7: كل تعديل تلقائي ينكتب في التنبيهات عشان ينراجع
    if furniture_removed:
        validation.warnings.append(f"Removed {furniture_removed} page header/footer lines (repeated headers, 'يتبع', 'صفحة N من M').")
    if page_signature_lines:
        validation.warnings.append(f"Removed {page_signature_lines} signature-box lines from the bottom of pages.")
    if cross_refs:
        validation.warnings.append(f"Ignored {cross_refs} clause cross-reference(s) that wrapped onto a new line.")
    if styled:
        validation.warnings.append(f"Added {styled} unnumbered heading(s) styled like the numbered headings.")
    if structure["layout_confirmed_ratio"] is not None:
        validation.metrics["layout_confirmed_heading_ratio"] = round(structure["layout_confirmed_ratio"], 4)
    # v3.3: النقاط تحت كل بند رئيسي (الديباجة لا تُقسم)
    for clause in clauses:
        split_subclauses(clause)
    # v3.4: مكان كل بند، ثم حذف البيانات الداخلية
    for clause in clauses:
        text_len = len(clause["text"])
        used = [clause["_heading_line"]] + [l for a, _, l in clause["_spans"] if a < text_len]
        clause["location"] = location_of(used)
        del clause["_spans"], clause["_heading_line"]
    # الديباجة تُضاف بعد التحقق حتى لا تؤثر على مقاييس البنود
    preamble = collect_preamble(lines, structure)
    if preamble:
        clauses.insert(0, {
            "clause_id": "C000",
            "number": "0",
            "title": "الديباجة",
            "section_type": "preamble",
            "heading_source": "text_before_first_heading",
            "text": "\n".join(line.text for line in preamble).strip(),
            "location": location_of(preamble),
        })

    public_structure = {
        "mode": structure.get("mode"),
        "family": structure.get("family"),
        "level": structure.get("level"),
        "confidence": validation.confidence,
        "confidence_type": "heuristic_structural_score",
        "needs_review": validation.needs_review,
        "structure_score": structure.get("raw_structure_score"),
        "metrics": structure.get("metrics", {}),
    }
    return {
        "engine": "Bayyinah Contract Structure Engine",
        "version": VERSION,
        "source_file": source_file,
        "input_type": input_type,                      # v3.4: "pdf" أو "text"
        "layout_features_used": input_type == "pdf",
        "structure": public_structure,
        "validation": {"warnings": validation.warnings, "metrics": validation.metrics},
        "clause_count": len([c for c in clauses if c["section_type"] != "preamble"]),
        "subclause_count": sum(len(c.get("subclauses", [])) for c in clauses),
        "clauses": clauses,
        "signatures": signatures,
    }


# ============================================================
# 20. PROCESS FILE
# ============================================================

def process_file(file_name: str, file_bytes: bytes) -> Optional[str]:
    if not file_name.lower().endswith(".txt"):
        print(f"Skipped {file_name}: " "not a TXT file.")
        return None
    try:
        text, encoding = decode_bytes(file_bytes)
        result = analyze_contract(text, source_file=file_name)
        result["detected_encoding"] = encoding
        output_name = f"{Path(file_name).stem}" "_clauses.json"
        Path(output_name).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

        structure = result["structure"]
        print()
        print("=" * 75)
        print("FILE:", file_name)
        print("ENCODING:", encoding)
        print("MODE:", structure["mode"])
        print("FAMILY:", structure["family"])
        print("LEVEL:", structure["level"])
        print("CONFIDENCE:", f"{structure['confidence']:.0%}")
        print("NEEDS REVIEW:", structure["needs_review"])
        print("CLAUSES:", result["clause_count"])
        print("=" * 75)
        for clause in result["clauses"]:
            title = clause["title"] or "[بدون عنوان]"
            print(f"{clause['clause_id']} | " f"{clause['number']} | " f"{title}")
        if result["validation"]["warnings"]:
            print()
            print("WARNINGS:")
            for warning in result["validation"]["warnings"]:
                print(" -", warning)
        print("=" * 75)
        return output_name
    except Exception:
        print(f"ERROR processing " f"{file_name}:")
        traceback.print_exc()
        return None


# ============================================================
# 21. COLAB DETECTION
# ============================================================

def running_in_colab() -> bool:
    try:
        import google.colab  # noqa: F401
        return True
    except ImportError:
        return False


# ============================================================
# 22. COLAB MODE
# ============================================================

def run_colab() -> None:
    from google.colab import files
    print("ارفع ملفات العقود بصيغة TXT")
    uploaded = files.upload()
    for (file_name, file_bytes) in uploaded.items():
        output = process_file(file_name, file_bytes)
        if output:
            files.download(output)


# ============================================================
# 23. CLI MODE
# ============================================================

def run_cli(paths: list[str]) -> None:
    if not paths:
        print("Usage:")
        print("python contract_splitter.py " "contract1.txt " "[contract2.txt ...]")
        print()
        print("Internal tests:")
        print("python contract_splitter.py --test")
        sys.exit(1)
    for path_string in paths:
        path = Path(path_string)
        if not path.exists():
            print(f"Skipped {path}: " "file does not exist.")
            continue
        process_file(path.name, path.read_bytes())


# ============================================================
# 24. INTERNAL SMOKE TESTS
# ============================================================

def run_smoke_tests() -> None:
    tests = {
        "arabic_named": """
عقد تقديم خدمات

المادة الأولى: نطاق العمل
يلتزم المستقل بتنفيذ الخدمات المتفق عليها.

المادة الثانية: المقابل المالي
يدفع العميل المبلغ المتفق عليه.

المادة الثالثة: مدة العقد
تبدأ مدة العقد من تاريخ التوقيع.
""",
        "english_named": """
FREELANCE AGREEMENT

Article 1: Scope of Work
The Freelancer will provide design services.

Article 2: Payment
The Client will pay the agreed fees.

Article 3: Termination
Either party may terminate this agreement.
""",
        "plain_numbered": """
SERVICE AGREEMENT

1. Definitions
The following definitions apply.

2. Services
The contractor will provide the services.

3. Payment
Payment shall be made within thirty days.

4. Termination
Either party may terminate this agreement.
""",
        "internal_numeric_list": """
المادة الأولى: نطاق العمل
يشمل نطاق العمل ما يلي:
1. التصميم
2. التطوير
3. الاختبار

المادة الثانية: المقابل المالي
يتم دفع المقابل وفق الاتفاق.

المادة الثالثة: المدة
مدة العقد سنة واحدة.
""",
        "hierarchical": """
1. SERVICES
General service provisions.

1.1 Design Services
Design work details.

1.2 Development Services
Development work details.

2. PAYMENT
Payment provisions.

2.1 Fees
Fee details.

2.2 Due Date
Payment timing.

3. TERMINATION
Termination provisions.
""",
        "short_named_contract": """
المادة الأولى: التعريفات
تعريفات العقد.

المادة الثانية: المدة
سنة واحدة.

المادة الثالثة: الأتعاب
5000 ريال.
""",
    }
    print()
    print("RUNNING BAYYINAH SMOKE TESTS")
    print("=" * 75)
    for name, text in tests.items():
        result = analyze_contract(text, source_file=name)
        structure = result["structure"]
        print(name, "→", structure["mode"], structure["family"],
              "| clauses:", result["clause_count"],
              "| confidence:", f"{structure['confidence']:.0%}",
              "| review:", structure["needs_review"])
    print("=" * 75)


# ============================================================
# 25. MAIN
# ============================================================

def main() -> None:
    if running_in_colab():
        run_colab()
    else:
        if len(sys.argv) > 1 and sys.argv[1] == "--test":
            run_smoke_tests()
            return
        run_cli(sys.argv[1:])


if __name__ == "__main__":
    main()
