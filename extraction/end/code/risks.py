"""END risk rules — converted from end_experiment.ipynb without changes (only print lines removed).

One change after conversion: END-R02 is a warning (تنبيه), not a risk, to match the taxonomy (decided with the team,
21 Oct 2026). The rule itself is unchanged.
"""
from extraction.end.code.spec import CATEGORY  # noqa: F401  (used in the risk identifiers)

# قواعد أخطار END
RISKS = {
    'R1': ('END-R01', 'إنهاء فوري دون دفع مستحقات العمل المنجز', 'خطر'),
    'R2': ('END-R02', 'غياب مدة إشعار محددة للإنهاء العادي', 'تنبيه'),
    'R3': ('END-R03', 'عدم التمييز بين الإنهاء لسبب ودون سبب', 'تنبيه'),
}

def evaluate(d):
    reasons = set(d.get('termination_reasons') or [])
    cases = set(d.get('immediate_cases') or [])

    # R01: إنهاء فوري صريح مع إسقاط مستحقات العمل المنجز
    immediate = d.get('immediate_termination') == 'نعم'
    unpaid = d.get('earned_payment') == 'لا تُدفع المستحقات'
    r1 = immediate and unpaid

    # R02: إنهاء عادي دون تحديد عدد أيام الإشعار
    ordinary = 'دون سبب' in reasons
    days = d.get('ordinary_notice_days')
    r2 = ordinary and days is None

    # R03: ذكر الإنهاء بسبب الإخلال ودون سبب، دون تمييز واضح
    both = 'بسبب إخلال' in reasons and 'دون سبب' in reasons
    distinction = d.get('termination_distinction')
    r3 = both and distinction in ('لا', 'لا، لا تختلف', 'غير واضح')

    return {'R1': r1, 'R2': r2, 'R3': r3}


RISK_EVIDENCE = {
    'R1': 'earned_payment',
    'R2': None,
    'R3': None,
}

TAXONOMY_IDS = {
    'ordinary_notice_days': 'END-F01',
    'earned_payment': 'END-F02',
    'R1': 'END-R01',
    'R2': 'END-R02',
    'R3': 'END-R03',
}

assert set(RISKS) == set(RISK_EVIDENCE)
