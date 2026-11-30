"""DISP risk rules — the conditions disp_experiment_v2.ipynb used to build the reference risks from the reference
answers, on the answers to the questions in spec.py.
"""
from extraction.disp.code.spec import CATEGORY

RISKS = {   # internal code: (risk ID, name, level)
    'R01': (f'{CATEGORY}-R01', 'عدم تحديد جهة ملزمة للفصل في النزاع بعد تعذر التسوية الودية', 'تنبيه'),
    'R02': (f'{CATEGORY}-R02', 'طرح التحكيم مسارًا للفصل دون تحديد مؤسسة التحكيم أو آلية تشكيل هيئة التحكيم', 'تنبيه'),
    'R03': (f'{CATEGORY}-R03', 'ترك الاختيار بين القضاء والتحكيم بدائل غير محسومة في النص النهائي', 'تنبيه'),
}


def evaluate(d):
    """{internal code: fired} from the answer values."""
    forum = d.get('dispute_forum') or 'غير مذكور'
    unresolved = d.get('forum_selection') == 'بدائل غير محسومة'
    return {
        # R01: no forum stated for disputes that amicable settlement does not resolve
        'R01': forum == 'غير مذكور',
        # R02: arbitration is one of the open options, and no institution or way to form the tribunal is given
        'R02': 'التحكيم' in forum and d.get('arbitration_institution') != 'محددة' and unresolved,
        # R03: the choice between courts and arbitration is left open
        'R03': unresolved,
    }


RISK_EVIDENCE = {   # the question whose quote supports each risk, or None for an absence risk
    'R01': None,
    'R02': 'dispute_forum',
    'R03': 'forum_selection',
}


assert set(RISKS) == set(RISK_EVIDENCE), 'every risk needs an entry in RISK_EVIDENCE'
