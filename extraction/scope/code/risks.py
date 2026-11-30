"""SCOPE risk rules — converted from scope_experiment_v1.ipynb without changes.

SCOPE-R01 to R03 follow the risk taxonomy; R04 to R06 were added in the experiment and approved in the legal review.
"""
from extraction.scope.code.spec import CATEGORY

RISKS = {   # internal code: (risk ID, name, level)
    'R01': (f'{CATEGORY}-R01', 'نطاق عمل مفتوح غير محدد', 'خطر'),
    'R02': (f'{CATEGORY}-R02', 'غياب تعريف «الانتهاء/القبول»', 'خطر'),
    'R03': (f'{CATEGORY}-R03', 'غياب بند «ما لا يشمله العمل»', 'خطر'),
    'R04': (f'{CATEGORY}-R04', 'النطاق محال لملحق — تأكد إنه مرفق ومفصّل', 'فحص'),
    'R05': (f'{CATEGORY}-R05', 'عبارة مفتوحة تسمح بتوسيع النطاق', 'خطر'),
    'R06': (f'{CATEGORY}-R06', 'قبول العمل متروك لرضا العميل أو تقديره', 'خطر'),
}


def evaluate(d):
    """{internal code: fired} from the answer values."""
    r = {}
    # R01: no number or measurable description of the outputs. A reference to an annex does not remove the risk,
    # because the annex is not read; R04 is raised with it.
    r['R01'] = d['has_count'] == 'لا' and d['named_items'] != 'ثلاثة أو أكثر'
    # R02: no criterion or procedure for accepting the work. Acceptance at the client's discretion is R06.
    r['R02'] = d['acceptance'] in ('غير مذكور', 'بعبارة عامة')
    # R03: no exclusions while the scope is broad (raised only with R01).
    r['R03'] = d['exclusions'] == 'لا' and r['R01']
    r['R04'] = d['annex_ref'] == 'نعم'
    r['R05'] = d['open_ended'] == 'نعم'
    r['R06'] = d['acceptance'] == 'حسب رضا العميل أو تقديره'
    return r


RISK_EVIDENCE = {   # the question whose quote supports each risk, or None for an absence risk
    'R01': None,
    'R02': None,
    'R03': None,
    'R04': 'annex_ref',
    'R05': 'open_ended',
    'R06': 'acceptance',
}


assert set(RISKS) == set(RISK_EVIDENCE), 'every risk needs an entry in RISK_EVIDENCE'
