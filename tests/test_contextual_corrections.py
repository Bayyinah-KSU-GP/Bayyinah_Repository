"""Regression checks for contract-independent corrections."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app' / 'backend'))
from postprocess import find_placeholders
from findings import apply_contract_context


def test_zero_amount_and_invalid_template_date_are_unfilled():
    sample = 'إجمالي قيمة العقد (000,000) ريال وتاريخ البداية 2021/00/00.'
    found = find_placeholders(sample)
    assert len(found) == 1
    assert '000,000' in found[0] and '2021/00/00' in found[0]
    assert find_placeholders('قيمة العقد 18,000 ريال وتاريخ البداية 2026/11/22.') == []


def test_scope_change_with_mutual_written_agreement_requires_review():
    analysis = [{'category': 'SCOPE', 'risks': [
        {'risk_id': 'SCOPE-R05', 'found': True, 'status': 'موجود', 'needs_review': False}
    ]}]
    units = [{'text': 'يجوز تغيير المنطقة أو إضافة مناطق جديدة.'},
             {'text': 'تتم التغييرات بموجب اتفاق الطرفين عبر مراسلات رسمية.'}]
    result = apply_contract_context(analysis, units)
    risk = result[0]['risks'][0]
    assert risk['needs_review'] and risk['status'] == 'يحتاج مراجعة'
    assert 'المراسلات' in risk['context_note']


def test_scope_change_without_condition_keeps_original_risk():
    analysis = [{'category': 'SCOPE', 'risks': [
        {'risk_id': 'SCOPE-R05', 'found': True, 'status': 'موجود', 'needs_review': False}
    ]}]
    risk = apply_contract_context(analysis, [{'text': 'يجوز إضافة مناطق جديدة.'}])[0]['risks'][0]
    assert not risk['needs_review']


def test_on_request_service_does_not_hide_missing_delivery_deadline():
    analysis = [{'category': 'TIME', 'risks': [
        {'risk_id': 'TIME-R01', 'found': True, 'name': 'غياب مهلة التسليم'},
        {'risk_id': 'TIME-R02', 'found': True, 'name': 'تنبيه آخر'},
    ]}]
    units = [{'text': 'تقدم خدمات الترجمة عند الطلب مع التواجد عند الحاجة.'}]
    result = apply_contract_context(analysis, units)
    assert [r['risk_id'] for r in result[0]['risks']] == ['TIME-R01', 'TIME-R02']

def test_delivery_deadline_risk_not_changed_by_unrelated_contract_text():
    analysis = [{'category': 'TIME', 'risks': [
        {'risk_id': 'TIME-R1', 'found': True, 'quotes': ['لم تحدد مدة التسليم']}
    ]}]
    units = [{'text': 'تقدم خدمات الترجمة عند الطلب.'},
             {'text': 'تسلم مخرجات المشروع وفق الاتفاق.'}]
    result = apply_contract_context(analysis, units)
    assert result[0]['risks'][0]['quotes'] == ['لم تحدد مدة التسليم']


def test_v5_zero_delivery_date_becomes_unspecified_and_risk_recomputed():
    from findings import _normalize_template_deadline
    result = {'TIME': {'contract_id': 'T', 'fields': {
        'start': {'value': 'غير مذكور', 'evidence': '', 'clause': ''},
        'delivery': {'value': 'تاريخ محدد', 'evidence': 'التسليم بتاريخ 2021/00/00', 'clause': 'C005'},
        'delivery_count': {'value': 'تسليم واحد', 'evidence': '', 'clause': ''},
        'term': {'value': 'لا', 'evidence': '', 'clause': ''},
        'client_delay_extends': {'value': [], 'evidence': '', 'clause': ''},
        'delivery_text': {'value': 'التسليم بتاريخ 2021/00/00', 'evidence': 'التسليم بتاريخ 2021/00/00', 'clause': 'C005'},
        'other_terms': [],
    }, 'risks': []}}
    units = [{'unit_id': 'C005', 'text': 'التسليم بتاريخ 2021/00/00', 'categories': ['TIME']}]
    _normalize_template_deadline(result, units)
    assert result['TIME']['fields']['delivery']['value'] == 'بعبارة عامة'
    assert result['TIME']['fields']['delivery']['template_date'] is True
    assert any(r['risk_id'] == 'TIME-R01' and r['status'] == 'موجود' for r in result['TIME']['risks'])


def test_v5_valid_date_is_not_modified():
    from findings import _normalize_template_deadline
    result = {'TIME': {'fields': {'delivery': {'value': 'تاريخ محدد', 'evidence': 'التسليم 2026/11/23'}}}}
    _normalize_template_deadline(result, [])
    assert result['TIME']['fields']['delivery']['value'] == 'تاريخ محدد'


def test_v5_written_scope_condition_reduces_severity_to_notice():
    analysis = [{'category': 'SCOPE', 'risks': [{'risk_id': 'SCOPE-R05', 'found': True,
                 'kind': 'خطر', 'clauses': ['C001.8'], 'quotes': ['إضافة مناطق جديدة']}]}]
    units = [{'unit_id': 'C001.8', 'parent_id': 'C001', 'text': 'إضافة مناطق جديدة'},
             {'unit_id': 'C001.9', 'parent_id': 'C001', 'text': 'تتم الإضافات بمراسلات رسمية واتفاق الطرفين.'}]
    apply_contract_context(analysis, units)
    assert analysis[0]['risks'][0]['kind'] == 'تنبيه'
    assert analysis[0]['risks'][0]['needs_review']


def test_v5_patch_day_first_and_arabic_digit_dates():
    from findings import _template_date_spans, _normalize_template_deadline
    assert _template_date_spans('التسليم 00/00/2021')
    assert _template_date_spans('التسليم ٢٠٢١/٠٠/٠٠')
    assert not _template_date_spans('التسليم 23/11/2026')
    result = {'TIME': {'contract_id': 'X', 'fields': {
        'start': {'value': 'غير مذكور', 'evidence': '', 'clause': ''},
        'delivery': {'value': 'تاريخ محدد', 'evidence': 'التسليم في 00/00/2021', 'clause': 'C005'},
        'delivery_count': {'value': 'تسليم واحد', 'evidence': '', 'clause': ''},
        'term': {'value': 'لا', 'evidence': '', 'clause': ''},
        'client_delay_extends': {'value': [], 'evidence': '', 'clause': ''},
        'delivery_text': {'value': 'التسليم في 00/00/2021', 'evidence': 'التسليم في 00/00/2021', 'clause': 'C005'},
        'other_terms': []}, 'risks': []}}
    _normalize_template_deadline(result, [{'unit_id':'C005','categories':['TIME'],'text':'التسليم في 00/00/2021'}])
    assert result['TIME']['fields']['delivery']['value'] == 'بعبارة عامة'


def test_v5_patch_template_amount_not_zero():
    from extraction.pay.code.postprocess import postprocess
    out = {'total_status': {'value': 'فاضي أو أصفار', 'evidence': '000,000'},
           'total_amount': {'value': 0, 'evidence': '000,000'},
           'pricing_basis': {'value': 'مبلغ مقطوع'}, 'installments': []}
    fixed = postprocess(out)
    assert fixed['total_amount']['value'] is None
    assert fixed['total_status']['value'] == 'فاضي أو أصفار'
    assert postprocess(fixed) == fixed
    actual = {'total_status': {'value': 'واضح (رقم أو معدل)', 'evidence': '18,000 ريال'},
              'total_amount': {'value': 18000, 'evidence': '18,000 ريال'}, 'installments': []}
    assert postprocess(actual)['total_amount']['value'] == 18000
