"""END risk rules — converted from end_experiment_v1.ipynb.

Change after conversion: END-R02 is a warning (تنبيه), not a risk, to match the taxonomy (decided with the team,
21 Oct 2026). The rule itself is unchanged.
"""

RISKS = {   # internal code: (risk ID, name, level)
    'R1': ('END-R01', 'إنهاء فوري دون دفع مستحقات العمل المنجز', 'خطر'),
    'R2': ('END-R02', 'غياب مدة إشعار محددة للإنهاء العادي', 'تنبيه'),
    'R3': ('END-R03', 'عدم التمييز بين الإنهاء لسبب ودون سبب', 'تنبيه'),
}


def evaluate(d):
    """{internal code: fired} from the answer values."""
    reasons = set(d.get('termination_reasons') or [])

    # R1: explicit immediate termination, and the pay for the work done is not paid
    immediate = d.get('immediate_termination') == 'نعم'
    unpaid = d.get('earned_payment') == 'لا تُدفع المستحقات'
    r1 = immediate and unpaid

    # R2: termination without cause with no notice period in days
    ordinary = 'دون سبب' in reasons
    days = d.get('ordinary_notice_days')
    r2 = ordinary and days is None

    # R3: termination for breach and without cause are both stated, with no clear difference between them
    both = 'بسبب إخلال' in reasons and 'دون سبب' in reasons
    distinction = d.get('termination_distinction')
    r3 = both and distinction in ('لا', 'لا، لا تختلف', 'غير واضح')

    return {'R1': r1, 'R2': r2, 'R3': r3}


RISK_EVIDENCE = {   # the question whose quote supports each risk, or None for an absence risk
    'R1': 'earned_payment',
    'R2': None,
    'R3': None,
}


assert set(RISKS) == set(RISK_EVIDENCE), 'every risk needs an entry in RISK_EVIDENCE'
