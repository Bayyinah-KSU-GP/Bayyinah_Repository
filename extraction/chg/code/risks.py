"""CHG risk rules — converted from chg_experiment.ipynb without changes (only print lines removed)."""
from extraction.chg.code.spec import CATEGORY  # noqa: F401  (used in the risk identifiers)

RISKS = {   # الرمز الداخلي: (المعرّف الثابت، الاسم، النوع)
    'R01': (f'{CATEGORY}-R01', 'تعديلات أو إضافات مجانية بلا حد', 'خطر'),
    'R02': (f'{CATEGORY}-R02', 'عدد جولات التعديل غير محدد', 'تنبيه'),
    'R03': (f'{CATEGORY}-R03', 'لا يوضح كيف يُعامل العمل الإضافي', 'تنبيه'),
    'R04': (f'{CATEGORY}-R04', 'تعديل العقد بقرار طرف واحد', 'خطر'),
}

def evaluate(d):
    r = {}
    r['R01'] = d['revision_limit'] == 'غير محدود صراحة' or d['extra_work'] == 'مجانًا أو ضمن الأجر الأصلي'
    r['R02'] = d['revision_limit'] == 'غير مذكور'
    r['R03'] = d['extra_work'] == 'غير مذكور'
    r['R04'] = d['amendment'] == 'بقرار طرف واحد'
    return r

RISK_EVIDENCE = {   # السؤال اللي يثبت كل خطر، أو None للخطر «الغياب»
    'R01': 'revision_limit',   # ⚠ إذا طلع بسبب extra_work، الدليل هناك — راجعي «يحتاج مراجعة»
    'R02': None,
    'R03': None,
    'R04': 'amendment',
}

# ملاحظات تصميم:
# - R02 ما له استثناء «الأجر بالساعة» لأن طريقة الأجر في بنود PAY ← خطر بين فئتين لاحقًا.
# - R03 ما له استثناء «النطاق محدد بدقة» لأنه في بنود SCOPE ← خطر بين فئتين لاحقًا.

TAXONOMY_IDS = {   # التاكسونومي مسودة — يُعبّأ لما تعتمد الأرقام
}

assert set(RISKS) == set(RISK_EVIDENCE), 'كل خطر لازم يكون له سطر في RISK_EVIDENCE'
