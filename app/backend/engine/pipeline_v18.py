"""
pipeline.py — المرحلة الأولى: استخراج مباشر لنصوص العقود العربية من PDF بالإحداثيات.

ما يسويه:
  1. يقرأ كل حرف من طبقة النص (PyMuPDF rawdict) مع مكانه وخطه وحجمه.
  2. يصلح أخطاء العربي على مستوى الحرف:
       - رسومات مربوطة بحرف غلط في جدول ToUnicode (أشهرها التطويل ← "ث" أو "�")،
         بمقارنة رقم كل رسمة بجدول الخط المضمّن نفسه
       - الرسومات المدموجة (لا، لم، الله، "ريال"...) اللي ينعكس ترتيب حروفها عند الاستخراج
       - التشكيل اللي يطلع قبل حرفه
       - الألف الساقطة في "الا..." (يُكتشف من الفراغ اللي تتركه في السطر)
  3. يرتب قطع السطر (عربي / إنجليزي وأرقام / علامات) حسب مكانها الفعلي من اليمين لليسار،
     والإنجليزي والأرقام والإيميلات تبقى كما هي.
  4. يستخرج الجداول: حدود الخلايا من find_tables، والنص من نفس المعالجة أعلاه.
  5. يفحص جودة كل صفحة: سليمة أو تحتاج OCR (الـ OCR غير مفعّل حالياً).
  6. يحفظ خصائص تساعد في تقسيم البنود لاحقاً: المحاذاة، الإزاحة، المسافة قبل السطر،
     نسبة حجم الخط، العريض، الترويسات والتذييلات المتكررة، أرقام الصفحات.

المخرجات (بجانب ملف الـ PDF أو في --out):
  <name>.json         كل البيانات
  <name>_text.txt     النص بترتيب القراءة للمراجعة السريعة
  <name>_clean.txt    نفس النص بعد التنظيف للنماذج (بلا تشكيل، ألفات موحّدة، أرقام غربية)
  <name>_review.pdf   نسخة مرسوم عليها مربعات ملونة للمراجعة المرئية

التشغيل:
  pip install pymupdf
  python pipeline.py contract.pdf
"""

import argparse
import io
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import pymupdf

try:                                      # اختياري: لمطابقة الرسومات مع الخطوط الأصلية
    import logging
    from fontTools.ttLib import TTFont
    logging.getLogger("fontTools").setLevel(logging.ERROR)   # تحذيرات شكلية من ملفات الخطوط
except ImportError:
    TTFont = None

try:                                      # اختياري: قائمة كلمات عربية لدمج الكلمات المقسومة
    from wordfreq import zipf_frequency
except ImportError:
    zipf_frequency = None

# ============================== الإعدادات ==============================

OCR_ENABLED = False            # مرحلة الـ OCR موجودة لكن غير مفعّلة
EXTRACT_TABLES = True
INCLUDE_SPANS = True           # حفظ أجزاء السطر (مفيد: "المادة (1):" عريض ثم نص عادي)
MAKE_REVIEW_PDF = True
REPAIR_MISSING_ALEF = True     # إرجاع الألف الساقطة في "الا..." عند وجود فراغ بعرضها
FIX_GLYPH_MAPPING = True       # تصحيح الرسومات المربوطة بحرف غلط من جدول الخط المضمّن
KASHIDA_MAX_WIDTH = 0.12       # رسمة بلا حرف (�) أضيق من كذا (× حجم الخط) = تطويل
USE_REFERENCE_FONTS = True     # استرجاع حروف الرسومات المجهولة من الخط الأصلي (يحتاج fonttools)
_HERE = Path(globals().get("__file__", "pipeline.py")).resolve().parent
REFERENCE_FONT_DIRS = [        # أماكن البحث عن الخطوط الأصلية (في Colab: ضعها في reference_fonts/)
    _HERE / "reference_fonts", Path.cwd() / "reference_fonts",
    Path("C:/Windows/Fonts"), Path.home() / "AppData/Local/Microsoft/Windows/Fonts",
    Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), Path.home() / ".fonts",
    Path("/Library/Fonts"), Path("/System/Library/Fonts"),
]

MIN_CHARS_PER_PAGE = 30        # أقل من كذا = الصفحة غالباً ممسوحة
MAX_BAD_CHAR_RATIO = 0.10      # نسبة الحروف التالفة (خطوط بدون Unicode)
MAX_UNMAPPED_LETTER_RATIO = 0.01  # حروف بلا Unicode بعد حذف التطويل: 1% كافية لتخريب الكلمات
MAX_RARE_MARK_RATIO = 0.01     # تشكيل نادر (ٓ ٖ ٗ ٘...) لا يظهر في نصوص العقود: وجوده = حروف مربوطة غلط
MAX_TATWEEL_RATIO = 0.20       # تطويل مربوط في الملف نفسه أكثر من كذا من الحروف = حروف مربوطة بالتطويل
IMAGE_COVERAGE_WARN = 0.60     # صورة تغطي أغلب الصفحة
HEADER_ZONE = 0.10             # أعلى 10% من الصفحة
FOOTER_ZONE = 0.10             # أسفل 10% من الصفحة
REPEAT_RATIO = 0.5             # سطر يتكرر في نصف الصفحات أو أكثر = ترويسة/تذييل
ROW_MERGE_GAP = 3.0            # أقصى فراغ أفقي لدمج جزأين في سطر واحد (× حجم الخط)
REAL_SPACE_RATIO = 0.05        # إذا الملف فيه مسافات حقيقية بهالنسبة، نطفي المسافات المصطنعة
MERGE_SPLIT_WORDS = True       # دمج الكلمات اللي انقسمت بمسافة غلط ("شر اء" ← "شراء")، يحتاج wordfreq

# تنظيف النص للنماذج (يُحفظ في <name>_clean.txt وحقل text_clean؛ النص الأصلي لا يتغيّر)
CLEAN_REMOVE_DIACRITICS = True  # حذف التشكيل والتنوين: "وفقاً" ← "وفقا"
CLEAN_NORMALIZE_ALEF = True     # أ إ آ ٱ ← ا
CLEAN_NORMALIZE_YA = False      # ى ← ي (يُفقد الفرق بين "على" و"علي"، لذلك مطفأ)
CLEAN_NORMALIZE_TA = False      # ة ← ه (يُفقد الفرق بين "مدة" و"مده"، لذلك مطفأ)
CLEAN_WESTERN_DIGITS = True     # ٠١٢٣ ← 0123 (تسهّل قراءة المبالغ والتواريخ)

# ============================== أنماط الحروف ==============================


def _cls(*ranges):
    return "".join(f"{chr(a)}-{chr(b)}" if a != b else re.escape(chr(a)) for a, b in ranges)


ARABIC = _cls((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF))
ARABIC_RE = re.compile(f"[{ARABIC}]")
ARABIC_LETTERS_RE = re.compile(f"[{_cls((0x0621, 0x064A), (0x0671, 0x06D3))}]+")
PRES_FORMS_RE = re.compile(f"[{_cls((0xFB50, 0xFDFF), (0xFE70, 0xFEFF))}]")
LATIN_RE = re.compile(r"[A-Za-z]")
BAD_RE = re.compile(f"[{_cls((0xFFFD, 0xFFFD), (0xE000, 0xF8FF), (0x00, 0x08), (0x0B, 0x0C), (0x0E, 0x1F))}]")
DIGITS_RE = re.compile(f"[0-9{_cls((0x0660, 0x0669), (0x06F0, 0x06F9))}]+")
PAGE_NUM_RE = re.compile(r"^\W*(?:صفحة|الصفحة|page)?\s*#\s*(?:(?:من|/|of)\s*#)?\W*$", re.IGNORECASE)

MARKS = {chr(c) for c in range(0x064B, 0x0653)} | {chr(0x0670)}      # التشكيل
LAM = "ل"
LAM_PARTNERS = set("اأإآى")                   # ا أ إ آ ى
ALEF = "ا"
TATWEEL = "ـ"
SHADDA = "ّ"
ARABIC_PUNCT = set("،؛؟٪٫٬٭۔")
POS_TOL = 0.6                  # تسامح مقارنة الإحداثيات (نقطة)

# حروف عربية أصلية (بدون التطويل والتشكيل) — أجزاء الرسومات المدموجة تكون منها
LETTER_RE = re.compile(f"[{_cls((0x0621, 0x063F), (0x0641, 0x064A), (0x0671, 0x06D3))}]")
LETTER_VARIANTS = {"ی": "ي", "ى": "ي", "ې": "ي", "ک": "ك", "ە": "ه", "ھ": "ه", "ة": "ه"}   # تتشارك رسمة أحياناً
# علامات قرآنية/لغات أخرى: لا تظهر في العقود. همزة فوق/تحت المفككة تتركب قبل العدّ (NFC)
RARE_MARKS_RE = re.compile(f"[{_cls((0x0653, 0x065F), (0x0610, 0x061A), (0x06D6, 0x06ED))}]")
MARK_RE = re.compile(f"[{_cls((0x064B, 0x0652), (0x0670, 0x0670))}]")
UNMAPPED_RE = re.compile(f"[{_cls((0xFFFD, 0xFFFD), (0xE000, 0xF8FF))}]")
FONT_CMAP_RANGES = ((0x0600, 0x06FF), (0x0750, 0x077F), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF))

# نسب تقريبية للحروف القليلة في النص العربي (%): حرف يتكرر أضعاف نسبته = غالباً رسمة مربوطة غلط
RARE_LETTER_FREQ = {"ث": 0.6, "ظ": 0.3, "ذ": 1.0, "ض": 0.8, "غ": 0.5, "خ": 1.2, "ص": 1.3,
                    "ط": 1.1, "ز": 0.7, "ش": 1.3, "ژ": 0.0, "پ": 0.0, "چ": 0.0, "ڤ": 0.0}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)   # أشكال العرض (ﻻ ﺑ) ← حروف عادية
    text = text.replace("ـ", "")             # التطويل
    text = re.sub(r"[ \t ]+", " ", text).strip()
    # (تعديل الزميلة) PyMuPDF يلخبط "لاً" إذا التنوين مرسوم على خط أعلى فيطلع "االً" في آخر الكلمة
    text = re.sub(r"(?<=[ء-ي])االً(?=$|[\s،؛؟.!:\)\]\}])", "لًا", text)
    # (تعديل الزميلة) ألف مكررة في آخر الكلمة العربية
    text = re.sub(r"(?<=[\u0621-\u064A])اا(?=$|[\s،؛؟.!:)\]}])", "ا", text)
    return text


def char_class(c: str) -> str:
    """R = عربي، L = إنجليزي أو أرقام، N = مسافة وعلامات."""
    if c in ARABIC_PUNCT:                  # ، ؛ ؟ ٪ ٫ ٬ ۔ علامات وليست حروفاً: مكانها يحدده موضعها
        return "N"
    if c in MARKS or ARABIC_RE.match(c):
        return "N" if DIGITS_RE.match(c) else "R"
    if c.isalnum():
        return "L"
    return "N"


def is_bold(span) -> bool:
    font = span["font"].lower()
    return bool(span["flags"] & 16) or any(k in font for k in ("bold", "black", "heavy"))


def is_rtl(text: str) -> bool:
    return len(ARABIC_RE.findall(text)) >= len(LATIN_RE.findall(text))


def percentile(values, p):
    if not values:
        return 0.0
    values = sorted(values)
    return values[min(len(values) - 1, int(round(p * (len(values) - 1))))]


def r1(bbox):
    return [round(v, 1) for v in bbox]


class Ch:
    """حرف واحد مع مكانه وخصائص خطه."""
    __slots__ = ("c", "x0", "y0", "x1", "y1", "size", "font", "bold", "color", "repaired", "lig",
                 "joins_next", "joins_prev", "inked")

    def __init__(self, c, bbox, size, font, bold, color, repaired=False):
        self.c = c
        self.x0, self.y0, self.x1, self.y1 = bbox
        self.size, self.font, self.bold, self.color = size, font, bold, color
        self.repaired = repaired
        self.lig = None            # حروف رسمته المدموجة الإضافية حسب الملف (None = غير معروف)
        self.joins_next = self.joins_prev = None   # شكل الحرف: متصل بما بعده/قبله (None = غير معروف)
        self.inked = None          # للمسافة: رسمتها ترسم شيئاً (إذن ليست مسافة حقيقية)

    @property
    def zw(self):                  # حرف بلا عرض = جزء إضافي من شكل مدموج أو تشكيل
        return self.x1 - self.x0 < 0.01


# ============================== المرحلة 1: الحروف والإصلاحات ==============================

def text_flags(inhibit_spaces):
    flags = pymupdf.TEXT_PRESERVE_WHITESPACE | pymupdf.TEXT_MEDIABOX_CLIP
    return flags | pymupdf.TEXT_INHIBIT_SPACES if inhibit_spaces else flags


def document_has_real_spaces(doc):
    """إذا الملف فيه مسافات حقيقية نطفي المسافات المصطنعة، عشان تبان فراغات الحروف الساقطة."""
    spaces = chars = 0
    for page in doc:
        for block in page.get_text("rawdict", flags=text_flags(True))["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    for c in span["chars"]:
                        spaces += c["c"] == " "
                        chars += 1
    return chars > 0 and spaces / chars >= REAL_SPACE_RATIO


def _font_base_name(name):
    """"AAAAAF+SegoeUI" ← "SegoeUI" (بادئة الخط المجزّأ)."""
    return re.sub(r"^[A-Z]{6}\+", "", name)


def _font_key(name):
    """اسم موحّد للمطابقة: "Arial,Bold" و "Arial-BoldMT" ← "arialbold"."""
    key = re.sub(r"[^a-z0-9]", "", _font_base_name(name).lower())
    return re.sub(r"(mt|ps)$", "", key)


def _presentation_kind(cp):
    """نوع شكل العرض العربي (FExx/FBxx): init | medi | fina | isol (أو None)."""
    try:
        name = unicodedata.name(chr(cp))
    except ValueError:
        return None
    for word, kind in (("INITIAL FORM", "init"), ("MEDIAL FORM", "medi"), ("FINAL FORM", "fina"),
                       ("ISOLATED FORM", "isol")):
        if word in name:
            return kind
    return None


def _joining_sides(kinds):
    """
    من كل الأشكال اللي تُستخدم لها رسمة واحدة: هل تثبت اتصالها بما بعدها/قبلها؟
    لا نحكم إلا إذا كل استخداماتها متصلة من تلك الجهة (رسمة مشتركة بين الأولي والنهائي لا تثبت شيئاً).
    """
    if not kinds or "isol" in kinds:
        return set()
    sides = set()
    if kinds <= {"init", "medi"}:
        sides.add("next")
    if kinds <= {"medi", "fina"}:
        sides.add("prev")
    return sides


def _outline_key(tt, glyph_name):
    """بصمة شكل الرسمة (النقاط + العرض): رسمتان بنفس البصمة من نفس الخط = نفس الحرف."""
    glyf = tt["glyf"]
    g = glyf[glyph_name]
    if not g.numberOfContours:
        return None                          # رسمة فاضية (مسافة): لا تثبت شيئاً
    coords, ends, _ = g.getCoordinates(glyf)
    return hash((tuple(tuple(p) for p in coords), tuple(ends), tt["hmtx"][glyph_name][0]))


class ReferenceFonts:
    """
    الخطوط الأصلية على الجهاز (أو في مجلد reference_fonts/ بجانب الكود).
    النسخة المضمّنة في PDF كثيراً ما تُحذف منها جداول الأشكال السياقية (GSUB)، فرسمة مثل "إ" بعد
    اللام أو "ص" في وسط الكلمة لا نعرف حرفها من الملف. الخط الأصلي يعرفها، ونطابق الرسمة بشكلها
    (بصمة نقاطها) لا برقمها، فلا نصدّقه إلا إذا كانت الرسمة نفسها حرفياً.
    """

    def __init__(self, dirs):
        self.dirs = [Path(d) for d in dirs]
        self._index = None                   # الاسم الموحّد ← (مسار الملف، رقم الخط داخل ttc)
        self._fonts = {}                     # الاسم الموحّد ← {بصمة الشكل: {النص}} أو None

    def _build_index(self):
        self._index = {}
        for d in self.dirs:
            if not d.is_dir():
                continue
            for path in d.rglob("*"):
                if path.suffix.lower() not in (".ttf", ".otf", ".ttc"):
                    continue
                count = 1
                if path.suffix.lower() == ".ttc":
                    try:
                        from fontTools.ttLib import TTCollection
                        count = len(TTCollection(str(path), lazy=True).fonts)
                    except Exception:
                        continue
                for n in range(count):
                    try:
                        names = TTFont(str(path), fontNumber=n, lazy=True)["name"]
                    except Exception:
                        continue
                    for rec_id in (6, 4):        # الاسم البرمجي ثم الاسم الكامل
                        rec = names.getName(rec_id, 3, 1) or names.getName(rec_id, 1, 0)
                        if rec:
                            self._index.setdefault(_font_key(str(rec)), (path, n))

    def _table(self, name):
        key = _font_key(name)
        if key in self._fonts:
            return self._fonts[key]
        if self._index is None:
            self._build_index()
        found, table = self._index.get(key), None
        if found:
            try:
                table = self._load(*found)
            except Exception:                # خط تالف أو بصيغة غير مدعومة (CFF)
                table = None
        self._fonts[key] = table
        return table

    def glyph_texts(self, name):
        """بصمة الشكل ← الحروف اللي ترسمها، للخط الأصلي بهذا الاسم (None إذا غير موجود)."""
        table = self._table(name)
        return table["texts"] if table else None

    def glyph_forms(self, name):
        """{"next": بصمات الأشكال المتصلة بما بعدها، "prev": المتصلة بما قبلها} أو None."""
        table = self._table(name)
        return table["forms"] if table else None

    @staticmethod
    def _load(path, number):
        tt = TTFont(str(path), fontNumber=number)
        if "glyf" not in tt:
            return None
        # 1) الرسومات الأساسية من جدول الخط، 2) أشكالها السياقية عبر GSUB، 3) الرسومات المدموجة
        glyph_text = {}
        for cp, g in tt.getBestCmap().items():
            if any(a <= cp <= b for a, b in FONT_CMAP_RANGES):
                text = unicodedata.normalize("NFKC", chr(cp)).strip()
                if text:
                    glyph_text.setdefault(g, set()).add(text)
        single, ligatures = {}, []
        if "GSUB" in tt:
            for lookup in tt["GSUB"].table.LookupList.Lookup:
                for st in lookup.SubTable:
                    if st.LookupType == 7:
                        st = st.ExtSubTable
                    if st.LookupType == 1:
                        for a, b in st.mapping.items():
                            single.setdefault(a, set()).add(b)
                    elif st.LookupType == 3:
                        for a, bs in st.alternates.items():
                            single.setdefault(a, set()).update(bs)
                    elif st.LookupType == 4:
                        for first, ligs in st.ligatures.items():
                            ligatures += [([first] + list(lg.Component), lg.LigGlyph) for lg in ligs]
        queue = list(glyph_text)
        while queue:
            g = queue.pop()
            for h in single.get(g, ()):
                before = len(glyph_text.setdefault(h, set()))
                glyph_text[h] |= glyph_text[g]
                if len(glyph_text[h]) != before:
                    queue.append(h)
        for comps, out in ligatures:
            if out not in glyph_text and all(len(glyph_text.get(c, ())) == 1 for c in comps):
                glyph_text[out] = {"".join(next(iter(glyph_text[c])) for c in comps)}
        by_outline = {}
        for g, texts in glyph_text.items():
            try:
                key = _outline_key(tt, g)
            except Exception:
                continue
            if key is not None:
                by_outline.setdefault(key, set()).update(texts)

        # شكل الحرف (أولي/وسطي/نهائي/منفصل) لكل رسمة: من أشكال العرض في جدول الخط ومن ميزات GSUB.
        # المقارنة بالشكل (البصمة)، فرسمتان بنفس الشكل تُجمع أنواعهما معاً
        kinds_by_glyph = {}
        for cp, g in tt.getBestCmap().items():
            if 0x0600 <= cp <= 0x06FF:
                kinds_by_glyph.setdefault(g, set()).add("isol")
            elif 0xFB50 <= cp <= 0xFEFF and _presentation_kind(cp):
                kinds_by_glyph.setdefault(g, set()).add(_presentation_kind(cp))
        if "GSUB" in tt:
            table = tt["GSUB"].table
            for rec in table.FeatureList.FeatureRecord:
                if rec.FeatureTag not in ("init", "medi", "fina", "isol"):
                    continue
                for i in rec.Feature.LookupListIndex:
                    for st in table.LookupList.Lookup[i].SubTable:
                        if st.LookupType == 7:
                            st = st.ExtSubTable
                        if st.LookupType == 1:
                            for g in st.mapping.values():
                                kinds_by_glyph.setdefault(g, set()).add(rec.FeatureTag)
        kinds_by_key = {}
        for g, kinds in kinds_by_glyph.items():
            try:
                key = _outline_key(tt, g)
            except Exception:
                continue
            if key is not None:
                kinds_by_key.setdefault(key, set()).update(kinds)
        forms = {"next": set(), "prev": set()}
        for key, kinds in kinds_by_key.items():
            for side in _joining_sides(kinds):
                forms[side].add(key)
        return {"texts": by_outline, "forms": forms}


REFERENCE_FONTS = ReferenceFonts(REFERENCE_FONT_DIRS) if (USE_REFERENCE_FONTS and TTFont) else None


class GlyphFixer:
    """
    يصحح الحروف اللي جدول ToUnicode في الملف يربطها بحرف غلط.
    الحالة الأشهر: Word يمدّ كلمات النص المحاذى بالتطويل (ـ)، وبعض الملفات تربط رسمة التطويل
    بحرف آخر ("الطثرف") أو بلا حرف ("بع�ون"). الخط المضمّن نفسه يعرف حقيقة كل رسمة، فنقارن
    رقم الرسمة (من get_texttrace) بجدول الخط الداخلي. أي تعارض آخر (حرف ← حرف) يُعدّ فقط ولا يُغيَّر.
    """

    def __init__(self, doc):
        self.doc = doc
        self._maps = {}                     # (اسم الخط، مراجعه) ← {رقم الرسمة: {الحروف}} أو None
        self._embedded = {}                 # مرجع الخط ← TTFont للنسخة المضمّنة
        self._ref_cache = {}                # (مراجع الخط، رقم الرسمة) ← حروف من الخط الأصلي
        self.missing_reference = set()      # خطوط احتجناها وما لقينا أصلها

    def _xrefs(self, page, name):
        return tuple(sorted(f[0] for f in page.get_fonts(full=True) if _font_base_name(f[3]) == name))

    def _embedded_tt(self, xref):
        if xref not in self._embedded:
            try:
                buf = self.doc.extract_font(xref)[3]
                self._embedded[xref] = TTFont(io.BytesIO(buf)) if buf else None
            except Exception:
                self._embedded[xref] = None
        return self._embedded[xref]

    def _embedded_key(self, page, name, gid):
        """بصمة شكل الرسمة في النسخة المضمّنة (None = فاضية أو غير مقروءة)."""
        for xref in self._xrefs(page, name):
            tt = self._embedded_tt(xref)
            if tt is None or "glyf" not in tt or gid >= len(tt.getGlyphOrder()):
                continue
            try:
                key = _outline_key(tt, tt.getGlyphOrder()[gid])
            except Exception:
                continue
            if key is not None:
                return key
        return None

    def has_ink(self, page, name, gid):
        """الرسمة ترسم شيئاً فعلاً (مسافة حقيقية لا ترسم). None = لا نعرف."""
        if TTFont is None or gid <= 0:
            return None
        if (name, gid, "ink") not in self._ref_cache:
            xrefs = self._xrefs(page, name)
            readable = any(self._embedded_tt(x) is not None and "glyf" in self._embedded_tt(x) for x in xrefs)
            self._ref_cache[(name, gid, "ink")] = (self._embedded_key(page, name, gid) is not None) if readable else None
        return self._ref_cache[(name, gid, "ink")]

    def glyph_form(self, page, name, gid):
        """
        (يتصل بما بعده، يتصل بما قبله) لرسمة حرف، من أشكال العرض في الخط المضمّن أو من
        ميزات init/medi/fina في الخط الأصلي. (None, None) = لا نعرف.
        """
        cache_key = (name, gid, "form")
        if cache_key in self._ref_cache:
            return self._ref_cache[cache_key]
        xrefs = self._xrefs(page, name)
        sides = set()
        if (name, xrefs, "pres") not in self._maps:     # أشكال العرض المربوطة في جدول الخط المضمّن
            kinds = {}
            for font in filter(None, map(self._read_font, xrefs)):
                for cp in list(range(0x0600, 0x0700)) + list(range(0xFB50, 0xFDFF)) + list(range(0xFE70, 0xFEFF)):
                    g = font.has_glyph(cp)
                    kind = "isol" if cp < 0xFB50 else _presentation_kind(cp)
                    if g and kind:
                        kinds.setdefault(g, set()).add(kind)
            self._maps[(name, xrefs, "pres")] = {g: _joining_sides(k) for g, k in kinds.items()
                                                 if _joining_sides(k)}
        sides |= self._maps[(name, xrefs, "pres")].get(gid, set())
        if not sides and REFERENCE_FONTS is not None and TTFont is not None:
            key = self._embedded_key(page, name, gid)
            forms = REFERENCE_FONTS.glyph_forms(name) if key is not None else None
            if forms:
                sides = {side for side, keys in forms.items() if key in keys}
        known = bool(sides) or bool(self._maps[(name, xrefs, "pres")]) or \
            (REFERENCE_FONTS is not None and REFERENCE_FONTS.glyph_forms(name) is not None)
        result = ("next" in sides, "prev" in sides) if known else (None, None)
        self._ref_cache[cache_key] = result
        return result

    def reference_truth(self, page, name, gid, needed=False):
        """
        حروف الرسمة حسب الخط الأصلي، بشرط تطابق شكلها حرفياً مع الرسمة المضمّنة.
        needed: الرسمة مربوطة بمسافة أو بلا حرف، فغياب الخط الأصلي يستحق تنبيهاً.
        """
        if REFERENCE_FONTS is None or TTFont is None:
            return None
        xrefs = self._xrefs(page, name)
        if (xrefs, gid) in self._ref_cache:
            return self._ref_cache[(xrefs, gid)]
        keys = []
        for xref in xrefs:
            tt = self._embedded_tt(xref)
            if tt is None or "glyf" not in tt or gid >= len(tt.getGlyphOrder()):
                continue
            try:
                key = _outline_key(tt, tt.getGlyphOrder()[gid])
            except Exception:
                continue
            if key is not None:
                keys.append(key)
        truth = None
        if keys:                             # رسمة فعلية (مو مسافة فاضية)
            table = REFERENCE_FONTS.glyph_texts(name)
            if table is None:
                if needed:
                    self.missing_reference.add(_font_base_name(name))
            else:
                truth = next((table[k] for k in keys if k in table), None)
        self._ref_cache[(xrefs, gid)] = truth
        return truth

    def _read_font(self, xref):
        try:
            buf = self.doc.extract_font(xref)[3]
            return pymupdf.Font(fontbuffer=buf) if buf else None
        except Exception:                   # خط غير مضمّن أو تالف
            return None

    def font_map(self, page, name):
        # نفس الاسم قد يكون نسخاً مجزّأة مختلفة في كل صفحة، فالمفتاح يشمل مراجعها في الملف
        xrefs = tuple(sorted(f[0] for f in page.get_fonts(full=True) if _font_base_name(f[3]) == name))
        if (name, xrefs) in self._maps:
            return self._maps[(name, xrefs)]
        fonts = [f for f in map(self._read_font, xrefs) if f]
        glyph_map = None
        # أكثر من نسخة مجزّأة لنفس الخط: أرقام الرسومات ثابتة فقط إذا نفس عدد الرسومات
        if fonts and len({f.glyph_count for f in fonts}) == 1:
            glyph_map = {}
            for font in fonts:
                for a, b in FONT_CMAP_RANGES:
                    for cp in range(a, b + 1):
                        gid = font.has_glyph(cp)
                        if gid:
                            glyph_map.setdefault(gid, set()).add(unicodedata.normalize("NFKC", chr(cp)))
        self._maps[(name, xrefs)] = glyph_map
        return glyph_map

    def for_page(self, page):
        return PageGlyphs(self, page)


class PageGlyphs:
    def __init__(self, fixer, page):
        self.fixer, self.page = fixer, page
        self.stats = Counter()
        # (x, y) مقرّبة ← [[الأصل, الحرف, رقم الرسمة, الخط, حروف الرسمة المدموجة الإضافية]]
        self.grid = {}
        for span in page.get_texttrace():
            lead = None
            for u, gid, origin, _ in span["chars"]:
                c = unicodedata.normalize("NFKC", chr(u))
                if gid == -1 and lead is not None:     # بقية حروف رسمة مدموجة، بترتيبها الصحيح
                    lead[4].append(c)
                    continue
                lead = [origin, c, gid, span["font"], []]
                self.grid.setdefault((round(origin[0]), round(origin[1])), []).append(lead)

    def _entry(self, c, origin):
        n = unicodedata.normalize("NFKC", c)
        ox, oy = origin
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for e in self.grid.get((round(ox) + dx, round(oy) + dy), ()):
                    o, u = e[0], e[1]
                    if abs(o[0] - ox) < 0.3 and abs(o[1] - oy) < 0.3 and (u == n or n in u):
                        return e
        return None

    def _find(self, c, origin):
        e = self._entry(c, origin)
        return (e[2], e[3]) if e else None

    def form(self, c, origin):
        """(يتصل بما بعده، يتصل بما قبله) لحرف في الصفحة."""
        found = self._find(c, origin)
        if found is None or found[0] <= 0:
            return None, None
        return self.fixer.glyph_form(self.page, found[1], found[0])

    def space_has_ink(self, origin):
        """مسافة حسب الملف لكن رسمتها ترسم شيئاً (وصلة بين حرفين مثلاً)."""
        found = self._find(" ", origin)
        if found is None or found[0] <= 0:
            return None
        return self.fixer.has_ink(self.page, found[1], found[0])

    def ligature_parts(self, c, origin):
        """
        الحروف الإضافية اللي ترسمها نفس رسمة هذا الحرف ([] = رسمة عادية، None = غير معروف).
        الملف يعلّمها بطريقتين: أجزاء برقم رسمة -1 بعد الرسمة، أو رسمة مربوطة بعدة حروف ("شر").
        """
        e = self._entry(c, origin)
        if e is None:
            return None
        n = unicodedata.normalize("NFKC", c)
        extra = list(e[1][len(n):]) if e[1].startswith(n) else []
        return extra + list(e[4])

    def _truth(self, c, origin, needed=False):
        """
        الحروف اللي ترسمها هذه الرسمة فعلاً (None = غير معروف): من جدول الخط المضمّن،
        وإذا ما فيه (أشكال سياقية) من الخط الأصلي بمطابقة الشكل.
        """
        found = self._find(c, origin)
        if found is None or found[0] <= 0:
            return None
        glyph_map = self.fixer.font_map(self.page, found[1])
        truth = glyph_map.get(found[0]) if glyph_map else None
        if not truth:
            truth = self.fixer.reference_truth(self.page, found[1], found[0], needed)
        return truth

    @staticmethod
    def _single(truth, pattern):
        """الحرف الوحيد في truth المطابق للنمط (مع اعتبار الحروف المتشابهة واحداً)، وإلا None."""
        items = [t for t in truth if len(t) == 1 and pattern.match(t)]
        if not items or len(items) != len(truth) or len({LETTER_VARIANTS.get(t, t) for t in items}) != 1:
            return None
        return sorted(items)[0]

    def fix(self, c, origin, width, size):
        """يرجع الحرف الصحيح (التطويل ينحذف لاحقاً في normalize). last_recovered: استُرجع من مسافة/مجهول."""
        self.last_recovered = False
        if UNMAPPED_RE.match(c) or c == " ":
            truth = self._truth(c, origin, needed=True)
            if truth and TATWEEL in truth:
                self.stats["kashida_removed"] += 1
                return TATWEEL
            # رسمة حرف أو تشكيل رُبطت بمسافة أو بلا حرف ("المواف ق"، "ال علانية"، "طرف ا")
            real = truth and (self._single(truth, LETTER_RE) or self._single(truth, MARK_RE))
            if real:
                self.stats["glyph_recovered"] += 1
                self.last_recovered = True
                return real
            # بدون تأكيد من الخط: التطويل رسمة ضيقة جداً، أما الحرف الحقيقي (حتى ب الأولية) أعرض
            if c != " " and not truth and width < KASHIDA_MAX_WIDTH * max(size, 1.0):
                self.stats["kashida_removed"] += 1
                return TATWEEL
            return c
        if not LETTER_RE.match(c):
            return c
        truth = self._truth(c, origin)
        if not truth:
            return c
        n = unicodedata.normalize("NFKC", c)
        if n in truth or any(t.startswith(n) for t in truth):
            return c
        if TATWEEL in truth:
            self.stats["kashida_removed"] += 1
            return TATWEEL
        # حرف ← حرف: نصدّق الخط فقط إذا الرسمة لحرف واحد محدد وليست من الحروف المتشابهة
        # اللي تتشارك رسمة وحدة (ي/ی/ى، ك/ک، ه/ە)
        bases = {LETTER_VARIANTS.get(t, t) for t in truth if len(t) == 1 and LETTER_RE.match(t)}
        if len(bases) == 1 and len(truth) == len([t for t in truth if LETTER_RE.match(t)]):
            fixed = next(t for t in truth if LETTER_VARIANTS.get(t, t) in bases)
            if LETTER_VARIANTS.get(fixed, fixed) != LETTER_VARIANTS.get(n, n):
                self.stats["glyph_remapped"] += 1
                return fixed
            return c
        self.stats["glyph_conflicts"] += 1
        return c


def drop_impossible_spaces(chars, stats):
    """
    يحذف مسافة بين حرفين عربيين إذا الملف نفسه يثبت أنها ليست فاصلاً بين كلمتين:
      - رسمتها ترسم شيئاً (وصلة أو حرف مربوط بمسافة) — المسافة الحقيقية لا ترسم؛
      - الحرف قبلها مرسوم بشكله المتصل بما بعده (أولي/وسطي)، أو الحرف بعدها بشكله المتصل
        بما قبله (نهائي/وسطي): الخط لا يختار هذي الأشكال إلا إذا الحرفان متلاصقان في النص.
    بعد الحروف غير المتصلة (ا د ذ ر ز و) لا يوجد دليل، فتبقى المسافة كما في الملف.
    """
    letters = [c for c in chars if LETTER_RE.match(c.c) and not c.zw]
    keep = []
    for ch in chars:
        if ch.c == " " and ch.x1 > ch.x0:
            # جارا المسافة من مكانهما في الصفحة (ترتيب PyMuPDF قد يكون مخلوطاً): الحرف اللي يبدأ عند
            # حافتها اليمنى أو يغطيها (السابق في النص) والحرف اللي ينتهي عند حافتها اليسرى (اللاحق)
            right = [c for c in letters if c.x1 > ch.x1 + POS_TOL and c.x0 <= ch.x1 + POS_TOL]
            left = [c for c in letters if c.x0 < ch.x0 - POS_TOL and c.x1 >= ch.x0 - POS_TOL]
            if right and left:
                before = min(right, key=lambda c: abs(c.x0 - ch.x1))
                after = min(left, key=lambda c: abs(c.x1 - ch.x0))
                if ch.inked or before.joins_next or after.joins_prev:
                    stats["impossible_space_removed"] += 1
                    continue
        keep.append(ch)
    chars[:] = keep


def extract_lines(page, inhibit_spaces, glyphs=None):
    data = page.get_text("rawdict", flags=text_flags(inhibit_spaces))
    lines, skipped_rotated, recovered_marks = [], 0, []
    for block_no, block in enumerate(data["blocks"]):
        if block.get("type") != 0:
            continue
        for line in block["lines"]:
            chars = []
            for s in line["spans"]:
                bold = is_bold(s)
                for c in s["chars"]:
                    text, width = c["c"], c["bbox"][2] - c["bbox"][0]
                    ch = Ch(text, c["bbox"], s["size"], s["font"], bold, s["color"])
                    if glyphs is not None:
                        ch.c = glyphs.fix(text, c["origin"], width, s["size"])
                        if width >= 0.01 and LETTER_RE.match(ch.c):
                            ch.lig = glyphs.ligature_parts(text, c["origin"])
                            ch.joins_next, ch.joins_prev = glyphs.form(text, c["origin"])
                        elif ch.c == " ":
                            ch.inked = glyphs.space_has_ink(c["origin"])
                        if glyphs.last_recovered and ch.c in MARKS:
                            recovered_marks.append(ch)
                    chars.append(ch)
            if glyphs is not None:
                drop_impossible_spaces(chars, glyphs.stats)
            # الحرف يحمل حركة واحدة (مع الشدة): حركة مسترجعة بجانبها حركة من الملف = مكررة، تُحذف
            for m in recovered_marks:
                hosts = [o for o in chars if LETTER_RE.match(o.c) and not o.zw
                         and o.x0 - POS_TOL <= m.x0 <= o.x1]           # الحرف اللي تقع عليه الحركة
                # حركة عند الحافة اليمنى للحرف تخص الحرف اللي قبله (بداية رسمته)، فالمدى نصف مفتوح
                spans = [(h.x0 - POS_TOL, h.x1 - POS_TOL) for h in hosts] or \
                        [(m.x0 - max(1.5, 0.15 * m.size), m.x0 + max(1.5, 0.15 * m.size))]
                near = [o for o in chars if o is not m and o.c in MARKS and o.c != SHADDA
                        and o not in recovered_marks and any(a <= o.x0 < b for a, b in spans)]
                if m.c != SHADDA and near:
                    chars.remove(m)
                    glyphs.stats["glyph_recovered"] -= 1
            recovered_marks.clear()
            # سطر كله مسافة: بعض الملفات تكتب المسافة بين الرقم والكلمة لحالها ("يوم 000 بتاريخ")،
            # فتنحفظ إذا لها عرض فعلي وتنضم لسطرها المرئي (الأسطر المرئية اللي كلها مسافات تنحذف لاحقاً)
            if not any(ch.c.strip() for ch in chars) and \
                    not any(ch.c == " " and ch.x1 - ch.x0 > 0.1 for ch in chars):
                continue
            if abs(line["dir"][1]) > 0.1:          # نص مائل أو عمودي (أختام، تواقيع)
                skipped_rotated += 1
                continue
            lines.append({
                "chars": chars,
                "raw": "".join(ch.c for ch in chars),
                "bbox": pymupdf.Rect(line["bbox"]),
                "block": block_no,
            })
    return lines, skipped_rotated


def missing_glyph_gap(gap, size):
    """فراغ بعرض ألف تقريباً = حرف ساقط (رسمه موجود في الصفحة لكن بدون نص)."""
    return 0.15 * size <= gap <= 0.7 * size


def fix_arabic_chars(chars, inhibit_spaces, right_edges=()):
    """
    يصلح ترتيب الحروف العربية داخل سطر PyMuPDF. PyMuPDF يعكس القطع العربية ليصير ترتيبها
    منطقياً، لكنه يعكس معها الأجزاء الإضافية للأشكال المدموجة والتشكيل (وكلها بلا عرض).
    right_edges: الحواف اليمنى لبقية أسطر الصفحة، لاكتشاف الألف الساقطة في أول السطر.
    """
    out, repairs = list(chars), 0
    done = set()                   # حروف رُتّبت في خطوة سابقة

    # 1) "لاً" : تنوين (بلا عرض) + ألف + لام (بلا عرض) ← لام + ألف + تنوين
    i = 0
    while i + 2 < len(out):
        a, b, c = out[i], out[i + 1], out[i + 2]
        if (a.zw and a.c in MARKS and not b.zw and b.c in LAM_PARTNERS
                and abs(b.x1 - a.x0) < POS_TOL and c.zw and c.c == LAM):
            out[i:i + 3] = [c, b, a]
            done.update((id(a), id(b), id(c)))
            i += 3
        else:
            i += 1

    # 2) الرسومات المدموجة (لا، لم، الله، "ريال"...): رسمة واحدة لعدة حروف؛ الحرف الأول يحمل عرضها
    #    والباقي بلا عرض عند حافتها اليمنى. PyMuPDF يطلّع الأجزاء أحياناً قبل حرفها (معكوسة) وأحياناً
    #    بعده، فنرجعها بعده بالترتيب الصحيح. نعتمد على الملف نفسه (get_texttrace يعلّم أجزاء الرسمة)،
    #    وبدون هالمعلومة نصلح لا/لأ/لإ/لى فقط لأن نمطها ثابت.
    def is_part(ch):
        return ch.zw and id(ch) not in done and bool(LETTER_RE.match(ch.c))

    def owns(lead, parts, before):
        if (lead is None or lead.zw or id(lead) in done or not LETTER_RE.match(lead.c)
                or abs(lead.x1 - parts[0].x0) >= POS_TOL):
            return False
        if lead.lig:                            # الملف يحدد حروف الرسمة
            return sorted(unicodedata.normalize("NFKC", p.c) for p in parts) == sorted(lead.lig)
        return before and lead.c == LAM and len(parts) == 1 and parts[0].c in LAM_PARTNERS

    def is_mark(ch):
        return ch.zw and id(ch) not in done and ch.c in MARKS

    i = 0
    while i < len(out):
        # مجموعة الأجزاء: حروف بلا عرض بنفس المكان، وقد يسبق كل حرف تشكيله
        j = i
        while j < len(out) and (is_part(out[j]) or is_mark(out[j])) and abs(out[j].x0 - out[i].x0) < POS_TOL:
            j += 1
        group = out[i:j]
        letters = [ch for ch in group if is_part(ch)]
        if not letters:
            i += 1
            continue
        nxt = out[j] if j < len(out) else None
        prev = out[i - 1] if i > 0 else None
        if owns(nxt, letters, before=True):
            lead, start, end = nxt, i, j + 1
        elif owns(prev, letters, before=False):
            lead, start, end = prev, i - 1, j
        else:
            i = j
            continue

        # كل تشكيل يتبع الحرف اللي بعده في المجموعة (التشكيل يطلع قبل حرفه)، والأخير يتبع الحرف الأول
        marks_of, pending = {id(lead): []}, []
        for ch in group:
            if ch in letters:
                marks_of[id(ch)] = pending
                pending = []
            else:
                pending.append(ch)
        marks_of[id(lead)] += pending
        if lead.lig:                            # ترتيب الحروف كما في الملف
            letters = sorted(letters, key=lambda p: lead.lig.index(unicodedata.normalize("NFKC", p.c)))
            for ch in group:                    # نلصقها بحافة الحرف اليسرى حتى لا تنفصل عنه
                ch.x0 = ch.x1 = lead.x0
        parts = [x for p in letters for x in [p] + marks_of[id(p)]]

        new = [lead] + marks_of[id(lead)] + parts
        # الألف الساقطة: "الا..." يطلع فيها فراغ بعرض ألف قبل الشكل المدموج بدون أي حرف
        # (إذا سبق الشكلَ تشكيلٌ فالفراغ قبله ليس دليلاً على ألف ساقطة)
        if lead.c == LAM and parts[0].c in LAM_PARTNERS and not (group[0].c in MARKS and start == i):
            before = out[start - 1] if start > 0 else None
            edge = None
            if before is not None and not before.zw:
                edge = before.x0
            elif before is None:
                # أول السطر: نقارن بحافة الأسطر المحاذية له (سطرين على الأقل بنفس الحافة)
                near = [e for e in right_edges if missing_glyph_gap(e - lead.x1, lead.size)]
                for e in near:
                    if sum(abs(e - o) < POS_TOL for o in near) >= 2:
                        edge = e
                        break
            if REPAIR_MISSING_ALEF and inhibit_spaces and edge is not None \
                    and missing_glyph_gap(edge - lead.x1, lead.size):
                new.insert(0, Ch(ALEF, (lead.x1, lead.y0, edge, lead.y1), lead.size, lead.font,
                                 lead.bold, lead.color, repaired=True))
                repairs += 1
        done.update(id(ch) for ch in new)
        out[start:end] = new
        i = start + len(new)

    # 3) حرف + تشكيل كلهم بلا عرض بنفس المكان: التشكيل يطلع أول ← الحرف ثم التشكيل
    i = 0
    while i < len(out):
        j = i
        while j + 1 < len(out) and out[i].zw and out[j + 1].zw and abs(out[j + 1].x0 - out[i].x0) < 0.01:
            j += 1
        if j > i:
            group = out[i:j + 1]
            out[i:j + 1] = [g for g in group if g.c not in MARKS] + [g for g in group if g.c in MARKS]
            # بدون إطفاء المسافات: PyMuPDF يحط مسافة مصطنعة مكان هالحرف
            if not inhibit_spaces and i > 0 and out[i - 1].c == " " and abs(out[i - 1].x0 - out[i].x0) < POS_TOL:
                del out[i - 1]
                j -= 1
        i = j + 1

    return out, repairs


# ============================== المرحلة 2: ترتيب القطع داخل السطر ==============================

def split_runs(chars):
    """
    يقسم سطر PyMuPDF إلى قطع متصلة في الصفحة: قطعة عربية (من اليمين لليسار)، قطعة إنجليزية
    أو أرقام (من اليسار لليمين)، والعلامات والمسافات على أطراف القطع تصير قطعاً مستقلة.
    """
    runs, cur, cur_dir = [], [], None
    solid = [ch for ch in chars if not ch.zw and ch.c.strip()]

    def blocked(a, b, *skip):
        """
        حرف آخر من السطر يقع أفقياً بين a و b (نصفه على الأقل داخل الفراغ): PyMuPDF أخرج الحروف
        بغير ترتيبها المرئي، فلا نصل ما بينهما. لا يُحسب: التداخل البسيط للحواف، والمسافات،
        والحروف بلا عرض (مكانها غير دقيق لأنها أجزاء من رسمة غيرها).
        """
        if b - a <= POS_TOL or any(s.zw for s in skip):
            return False
        for o in solid:
            if any(o is s for s in skip):
                continue
            overlap = min(o.x1, b) - max(o.x0, a)
            if overlap > 1.0 and overlap >= 0.5 * (o.x1 - o.x0):
                return True
        return False

    def flush():
        nonlocal cur, cur_dir
        if not cur:
            return
        strong = [k for k, ch in enumerate(cur) if char_class(ch.c) != "N"]
        if not strong:
            runs.extend([[ch] for ch in cur])
        else:
            a, b = strong[0], strong[-1]
            runs.extend([[ch] for ch in cur[:a]])
            runs.append(cur[a:b + 1])
            runs.extend([[ch] for ch in cur[b + 1:]])
        cur, cur_dir = [], None

    for ch in chars:
        cls = char_class(ch.c)
        if cur:
            last = cur[-1]
            max_gap = 1.2 * max(ch.size, 1.0)
            if cur_dir == "R" or (cur_dir is None and cls == "R"):
                contiguous = ch.x1 <= last.x0 + POS_TOL + (last.x1 - last.x0 if last.zw else 0) + 1.0 \
                    and last.x0 - ch.x1 <= max_gap and not blocked(ch.x1, last.x0, ch, last)
            elif cur_dir == "L" or (cur_dir is None and cls == "L"):
                contiguous = ch.x0 >= last.x1 - POS_TOL and ch.x0 - last.x1 <= max_gap \
                    and not blocked(last.x1, ch.x0, ch, last)
            else:
                contiguous = False
            if not contiguous or (cls != "N" and cur_dir is not None and cls != cur_dir):
                flush()
        cur.append(ch)
        if cls != "N" and cur_dir is None:
            cur_dir = cls
    flush()
    return runs


def run_extent(run):
    return min(ch.x0 for ch in run), max(ch.x1 for ch in run)


# ============================== المرحلة 3: الأسطر المرئية ==============================

def merge_into_rows(lines):
    """يدمج أسطر PyMuPDF اللي على نفس الارتفاع وقريبة أفقياً في سطر مرئي واحد."""
    rows = []
    # الأسطر اللي كلها مسافة تنضم في الأخير لسطر موجود فقط، ولا تبدأ سطراً جديداً
    for line in sorted(lines, key=lambda l: (not l["raw"].strip(), l["bbox"].y0)):
        lb = line["bbox"]
        size = max(ch.size for ch in line["chars"])
        target = None
        for row in rows:
            rb = row["bbox"]
            overlap = min(lb.y1, rb.y1) - max(lb.y0, rb.y0)
            if overlap < 0.5 * min(lb.height, rb.height):
                continue
            h_gap = max(0.0, max(lb.x0, rb.x0) - min(lb.x1, rb.x1))
            if h_gap <= ROW_MERGE_GAP * size:
                target = row
                break
        if target:
            target["members"].append(line)
            target["bbox"] |= lb
        elif line["raw"].strip():
            rows.append({"members": [line], "bbox": pymupdf.Rect(lb)})

    # مراجعة: القطع تنضم بترتيب ارتفاعها، فسطر مرئي واحد قد ينقسم لسطرين إذا جت قطعته اليمنى
    # قبل القطعة اللي تربطها بالباقي ("حيث أن الطرف" | "الثاني يعمل لدى..."). نكرر الدمج بنفس الشروط
    def row_size(row):
        return max(ch.size for m in row["members"] for ch in m["chars"])

    merged = True
    while merged:
        merged = False
        for a in rows:
            for b in rows:
                if a is b:
                    continue
                ab, bb = a["bbox"], b["bbox"]
                overlap = min(ab.y1, bb.y1) - max(ab.y0, bb.y0)
                if overlap < 0.5 * min(ab.height, bb.height):
                    continue
                h_gap = max(0.0, max(ab.x0, bb.x0) - min(ab.x1, bb.x1))
                if h_gap <= ROW_MERGE_GAP * min(row_size(a), row_size(b)):
                    a["members"] += b["members"]
                    a["bbox"] |= bb
                    rows.remove(b)
                    merged = True
                    break
            if merged:
                break
    return rows


def segment_right_edges(line):
    """الحواف اليمنى لكل جزء من السطر (الأجزاء تفصلها فراغات كبيرة، مثل أعمدة الجدول)."""
    chars = sorted((ch for ch in line["chars"] if ch.c.strip()), key=lambda ch: ch.x0)
    edges, seg_end = [], None
    for ch in chars:
        if seg_end is not None and ch.x0 - seg_end > 1.5 * ch.size:
            edges.append(seg_end)
        seg_end = ch.x1 if seg_end is None else max(seg_end, ch.x1)
    if seg_end is not None:
        edges.append(seg_end)
    return edges


def assign_directions(rows):
    """
    اتجاه كل سطر مرئي. السطر اللي ما فيه أي حرف عربي (مثل إيميل ملتف تحت نص عربي)
    ياخذ اتجاه السطر العربي اللي فوقه إذا كانوا محاذيين من اليمين وليس من اليسار.
    """
    for row in rows:
        raw = " ".join(m["raw"] for m in row["members"])
        row["has_arabic"] = bool(ARABIC_LETTERS_RE.search(raw))
        row["rtl"] = is_rtl(raw)
    ordered = sorted(rows, key=lambda r: r["bbox"].y0)
    for i, row in enumerate(ordered):
        if row["has_arabic"] or row["rtl"]:
            continue
        rb = row["bbox"]
        size = max(ch.size for m in row["members"] for ch in m["chars"])
        for above in reversed(ordered[:i]):
            ab = above["bbox"]
            if rb.y0 - ab.y1 > 1.0 * size:
                break
            if min(rb.x1, ab.x1) - max(rb.x0, ab.x0) <= 0:
                continue
            if above["rtl"] and abs(rb.x1 - ab.x1) < 1.5 and abs(rb.x0 - ab.x0) > 1.5:
                row["rtl"] = True
            break


CLOSE_TO_OPEN = {"]": "[", ")": "(", "}": "{"}


def _walk(seq, opener, depth):
    """(صالحة؟ العمق بعدها): الأقواس لا تُغلق أكثر مما فُتح."""
    for c in seq:
        depth += 1 if c == opener else -1
        if depth < 0:
            return False, depth
    return True, depth


def fix_reversed_brackets(rows):
    """
    في السطر العربي القوس المنطقي "(" يُرسم يمين النص بشكل ")". بعض الملفات تحفظ شكل الرسمة بدل
    الحرف، فيطلع السطر "]الاسم[ في]الشركة[". نمشي على أسطر الصفحة بالترتيب ونحمل القوس المفتوح
    من سطر للي بعده، ونقلب أقواس السطر فقط إذا كانت غير صالحة كما هي وتتوازن تماماً بعد القلب —
    هذي بصمة سطر محفوظ بالشكل المرئي. السطر السليم، وقوس يكمل من السطر السابق، و"1)" لا تُمس.
    """
    for close, opener in CLOSE_TO_OPEN.items():
        depth = 0
        for r in rows:
            if r["direction"] != "rtl":
                depth = 0
                continue
            brackets = [ch for ch in r["_chars"] if ch.c in (close, opener)]
            if not brackets:
                continue
            seq = [ch.c for ch in brackets]
            ok, end = _walk(seq, opener, depth)
            if ok:
                depth = end
                continue
            flipped = [opener if c == close else close for c in seq]
            ok, end = _walk(flipped, opener, depth)
            if ok and end == depth:
                for ch, c in zip(brackets, flipped):
                    ch.c = c
                r["text"] = normalize("".join(ch.c for ch in r["_chars"]))
                if INCLUDE_SPANS:
                    r["spans"] = style_spans(r["_chars"])
            else:
                depth = 0


def merge_touching_numbers(runs):
    """يدمج قطع الأرقام المتلاصقة تماماً (بدون أي فراغ) في قطعة واحدة مرتبة من اليسار لليمين."""
    def is_number(run):
        return all(ch.c.isdigit() for ch in run)
    merged = True
    while merged:
        merged = False
        nums = [r for r in runs if is_number(r)]
        for a in nums:
            for b in nums:
                if a is not b and abs(max(ch.x1 for ch in a) - min(ch.x0 for ch in b)) < POS_TOL:
                    runs = [r for r in runs if r is not a and r is not b] + [a + b]
                    merged = True
                    break
            if merged:
                break
    return runs


def build_row(row, inhibit_spaces, right_edges=()):
    members = row["members"]
    raw_all = " ".join(m["raw"] for m in members)
    rtl = row["rtl"]

    runs, repairs = [], 0
    for m in members:
        others = [e for e in right_edges if abs(e - m["bbox"].x1) > POS_TOL]
        chars, n = fix_arabic_chars(m["chars"], inhibit_spaces, others)
        repairs += n
        runs.extend(split_runs(chars))

    letters = [ch for r in runs for ch in r if LETTER_RE.match(ch.c) and not ch.zw]

    # تشكيل انفصل عن حرفه (PyMuPDF يطلّعه أحياناً في أول السطر): يرجع بعد الحرف اللي تحته بالإحداثيات.
    # إذا ما تحته حرف يبقى كقطعة مستقلة (ويمكن تكون ألفه ساقطة، تُعالج تحت).
    loose = {}                                       # id(الحرف) ← التشكيل اللي يتبعه
    for r in [r for r in runs if all(ch.zw and ch.c in MARKS for ch in r)]:
        x = r[0].x0
        hosts = ([ch for ch in letters if ch.x0 + POS_TOL < x < ch.x1 - POS_TOL]     # داخل رسمة حرف
                 or [ch for ch in letters if abs(ch.x0 - x) < POS_TOL])              # أو عند بدايتها
        if hosts:
            loose.setdefault(id(hosts[-1]), []).extend(r)
            runs.remove(r)

    def reattach(run):
        """التشكيل بعد حرفه وبعد أجزاء رسمته المدموجة ("لاً" وليس "لًا")."""
        out, pending = [], []
        for ch in run:
            if pending and not (ch.zw and LETTER_RE.match(ch.c)):
                out += pending
                pending = []
            out.append(ch)
            pending += loose.get(id(ch), [])
        return out + pending

    # رقم انقسم لقطع متلاصقة ("144" + "2" من سطرين في PyMuPDF) = رقم واحد يُقرأ من اليسار لليمين،
    # وإلا ترتيب السطر العربي يقلبه ("1442" ← "2144")
    runs = merge_touching_numbers(runs)

    # ترتيب القطع حسب مكانها: من اليمين لليسار للسطر العربي
    runs.sort(key=lambda r: sum(run_extent(r)) / 2, reverse=rtl)
    if loose:
        runs = [reattach(r) for r in runs]

    ordered, prev_ext = [], None
    for run in runs:
        x0, x1 = run_extent(run)
        if prev_ext is not None:
            prev = ordered[-1]
            gap = (prev_ext[0] - x1) if rtl else (x0 - prev_ext[1])
            size = max(prev.size, 1.0)
            only_marks = all(ch.zw and ch.c in MARKS for ch in run)
            if only_marks and prev.c.strip():
                # تنوين وحده بعد فراغ بعرض ألف: الألف اللي تحمله ساقطة ("كتاباً" ← "كتابً")
                if REPAIR_MISSING_ALEF and inhibit_spaces and run[0].c == "ً" \
                        and missing_glyph_gap(gap, size) and prev.c not in LAM_PARTNERS | {"ة", "ء"}:
                    ordered.append(Ch(ALEF, (x0, prev.y0, prev_ext[0], prev.y1), prev.size,
                                      prev.font, prev.bold, prev.color, repaired=True))
                    repairs += 1
            elif prev.c != " " and run[0].c != " " and run[0].c not in ARABIC_PUNCT and gap > 0.2 * size:
                ordered.append(Ch(" ", (x1, prev.y0, x1, prev.y1), prev.size, prev.font,
                                  prev.bold, prev.color))
        ordered.extend(run)
        prev_ext = (x0, x1)

    size_w, font_w, color_w = Counter(), Counter(), Counter()
    bold_chars = total = 0
    for ch in ordered:
        if not ch.c.strip():
            continue
        total += 1
        size_w[round(ch.size * 2) / 2] += 1
        font_w[ch.font] += 1
        color_w[ch.color] += 1
        bold_chars += ch.bold

    out = {
        "text": normalize("".join(ch.c for ch in ordered)),
        "text_raw": raw_all,
        "bbox": r1(row["bbox"]),
        "direction": "rtl" if rtl else "ltr",
        "font_size": size_w.most_common(1)[0][0] if size_w else None,
        "font": font_w.most_common(1)[0][0] if font_w else None,
        "color": f"#{color_w.most_common(1)[0][0]:06x}" if color_w else None,
        "bold": total > 0 and bold_chars / total >= 0.6,
        "bold_ratio": round(bold_chars / total, 2) if total else 0.0,
        "n_chars": total,
        "repaired_chars": repairs,
        "blocks": sorted({m["block"] for m in members}),
        "_chars": ordered,             # للاستخدام الداخلي (الجداول)، ينحذف قبل الحفظ
    }
    if INCLUDE_SPANS:
        out["spans"] = style_spans(ordered)
    return out


def style_spans(chars):
    """يجمع الحروف المتتالية بنفس الحجم والعريض (بعد الترتيب الصحيح)."""
    spans, cur, key = [], [], None
    for ch in chars:
        k = key if not ch.c.strip() and cur else (round(ch.size, 1), ch.bold)
        if cur and k != key:
            spans.append(cur)
            cur = []
        cur.append(ch)
        key = k
    if cur:
        spans.append(cur)
    out = []
    for s in spans:
        text = normalize("".join(ch.c for ch in s))
        if not text:
            continue
        out.append({
            "text": text,
            "size": round(s[0].size, 1),
            "font": Counter(c.font for c in s if c.c.strip()).most_common(1)[0][0],
            "bold": s[0].bold,
            "bbox": r1((min(c.x0 for c in s), min(c.y0 for c in s), max(c.x1 for c in s), max(c.y1 for c in s))),
        })
    return out


# ============================== المرحلة 3ب: دمج الكلمات المقسومة ==============================
#
# بعض ملفات PDF تضع رسمة مسافة داخل الكلمة ("شر اء"، "صغير ه"، "عشر ة") ولا يوجد في الملف ما يميزها
# عن المسافة الحقيقية. نحكم باللغة: نحذف المسافة فقط إذا قطعة منها لا تقوم وحدها كلمة عربية
# ودمجهما يعطي كلمة معروفة. كلمتان صحيحتان ("صدر هذا"، "كل منهما") لا تُلمسان أبداً.

_TOKEN_RE = re.compile(r"^([^ء-يً-ْٰ]*)([ء-يً-ْٰـ]+)"
                       r"([^ء-يً-ْٰ]*)$")
_BARE_RE = re.compile(r"[ً-ْٰـ]")
_HAS_LETTER_RE = re.compile(r"[ء-ي]")
ARTICLES = {"ال", "لل", "وال", "بال", "فال", "كال"}          # أداة التعريف لا تقوم وحدها
PROCLITICS = {"ب", "ل", "ف", "ك", "س"}                        # حروف تتصل دائماً بما بعدها
SUFFIXES = {"ه", "ي", "ك", "ها", "هم", "هن", "هما", "كم", "كن", "نا", "ا", "ة", "ى", "ون", "ين", "ات"}
END_ONLY = ("ة", "ى")                                          # لا تبدأ بها كلمة


def _z(word):
    return zipf_frequency(word, "ar")


def _parse_token(tok):
    """(ما قبل الكلمة، الكلمة، ما بعدها) أو None إذا ليست كلمة عربية."""
    m = _TOKEN_RE.match(tok)
    return (m.group(1), m.group(2), m.group(3)) if m else None


def _bare(word):
    return _BARE_RE.sub("", word)


def _should_merge(a, b):
    """a و b بلا تشكيل: هل المسافة بينهما غلط؟"""
    if b.startswith(END_ONLY):
        return True
    if a in ARTICLES:
        return True
    if a in PROCLITICS and _z(a + b) >= 2.0:
        return True
    if b in SUFFIXES and len(a) >= 2 and _z(a + b) >= 2.0:
        return True
    za, zb, zab = _z(a), _z(b), _z(a + b)
    # الدمج كلمة شائعة وإحدى القطعتين نادرة كلمةً مستقلة
    return zab >= 3.0 and min(za, zb) < 4.0 and zab >= min(za, zb) + 0.5


def merge_split_words(line):
    """يرجع (السطر بعد الدمج، عدد المسافات المحذوفة)."""
    if zipf_frequency is None:
        return line, 0
    toks, out, merged, i = line.split(" "), [], 0, 0
    while i < len(toks):
        tok, cur = toks[i], _parse_token(toks[i])
        prev = _parse_token(out[-1]) if out else None
        joinable_prev = cur and prev and not prev[2] and not cur[0] and _HAS_LETTER_RE.search(prev[1])
        # تشكيل وحده بلا حروف يتبع الكلمة قبله ("كل ِّ" ← "كلِّ")
        if joinable_prev and not _HAS_LETTER_RE.search(cur[1]):
            out[-1] += tok
            merged, i = merged + 1, i + 1
            continue
        # حرف وحيد بعد قطعة ليست كلمة يكمّلها ("ويُجدوَ ل" ← "ويُجدوَل")
        if joinable_prev and len(_bare(cur[1])) == 1 and _bare(cur[1]) != "و":
            p = _bare(prev[1])
            if _z(p) < 1.0 or (_z(p) < 3.0 and _z(p + _bare(cur[1])) > _z(p)):
                out[-1] += tok
                merged, i = merged + 1, i + 1
                continue
        nxt = _parse_token(toks[i + 1]) if i + 1 < len(toks) else None
        if (cur and nxt and not cur[2] and not nxt[0]
                and _HAS_LETTER_RE.search(cur[1]) and _HAS_LETTER_RE.search(nxt[1])):
            a, b = _bare(cur[1]), _bare(nxt[1])
            ok = _should_merge(a, b)
            # حرف وحيد بين كلمتين يلتصق بالجهة اللي ما هي كلمة كاملة ("لن ي ؤثر" ← "لن يؤثر")
            after = _parse_token(toks[i + 2]) if i + 2 < len(toks) else None
            if (ok and len(b) == 1 and after and not nxt[2] and not after[0]
                    and _HAS_LETTER_RE.search(after[1])):
                c = _bare(after[1])
                if _should_merge(b, c) and _z(c) < _z(a):
                    ok = False
            if ok:
                toks[i + 1] = tok + toks[i + 1]
                merged, i = merged + 1, i + 1
                continue
        out.append(tok)
        i += 1
    return " ".join(out), merged


# ============================== المرحلة 4: الجداول ==============================

def extract_tables(page, rows):
    """حدود الخلايا من find_tables، ونص كل خلية من الأسطر المعالجة (بنفس إصلاحات العربي)."""
    if not EXTRACT_TABLES:
        return []
    try:
        finder = page.find_tables()
    except Exception as exc:                        # بعض الملفات المعطوبة
        return [{"error": str(exc)}]

    tables = []
    for t in finder.tables:
        if t.col_count < 2:                         # إطار الصفحة وليس جدولاً
            continue
        grid = []
        for trow in t.rows:
            cells = []
            for cell in trow.cells:
                if cell is None:                    # خلية مدموجة مع اللي جنبها
                    continue
                rect = pymupdf.Rect(cell)
                parts = []
                for r in rows:
                    inside = [ch for ch in r["_chars"]
                              if pymupdf.Point((ch.x0 + ch.x1) / 2, (ch.y0 + ch.y1) / 2) in rect]
                    text = normalize("".join(ch.c for ch in inside))
                    if text:
                        parts.append(text)
                cells.append("\n".join(parts))
            grid.append(cells)
        rtl = is_rtl(" ".join(" ".join(r) for r in grid))
        if rtl:                                     # العمود 0 = أقصى اليمين
            grid = [r[::-1] for r in grid]
        tables.append({
            "id": len(tables),
            "bbox": r1(t.bbox),
            "row_count": t.row_count,
            "col_count": t.col_count,
            "column_order": "rtl" if rtl else "ltr",
            "rows": grid,
        })
    return tables


# ============================== المرحلة 5: فحص الجودة ==============================

def looks_reversed(text: str) -> bool:
    """النص العربي السليم فيه كلمات كثيرة تبدأ بـ "ال"؛ المقلوب تنتهي كلماته بـ "لا"."""
    words = [w for w in ARABIC_LETTERS_RE.findall(text) if len(w) >= 4]
    starts_al = sum(w.startswith("ال") for w in words)
    ends_la = sum(w.endswith("لا") for w in words)
    return ends_la >= 5 and ends_la > 2 * starts_al


def rare_letter_anomalies(text, min_letters=300):
    """الحروف القليلة اللي نسبتها في الصفحة أكبر من 4 أضعاف نسبتها المعتادة وأكثر من 2%."""
    letters = [c for c in text if LETTER_RE.match(c)]
    if len(letters) < min_letters:
        return []
    counts = Counter(letters)
    return [c for c, expected in RARE_LETTER_FREQ.items()
            if (share := 100 * counts[c] / len(letters)) > 2.0 and share > 4 * expected]


def page_quality(page, raw_text, final_text, kashida_fixed=0):
    """kashida_fixed: تطويل حوّلناه نحن من رسومات مربوطة غلط (مو من الملف)، يُستثنى من العدّ."""
    chars = re.sub(r"\s", "", raw_text)
    n = len(chars) or 1
    area = abs(page.rect) or 1
    img_area = 0.0
    for img in page.get_image_info():
        img_area += abs(pymupdf.Rect(img["bbox"]) & page.rect)
    coverage = min(1.0, img_area / area)

    words = [w for w in ARABIC_LETTERS_RE.findall(final_text) if len(w) >= 3]
    al_ratio = sum(w.startswith("ال") for w in words) / len(words) if words else None
    reversed_text = looks_reversed(final_text)
    odd_letters = rare_letter_anomalies(final_text)

    q = {
        "chars": len(chars),
        "arabic_ratio": round(len(ARABIC_RE.findall(chars)) / n, 3),
        "latin_ratio": round(len(LATIN_RE.findall(chars)) / n, 3),
        "presentation_forms_ratio": round(len(PRES_FORMS_RE.findall(chars)) / n, 3),
        "bad_char_ratio": round(len(BAD_RE.findall(chars)) / n, 3),
        # رسومات بلا حرف بقيت بعد حذف التطويل = حروف حقيقية ضايعة من الكلمات
        "unmapped_letter_ratio": round(len(UNMAPPED_RE.findall(chars))
                                       / (len(UNMAPPED_RE.findall(chars)) + len(LETTER_RE.findall(chars)) or 1), 3),
        "image_coverage": round(coverage, 2),
        # علامات تظهر لما يربط الملف حروفاً حقيقية بغيرها (الحرف ينحذف أو يصير تشكيلاً)
        "rare_mark_ratio": round(len(RARE_MARKS_RE.findall(unicodedata.normalize("NFC", chars)))
                                 / (len(LETTER_RE.findall(chars)) or 1), 3),
        "tatweel_ratio": round(max(0, chars.count(TATWEEL) - kashida_fixed)
                               / (len(LETTER_RE.findall(chars)) or 1), 3),
        "reversed_detected": reversed_text,
        "al_prefix_ratio": round(al_ratio, 3) if al_ratio is not None else None,
    }

    reasons, warnings = [], []
    if len(chars) < MIN_CHARS_PER_PAGE:
        reasons.append("little_or_no_text")
    if q["bad_char_ratio"] > MAX_BAD_CHAR_RATIO:
        reasons.append("garbled_characters")
    elif q["unmapped_letter_ratio"] > MAX_UNMAPPED_LETTER_RATIO:
        reasons.append("unmapped_glyphs")
    if q["rare_mark_ratio"] > MAX_RARE_MARK_RATIO or q["tatweel_ratio"] > MAX_TATWEEL_RATIO:
        reasons.append("misencoded_letters")            # حروف مربوطة بتشكيل نادر أو بالتطويل
    if coverage >= IMAGE_COVERAGE_WARN and len(chars) >= MIN_CHARS_PER_PAGE:
        warnings.append("image_page_with_text_layer")   # ممسوح عليه OCR قديم، راجعه
    if len(words) >= 30 and al_ratio is not None and al_ratio < 0.05:
        warnings.append("low_arabic_word_signal")       # حروف عربية لكن ما تشبه كلمات
    if reversed_text:
        warnings.append("text_looks_reversed")
    if odd_letters:
        # حرف قليل يتكرر أضعاف نسبته الطبيعية: غالباً رسمة (مثل التطويل) مربوطة به غلط
        warnings.append("letter_frequency_anomaly:" + "".join(odd_letters))
    return q, reasons, warnings


def ocr_page(page):
    """مكان مرحلة الـ OCR لاحقاً."""
    raise NotImplementedError("OCR غير مفعّل بعد")


# ============================== المرحلة 6: خصائص على مستوى المستند ==============================

def annotate_document(pages):
    # إحصاءات المتن من الصفحات السليمة فقط
    body_rows = [r for p in pages if p["status"] == "ok" for r in p["rows"] if r["in_table"] is None]
    if not body_rows:
        body_rows = [r for p in pages for r in p["rows"]]

    size_w = Counter()
    for r in body_rows:
        if r["font_size"]:
            size_w[r["font_size"]] += r["n_chars"]
    body_size = size_w.most_common(1)[0][0] if size_w else 12.0
    body_left = percentile([r["bbox"][0] for r in body_rows], 0.05)
    body_right = percentile([r["bbox"][2] for r in body_rows], 0.95)
    body_w = max(1.0, body_right - body_left)
    tol = 0.03 * body_w

    # الترويسات والتذييلات المتكررة
    n_pages = len(pages)
    key_pages = Counter()
    for p in pages:
        keys = set()
        for r in p["rows"]:
            y0, y1 = r["bbox"][1], r["bbox"][3]
            if y1 <= p["height"] * HEADER_ZONE:
                r["zone"] = "header"
            elif y0 >= p["height"] * (1 - FOOTER_ZONE):
                r["zone"] = "footer"
            else:
                r["zone"] = "body"
            r["_key"] = re.sub(r"\s+", " ", DIGITS_RE.sub("#", r["text"])).strip()
            if r["zone"] != "body":
                keys.add((r["zone"], r["_key"]))
        key_pages.update(keys)
    min_repeat = max(2, int(REPEAT_RATIO * n_pages + 0.5))

    for p in pages:
        prev = None
        for r in p["rows"]:
            x0, _, x1, _ = r["bbox"]
            key = r.pop("_key")
            r["is_page_number"] = r["zone"] != "body" and bool(PAGE_NUM_RE.match(key))
            r["is_repeated"] = n_pages >= 2 and key_pages[(r["zone"], key)] >= min_repeat
            r["is_header_footer"] = r["is_page_number"] or r["is_repeated"]

            width, center = x1 - x0, (x0 + x1) / 2
            if width >= 0.9 * body_w:
                align = "justified"
            elif abs(center - (body_left + body_right) / 2) <= tol and abs(x1 - body_right) > tol:
                align = "center"
            elif abs(x1 - body_right) <= tol:
                align = "right"
            elif abs(x0 - body_left) <= tol:
                align = "left"
            else:
                align = "other"
            r["align"] = align
            r["indent_right"] = round(body_right - x1, 1)
            r["indent_left"] = round(x0 - body_left, 1)
            r["size_ratio"] = round(r["font_size"] / body_size, 2) if r["font_size"] else None

            if r["is_header_footer"]:
                r["gap_above"] = r["gap_ratio"] = None
                continue
            r["gap_above"] = round(r["bbox"][1] - prev["bbox"][3], 1) if prev else None
            r["gap_ratio"] = round(r["gap_above"] / body_size, 2) if prev else None
            prev = r

    return {
        "body_font_size": body_size,
        "body_left": round(body_left, 1),
        "body_right": round(body_right, 1),
    }


# ============================== المخرجات ==============================

def clean_for_models(text: str) -> str:
    """نسخة موحّدة من النص تُعطى للنماذج: بلا تشكيل ولا تطويل، ألفات موحّدة، أرقام غربية."""
    if CLEAN_REMOVE_DIACRITICS:
        text = re.sub(r"[ؐ-ًؚ-ٰٟۖ-ۭ]", "", text)
    text = text.replace(TATWEEL, "")
    if CLEAN_NORMALIZE_ALEF:
        text = re.sub("[أإآٱ]", "ا", text)
    if CLEAN_NORMALIZE_YA:
        text = text.replace("ى", "ي")
    if CLEAN_NORMALIZE_TA:
        text = text.replace("ة", "ه")
    if CLEAN_WESTERN_DIGITS:
        text = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))
    return re.sub(r"[ \t]+", " ", text).strip()


def write_text(result, path: Path, clean=False):
    """clean=True: نفس الشكل لكن بالنص المنظّف للنماذج."""
    fix = clean_for_models if clean else (lambda t: t)
    out = []
    for p in result["pages"]:
        tag = p["status"] if p["status"] == "ok" else f"{p['status']}: {', '.join(p['reasons'])}"
        out.append(f"\n===== صفحة {p['page']} [{tag}] =====")
        printed = set()
        for r in p["rows"]:
            t_id = r["in_table"]
            if t_id is not None:
                if t_id not in printed:
                    printed.add(t_id)
                    out.append(f"[جدول {t_id}]")
                    for row in p["tables"][t_id]["rows"]:
                        out.append("  | " + " | ".join(fix(c.replace("\n", " ")) for c in row) + " |")
                continue
            marks = ""
            if r["is_header_footer"]:
                marks += "[ترويسة/تذييل] "
            if r["bold"]:
                marks += "[عريض] "
            out.append(marks + fix(r["text"]))
    path.write_text("\n".join(out).strip() + "\n", encoding="utf-8")


def write_review_pdf(doc, result, path: Path):
    GREEN, PURPLE, GRAY = (0, 0.6, 0), (0.55, 0, 0.75), (0.55, 0.55, 0.55)
    ORANGE, RED, BLUE = (1, 0.5, 0), (0.9, 0, 0), (0, 0.3, 0.9)
    for p in result["pages"]:
        page = doc[p["page"] - 1]
        page.insert_text((6, 10), "green=text  purple=bold  gray=header/footer  orange=table  red dot=repaired",
                         fontsize=6, color=BLUE)
        for t in p["tables"]:
            if "bbox" in t:
                page.draw_rect(pymupdf.Rect(t["bbox"]), color=ORANGE, width=1.5)
        for i, r in enumerate(p["rows"]):
            if r["in_table"] is not None:
                continue
            color = GRAY if r["is_header_footer"] else PURPLE if r["bold"] else GREEN
            rect = pymupdf.Rect(r["bbox"])
            page.draw_rect(rect, color=color, width=0.6)
            page.insert_text((max(2, rect.x0 - 12), rect.y1 - 1), str(i), fontsize=5, color=BLUE)
            if r["repaired_chars"]:
                page.draw_circle((rect.x1 + 4, rect.y0 + 4), 2, color=RED, fill=RED)
        if p["status"] != "ok":
            page.draw_rect(page.rect + (3, 3, -3, -3), color=RED, width=3)
            page.insert_text((10, 24), "NEEDS OCR: " + ", ".join(p["reasons"]), fontsize=10, color=RED)
    doc.save(str(path), garbage=3, deflate=True)


# ============================== التشغيل ==============================

def run(pdf_path, out_dir=None):
    pdf_path = Path(pdf_path)
    out_dir = Path(out_dir) if out_dir else pdf_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)

    doc = pymupdf.open(pdf_path)
    if not doc.is_pdf:
        raise ValueError("الملف ليس PDF")
    if doc.needs_pass and not doc.authenticate(""):
        raise ValueError("الملف محمي بكلمة مرور")

    for page in doc:
        if page.rotation and hasattr(page, "remove_rotation"):
            page.remove_rotation()                    # توحيد الإحداثيات للاستخراج والرسم
    inhibit_spaces = document_has_real_spaces(doc)
    glyph_fixer = GlyphFixer(doc) if FIX_GLYPH_MAPPING else None

    pages = []
    for page in doc:
        glyphs = glyph_fixer.for_page(page) if glyph_fixer else None
        lines, skipped_rotated = extract_lines(page, inhibit_spaces, glyphs)
        raw_text = "\n".join(l["raw"] for l in lines if l["raw"].strip())

        right_edges = [e for l in lines for e in segment_right_edges(l)]
        merged = merge_into_rows(lines)
        assign_directions(merged)
        rows = [build_row(r, inhibit_spaces, right_edges) for r in merged]
        rows.sort(key=lambda r: (round(r["bbox"][1]) // 3,
                                 -r["bbox"][2] if r["direction"] == "rtl" else r["bbox"][0]))
        fix_reversed_brackets(rows)

        tables = extract_tables(page, rows)
        for r in rows:
            cx, cy = (r["bbox"][0] + r["bbox"][2]) / 2, (r["bbox"][1] + r["bbox"][3]) / 2
            r["in_table"] = next(
                (t["id"] for t in tables if "bbox" in t
                 and pymupdf.Point(cx, cy) in pymupdf.Rect(t["bbox"]) + (-2, -2, 2, 2)),
                None,
            )

        final_text = "\n".join(r["text"] for r in rows)
        quality, reasons, warnings = page_quality(
            page, raw_text, final_text, glyphs.stats["kashida_removed"] if glyphs is not None else 0)
        status = "needs_ocr" if reasons else "ok"
        if status == "needs_ocr" and OCR_ENABLED:
            ocr_page(page)

        # الكلمات المقسومة بمسافة غلط (فقط في الصفحات السليمة؛ نص صفحات الـ OCR مخرّب أصلاً)
        if MERGE_SPLIT_WORDS and status == "ok":
            n_merged = 0
            for r in rows:
                r["text"], n = merge_split_words(r["text"])
                n_merged += n
            for t in tables:
                for trow in t.get("rows", []):
                    for k, cell in enumerate(trow):
                        trow[k] = "\n".join(merge_split_words(x)[0] for x in cell.split("\n"))
                        n_merged += sum(merge_split_words(x)[1] for x in cell.split("\n"))
            if n_merged:
                warnings.append(f"split_words_merged:{n_merged}")
            if zipf_frequency is None:
                warnings.append("split_words_not_checked:install_wordfreq")

        repaired = sum(r["repaired_chars"] for r in rows)
        if repaired:
            warnings.append(f"missing_alef_restored:{repaired}")
        if glyphs is not None:
            warnings.extend(f"{k}:{v}" for k, v in sorted(glyphs.stats.items()))
        for i, r in enumerate(rows):
            r["id"] = f"p{page.number + 1}_r{i}"
            r["page"] = page.number + 1
            r["text_clean"] = clean_for_models(r["text"])
            del r["_chars"]

        pages.append({
            "page": page.number + 1,
            "width": round(page.rect.width, 1),
            "height": round(page.rect.height, 1),
            "status": status,
            "reasons": reasons,
            "warnings": warnings,
            "quality": quality,
            "skipped_rotated_lines": skipped_rotated,
            "tables": tables,
            "rows": rows,
        })

    layout = annotate_document(pages)
    layout["synthetic_spaces_disabled"] = inhibit_spaces
    result = {
        "file": pdf_path.name,
        "page_count": len(pages),
        "ocr_enabled": OCR_ENABLED,
        "layout": layout,
        "summary": {
            "ok_pages": [p["page"] for p in pages if p["status"] == "ok"],
            "needs_ocr_pages": [p["page"] for p in pages if p["status"] == "needs_ocr"],
            "tables": sum(len([t for t in p["tables"] if "bbox" in t]) for p in pages),
            "rows": sum(len(p["rows"]) for p in pages),
            "repaired_chars": sum(r["repaired_chars"] for p in pages for r in p["rows"]),
            # خطوط فيها رسومات مجهولة ولم نجد أصلها: ضعها في reference_fonts/ لاسترجاع حروفها
            "missing_reference_fonts": sorted(glyph_fixer.missing_reference) if glyph_fixer else [],
        },
        "pages": pages,
    }

    stem = pdf_path.stem
    outputs = {"json": out_dir / f"{stem}.json", "text": out_dir / f"{stem}_text.txt",
               "clean": out_dir / f"{stem}_clean.txt"}
    outputs["json"].write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    write_text(result, outputs["text"])
    write_text(result, outputs["clean"], clean=True)
    if MAKE_REVIEW_PDF:
        outputs["review"] = out_dir / f"{stem}_review.pdf"
        write_review_pdf(doc, result, outputs["review"])
    doc.close()

    result["_outputs"] = {k: str(v) for k, v in outputs.items()}
    return result


def print_summary(result):
    s = result["summary"]
    print(f"الملف: {result['file']}")
    print(f"الصفحات: {result['page_count']} | سليمة: {len(s['ok_pages'])} | تحتاج OCR: {len(s['needs_ocr_pages'])}")
    if s["needs_ocr_pages"]:
        print(f"  صفحات تحتاج OCR: {s['needs_ocr_pages']}")
    print(f"الأسطر: {s['rows']} | الجداول: {s['tables']} | حجم خط المتن: {result['layout']['body_font_size']}"
          f" | حروف مُرجعة: {s['repaired_chars']}")
    for p in result["pages"]:
        if p["warnings"]:
            print(f"  تنبيهات صفحة {p['page']}: {', '.join(p['warnings'])}")
    if s.get("missing_reference_fonts"):
        print(f"  خطوط أصلية غير موجودة (ضعها في reference_fonts/ لاسترجاع حروف ناقصة): "
              f"{', '.join(s['missing_reference_fonts'])}")
    print("\nالمخرجات:")
    for k, v in result["_outputs"].items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="استخراج مباشر لنص العقود من PDF")
    ap.add_argument("pdf")
    ap.add_argument("--out", help="مجلد المخرجات (افتراضياً بجانب الملف)")
    args = ap.parse_args()
    print_summary(run(args.pdf, args.out))
