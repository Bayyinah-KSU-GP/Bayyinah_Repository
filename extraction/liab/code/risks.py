"""LIAB risk rules — the legal review's conditions on the answers to the questions in spec.py."""
from extraction.liab.code.spec import CATEGORY

RISKS = {   # internal code: (risk ID, name, level)
    'R01': (f'{CATEGORY}-R01', 'نص صريح على إسقاط التعويض عند إنهاء العقد أو الإخلال، دون تقييد واضح لنطاقه', 'خطر'),
    'R02': (f'{CATEGORY}-R02', 'اشتراط تقديم المطالبة بالأضرار خلال مهلة قصيرة لا تتجاوز سبعة أيام', 'تنبيه'),
    'R03': (f'{CATEGORY}-R03', 'سقوط حق المطالبة بالتعويض بسبب عدم تقديم المطالبة خلال مهلة محددة', 'خطر'),
}

MAX_CLAIM_DAYS = 7   # R02: a claim period of this many days or fewer is short (legal review)


def evaluate(d):
    """{internal code: fired} from the answer values."""
    days = d.get('damage_claim_deadline_days')
    return {
        # R01: compensation is waived on termination or breach, and the waiver is not clearly limited
        'R01': (d.get('compensation_waiver_on_termination_or_breach') == 'نعم'
                and d.get('waiver_scope_clearly_limited') != 'نعم'),
        # R02: damage claims must be filed within seven days or less
        'R02': days is not None and 0 < days <= MAX_CLAIM_DAYS,
        # R03: the right to compensation is lost when a claim is not filed in time
        'R03': d.get('compensation_right_forfeited_on_late_claim') == 'نعم',
    }


RISK_EVIDENCE = {   # the question whose quote supports each risk, or None for an absence risk
    'R01': 'compensation_waiver_on_termination_or_breach',
    'R02': 'damage_claim_deadline_days',
    'R03': 'compensation_right_forfeited_on_late_claim',
}


assert set(RISKS) == set(RISK_EVIDENCE), 'every risk needs an entry in RISK_EVIDENCE'
