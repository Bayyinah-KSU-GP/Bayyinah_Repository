"""CHG risk rules — converted from chg_experiment_v1.ipynb.

Change after conversion: CHG-R01 can fire from two questions, so its quote is taken from the question that made
it fire (revision_limit or extra_work). When the risk fires does not change.
"""
from extraction.chg.code.spec import CATEGORY

RISKS = {   # internal code: (risk ID, name, level)
    'R01': (f'{CATEGORY}-R01', 'تعديلات أو إضافات مجانية بلا حد', 'خطر'),
    'R02': (f'{CATEGORY}-R02', 'عدد جولات التعديل غير محدد', 'تنبيه'),
    'R03': (f'{CATEGORY}-R03', 'لا يوضح كيف يُعامل العمل الإضافي', 'تنبيه'),
    'R04': (f'{CATEGORY}-R04', 'تعديل العقد بقرار طرف واحد', 'خطر'),
}


def evaluate(d):
    """{internal code: fired} from the answer values."""
    r = {}
    r['R01'] = d['revision_limit'] == 'غير محدود صراحة' or d['extra_work'] == 'مجانًا أو ضمن الأجر الأصلي'
    r['R02'] = d['revision_limit'] == 'غير مذكور'
    r['R03'] = d['extra_work'] == 'غير مذكور'
    r['R04'] = d['amendment'] == 'بقرار طرف واحد'
    return r


RISK_EVIDENCE = {   # the question whose quote supports each risk, or None for an absence risk
    'R01': {'revision_limit': 'غير محدود صراحة', 'extra_work': 'مجانًا أو ضمن الأجر الأصلي'},
    'R02': None,
    'R03': None,
    'R04': 'amendment',
}

# Design notes:
# - R02 has no exception for hourly pay, and R03 none for a precisely defined scope: that information is in PAY
#   and SCOPE clauses (see the cross-clause risks, extraction/cross_clause).


assert set(RISKS) == set(RISK_EVIDENCE), 'every risk needs an entry in RISK_EVIDENCE'
