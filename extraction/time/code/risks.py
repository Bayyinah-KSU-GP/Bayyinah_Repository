"""TIME risk rules — converted from time_experiment_v1.ipynb.

Change after conversion: TIME-R02 is an absence risk (no extension when the client is late), so it has no quote;
before, the contract-term sentence was shown as its evidence and the clause was wrongly listed as concerning.
"""
from extraction.time.code.spec import CATEGORY

RISKS = {   # internal code: (risk ID, name, level)
    'R01': (f'{CATEGORY}-R01', 'موعد الإنجاز غير محدد', 'خطر'),
    'R02': (f'{CATEGORY}-R02', 'لا تمديد لمدة العقد عند تأخر العميل', 'خطر'),
    'R03': (f'{CATEGORY}-R03', 'تاريخ البدء غير مذكور', 'تنبيه'),
}


def evaluate(d):
    """{internal code: fired} from the answer values."""
    r = {}
    # R01: the completion date is general or not stated; not a risk for a continuous service with no final output.
    r['R01'] = (d['delivery'] in ('بعبارة عامة', 'غير مذكور')
                and d['delivery_count'] != 'لا يوجد تسليم (خدمة مستمرة أو متكررة)')
    # R02: the contract has a fixed term, more than one delivery or a continuous service, and no extension when
    # the client is late.
    r['R02'] = (d['term'] == 'نعم' and d['delivery_count'] != 'تسليم واحد'
                and not d['client_delay_extends'])
    r['R03'] = d['start'] == 'غير مذكور'
    return r


RISK_EVIDENCE = {   # the question whose quote supports each risk, or None for an absence risk
    'R01': None,
    'R02': None,
    'R03': None,
}


assert set(RISKS) == set(RISK_EVIDENCE), 'every risk needs an entry in RISK_EVIDENCE'
