"""Clause post-processing: turns the split contract into the units the classifier receives.

The rules reproduce how the evaluation data was built, so that the classifier sees clauses in the
same form it was evaluated on:

  1. The preamble is kept separately (input to the preamble extraction), not sent to the classifier.
  2. A clause with sub-clauses becomes one unit per sub-clause; a clause without sub-clauses is one unit.
     The clause introduction is merged into its first sub-clause (decision 3). A closing sentence is
     already part of the last sub-clause in the splitter output.
  3. Line breaks and repeated spaces are joined into single spaces.
  4. A unit with fewer than 5 Arabic letters is not sent to the classifier and is reported as an
     empty clause (decision 4).
  5. Unfilled fields inside a unit or the preamble (dotted lines, placeholder text) are reported with
     a short excerpt around each one (PBI-06). These units are still classified.

Input: the `clauses` list of the API response (api_format.to_api). Pure Python, no dependencies.
"""

from __future__ import annotations

import re

MIN_ARABIC_LETTERS = 5
EXCERPT_CHARS = 30

ARABIC_INDIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
ARABIC_LETTER = re.compile(r"[ء-ي]")
# Unfilled field markers: 4+ dots (possibly separated by spaces), ellipsis runs, underscores, placeholder phrases
PLACEHOLDER = re.compile(
    r"(?:\.\s?){4,}"
    r"|…{2,}"
    r"|_{4,}"
    r"|(?<![\d])0{2,3}\s?[,،٫٬]\s?0{3}(?![\d])"
    r"|(?<![\d])(?:19\d{2}|20\d{2}|14\d{2})[/\-](?:0{1,2}[/\-]\d{1,2}|\d{1,2}[/\-]0{1,2})(?![\d])"
    r"|\[\s*(?:المبلغ|التاريخ|المدينة|العنوان|الجوال|الهاتف|الرقم|المدة|العدد|الاسم|اسم\s+(?:العميل|المستورد|المصدر|المخلص\s+الجمركي|الطرف\s+(?:الأول|الثاني)|المنشأة|المشروع|البنك)|رقم\s+(?:الحساب|السجل\s+التجاري|الهوية|الترخيص|الجوال)|البريد\s+الإلكتروني)\s*\]"
    r"|يكتب\s+هنا"
    r"|\(\s*أدخل[^)]{0,30}\)"
)


def join_lines(text: str) -> str:
    return " ".join(str(text or "").split())


def arabic_letters(text: str) -> int:
    return len(ARABIC_LETTER.findall(text))


def _title(title: str) -> str:
    return join_lines(title).rstrip(":：").strip()


def find_placeholders(text: str) -> list[str]:
    """One excerpt per group of nearby unfilled fields, with some context on each side."""
    groups = []                           # [start, end] of each group of nearby matches
    scan = text.translate(ARABIC_INDIC_DIGITS)     # same length, so positions still fit the original text
    for m in PLACEHOLDER.finditer(scan):
        if groups and m.start() - groups[-1][1] <= 2 * EXCERPT_CHARS:
            groups[-1][1] = m.end()
        else:
            groups.append([m.start(), m.end()])
    excerpts = []
    for g_start, g_end in groups:
        start = max(0, g_start - EXCERPT_CHARS)
        end = min(len(text), g_end + EXCERPT_CHARS)
        excerpts.append(("…" if start > 0 else "") + text[start:end].strip() + ("…" if end < len(text) else ""))
    return excerpts


def blank_description(text: str, kind: str = "unfilled_field", source: str = "") -> str:
    if kind == "empty_clause":
        return "لم يُستكمل نص البند."
    labels = []
    rules = [
        (r"العنوان الوطني", "العنوان الوطني"),
        (r"بريد [اإ]لكتروني", "البريد الإلكتروني"),
        (r"سجل تجاري رقم", "رقم السجل التجاري"),
        (r"مؤسسة أو مكتب", "اسم المنشأة"),
        (r"الأستاذ", "اسم ممثل الطرف"),
        (r"في يوم\s*[.]{4,}", "يوم إبرام العقد"),
        (r"(?:عدد|بعدد)\s*\(?\s*[.]{4,}", "عدد الدراسات أو الأعمال المتفق عليها"),
        (r"(?:للعناوين|العناوين) التالية", "عناوين الدراسات أو الأعمال"),
        (r"مشروع\s*\(?\s*[.]{4,}", "اسم المشروع"),
        (r"مدة لا تتجاوز\s*\(?\s*[.]{4,}", "مدة التنفيذ"),
        (r"قيمة الدراسة الواحدة", "قيمة الدراسة الواحدة"),
        (r"قيمة الدراسات مجتمعة", "القيمة الإجمالية للدراسات"),
        (r"بنك\s*/\s*مصرف", "اسم البنك"),
        (r"رقم الحساب", "رقم الحساب البنكي"),
    ]
    for pattern, label in rules:
        if re.search(pattern, text):
            labels.append(label)
    if not labels and re.search(r"0{2,3}\s?[,،٫٬]\s?0{3}", text):
        labels.append("قيمة الدراسة الواحدة" if "قيمة الدراسة الواحدة" in source else "القيمة الإجمالية للدراسات" if "قيمة الدراسات مجتمعة" in source else "المبلغ المالي")
    if re.search(r"(?:19\d{2}|20\d{2}|14\d{2})[/\-]0{1,2}[/\-]", text):
        labels.append("التاريخ")
    if not labels and "العناوين التالية" in source:
        labels.append("عناوين الدراسات أو الأعمال")
    return "البيانات المطلوب استكمالها: " + "، ".join(labels) + "." if labels else "يُرجى تحديد البيانات الناقصة من سياق المقتطف واستكمالها."


def build(clauses: list[dict]) -> dict:
    """Returns {"preamble", "units", "unfilled"}."""
    preamble = None
    candidates = []                       # (unit_id, parent_id, title, subtitle, text, pages, parts)
    for clause in clauses:
        if clause.get("type") == "preamble":
            preamble = {"clause_id": clause["clause_id"], "text": join_lines(clause["text"]),
                        "pages": clause.get("pages", [])}
            continue
        title = _title(clause.get("title", ""))
        subs = clause.get("subclauses") or []
        if not subs:
            candidates.append((clause["clause_id"], clause["clause_id"], title, "",
                               join_lines(clause["text"]), clause.get("pages", []), [clause["text"]]))
            continue
        intro_raw = clause.get("intro", "") or ""
        intro = join_lines(intro_raw)
        for i, sub in enumerate(subs):
            text = join_lines(sub["text"])
            parts = [sub["text"]]
            if i == 0 and intro:
                text = f"{intro} {text}".strip()
                parts = [intro_raw, sub["text"]]
            candidates.append((sub["clause_id"], clause["clause_id"], title, _title(sub.get("title", "")),
                               text, sub.get("pages", []), parts))

    units, unfilled = [], []
    if preamble:
        excerpts = find_placeholders(preamble["text"])
        if excerpts:
            unfilled.append({"unit_id": preamble["clause_id"], "title": "الديباجة", "kind": "unfilled_field",
                             "excerpts": excerpts, "pages": preamble["pages"]})
    for unit_id, parent_id, title, subtitle, text, pages, parts in candidates:
        if arabic_letters(text) < MIN_ARABIC_LETTERS:
            unfilled.append({"unit_id": unit_id, "title": title, "kind": "empty_clause",
                             "excerpts": [text] if text else [], "pages": pages})
            continue
        # source_parts: the raw texts translated separately (intro and sub-clause), as in the evaluation data
        units.append({"unit_id": unit_id, "parent_id": parent_id, "title": title, "subtitle": subtitle,
                      "text": text, "pages": pages, "source_parts": parts})
        excerpts = find_placeholders(text)
        if excerpts:
            unfilled.append({"unit_id": unit_id, "title": title, "kind": "unfilled_field",
                             "excerpts": excerpts, "pages": pages})
    sources = {u["unit_id"]: u["text"] for u in units}
    for item in unfilled:
        item["description"] = blank_description(" ".join(item["excerpts"]), item["kind"], sources.get(item["unit_id"], ""))
    return {"preamble": preamble, "units": units, "unfilled": unfilled}


# Invisible direction marks Windows adds around Arabic file names, and the replacement character
_FILENAME_JUNK = re.compile("[‎‏‪-‮⁦-⁩؜�]")


def clean_file_name(name: str) -> str:
    return _FILENAME_JUNK.sub("", name or "").strip()
