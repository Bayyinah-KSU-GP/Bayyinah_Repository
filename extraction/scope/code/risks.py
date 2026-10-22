"""SCOPE risk rules — converted from scope_experiment.ipynb without changes (only print lines removed)."""
from extraction.scope.code.spec import CATEGORY  # noqa: F401  (used in the risk identifiers)

RISKS = {   # الرمز الداخلي: (المعرّف الثابت = رقم التاكسونومي، الاسم، النوع)
    # من تاكسونومي حورية
    'R01': (f'{CATEGORY}-R01', 'نطاق عمل مفتوح غير محدد', 'خطر'),
    'R02': (f'{CATEGORY}-R02', 'غياب تعريف «الانتهاء/القبول»', 'خطر'),
    'R03': (f'{CATEGORY}-R03', 'غياب بند «ما لا يشمله العمل»', 'خطر'),
    # R04–R06 مقترحات جديدة من التجربة (مو في التاكسونومي بعد — أخذت الأرقام الفاضية التالية)
    'R04': (f'{CATEGORY}-R04', 'النطاق محال لملحق — تأكد إنه مرفق ومفصّل', 'فحص'),
    'R05': (f'{CATEGORY}-R05', 'عبارة مفتوحة تسمح بتوسيع النطاق', 'خطر'),
    'R06': (f'{CATEGORY}-R06', 'قبول العمل متروك لرضا العميل أو تقديره', 'خطر'),
}

def evaluate(d):
    r = {}
    # SCOPE-R01: «إذا خلا البند من أي عدد أو وصف قابل للقياس للمخرجات».
    #   قرار v3: الإحالة لملحق ما تلغي الخطر لأننا ما نشوف الملحق — يطلع معه R04.
    r['R01'] = d['has_count'] == 'لا' and d['named_items'] != 'ثلاثة أو أكثر'
    # SCOPE-R02: «إذا لم يرد أي معيار أو إجراء لاعتبار المخرجات مقبولة».
    #   ما يعتبر خطر إذا فيه معايير أو آلية فحص بمدة محددة. (رضا العميل له خطر لحاله: R06)
    r['R02'] = d['acceptance'] in ('غير مذكور', 'بعبارة عامة')
    # SCOPE-R03: «إذا خلا العقد من أي فقرة استثناء رغم اتساع الوصف».
    #   ما يعتبر خطر في العقود محددة النطاق ← يطلع بس مع R01.
    r['R03'] = d['exclusions'] == 'لا' and r['R01']
    r['R04'] = d['annex_ref'] == 'نعم'
    r['R05'] = d['open_ended'] == 'نعم'
    r['R06'] = d['acceptance'] == 'حسب رضا العميل أو تقديره'
    return r

RISK_EVIDENCE = {   # السؤال اللي يثبت كل خطر، أو None للخطر «الغياب»
    'R01': None,
    'R02': None,
    'R03': None,
    'R04': 'annex_ref',
    'R05': 'open_ended',
    'R06': 'acceptance',
}

# الربط بتاكسونومي حورية (bayyina_risk_taxonomy_template_v2_Horiyah)
TAXONOMY_IDS = {
    'named_items': 'SCOPE-F01',
    'has_count': 'SCOPE-F01',
    'exclusions': 'SCOPE-F02',
    'location': 'SCOPE-F03',
    'R01': 'SCOPE-R01',
    'R02': 'SCOPE-R02',
    'R03': 'SCOPE-R03',
    'R04': 'SCOPE-R04 (مقترح)',
    'R05': 'SCOPE-R05 (مقترح)',
    'R06': 'SCOPE-R06 (مقترح)',
}

assert set(RISKS) == set(RISK_EVIDENCE), 'كل خطر لازم يكون له سطر في RISK_EVIDENCE'
