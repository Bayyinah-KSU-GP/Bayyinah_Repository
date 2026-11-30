"""LAW risk rules — converted from law_experiment_v1.ipynb.

Change after conversion: LAW-R02 can fire from the governing law or from a foreign forum, and LAW-R03 from no
forum or from open options, so each takes its quote from the answer that made it fire (none when nothing is
stated). When the risks fire does not change.
"""
from extraction.law.code.spec import CATEGORY

RISKS = {   # internal code: (risk ID, name, level)
    'R01': (f'{CATEGORY}-R01', 'القانون الحاكم غير مذكور', 'تنبيه'),
    'R02': (f'{CATEGORY}-R02', 'القانون أو الجهة المختصة أجنبية', 'خطر'),
    'R03': (f'{CATEGORY}-R03', 'الجهة المختصة غير محددة أو غير محسومة', 'تنبيه'),
}


def evaluate(d):
    """{internal code: fired} from the answer values."""
    f = d['forum'] or []
    r = {}
    r['R01'] = d['governing_law'] == 'غير مذكور'
    r['R02'] = d['governing_law'] == 'قانون دولة أخرى' or 'محاكم أو جهات خارج المملكة' in f
    # R03: no forum at all, or forums offered as options that were not settled
    r['R03'] = (not f) or 'خيارات غير محسومة' in f
    return r


RISK_EVIDENCE = {   # the question whose quote supports each risk, or None for an absence risk
    'R01': None,
    'R02': {'governing_law': 'قانون دولة أخرى', 'forum': 'محاكم أو جهات خارج المملكة'},
    'R03': {'forum': 'خيارات غير محسومة'},
}

# Design notes:
# - A contract with no LAW clause is not extracted here; a missing category is reported from the classification.
# - The R01 exception «both parties and performance in the Kingdom» needs other categories and is not applied.


assert set(RISKS) == set(RISK_EVIDENCE), 'every risk needs an entry in RISK_EVIDENCE'
