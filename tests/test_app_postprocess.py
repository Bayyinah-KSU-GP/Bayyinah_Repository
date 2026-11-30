"""Clause post-processing (app/backend/postprocess.py): the rules used to build the evaluation data."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app" / "backend"))

import postprocess  # noqa: E402

CLAUSES = [
    {"clause_id": "C000", "type": "preamble", "title": "الديباجة", "intro": "", "pages": [1], "subclauses": [],
     "text": "عقد تقديم خدمات\nأبرم في مدينة ........ بتاريخ .../.../2026"},
    {"clause_id": "C001", "type": "article", "title": "نطاق العمل:", "pages": [1],
     "text": "يلتزم الطرف الأول بما يلي:\n1- ........\n2- تصميم الشعار",
     "intro": "يلتزم الطرف الأول بما يلي:",
     "subclauses": [
         {"clause_id": "C001.1", "number": "1", "title": "", "text": "........", "pages": [1]},
         {"clause_id": "C001.2", "number": "2", "title": "", "text": "تصميم الشعار\nبالألوان المعتمدة", "pages": [1]},
         {"clause_id": "C001.3", "number": "3", "title": "", "text": "........", "pages": [1]},
     ]},
    {"clause_id": "C002", "type": "article", "title": "مدة العقد", "intro": "", "pages": [2], "subclauses": [],
     "text": "مدة العقد (أدخل المدة) تبدأ من\nتاريخ التوقيع."},
]


def test_preamble_is_kept_apart_from_units():
    out = postprocess.build(CLAUSES)
    assert out["preamble"]["clause_id"] == "C000"
    assert "C000" not in [u["unit_id"] for u in out["units"]]


def test_intro_merged_into_first_subclause_and_lines_joined():
    units = {u["unit_id"]: u for u in postprocess.build(CLAUSES)["units"]}
    assert units["C001.1"]["text"] == "يلتزم الطرف الأول بما يلي: ........"
    assert units["C001.2"]["text"] == "تصميم الشعار بالألوان المعتمدة"
    assert units["C001.2"]["title"] == "نطاق العمل"          # parent title kept, trailing colon removed
    assert units["C002"]["text"] == "مدة العقد (أدخل المدة) تبدأ من تاريخ التوقيع."


def test_empty_units_are_not_classified_but_reported():
    out = postprocess.build(CLAUSES)
    assert "C001.3" not in [u["unit_id"] for u in out["units"]]
    kinds = {(f["unit_id"], f["kind"]) for f in out["unfilled"]}
    assert ("C001.3", "empty_clause") in kinds
    assert ("C001.1", "unfilled_field") in kinds               # classified, but has a blank
    assert ("C002", "unfilled_field") in kinds                 # placeholder text
    assert ("C000", "unfilled_field") in kinds                 # blanks in the preamble


def test_filled_text_reports_nothing():
    clauses = [{"clause_id": "C001", "type": "article", "title": "", "intro": "", "pages": [], "subclauses": [],
                "text": "يدفع العميل 5,000 ريال عند التسليم. 1. 2. 3."}]
    assert postprocess.build(clauses)["unfilled"] == []


def test_clean_file_name():
    assert postprocess.clean_file_name("‏عقد خدمات‏.pdf") == "عقد خدمات.pdf"
    assert postprocess.clean_file_name("��عقد�.pdf") == "عقد.pdf"


def test_specific_blank_descriptions():
    import postprocess
    assert 'مدة التنفيذ' in postprocess.blank_description('بمدة لا تتجاوز (.....) يوما')
    assert 'رقم الحساب البنكي' in postprocess.blank_description('في بنك / مصرف ......... رقم الحساب (........)')
    assert 'القيمة الإجمالية' in postprocess.blank_description('(000,000)', source='قيمة الدراسات مجتمعة')
    assert 'عناوين الدراسات' in postprocess.blank_description('وفقاً للعناوين التالية أ .......')


def test_bracket_template_fields():
    for field in ("المبلغ", "التاريخ", "اسم العميل", "المدة", "الرقم"):
        assert postprocess.find_placeholders(f"القيمة [{field}] مطلوبة")
    for text in ("خلال [15] يوماً", "الملحق [أ]", "[المبلغ 5000]", "[الرياض]"):
        assert not postprocess.find_placeholders(text)

def test_bracket_fields_in_build():
    clauses = [{"clause_id": "C001", "type": "article", "title": "الدفع", "text": "يدفع العميل [المبلغ] ريال", "subclauses": []}]
    out = postprocess.build(clauses)
    assert len(out["units"]) == 1
    assert out["unfilled"][0]["unit_id"] == "C001"
