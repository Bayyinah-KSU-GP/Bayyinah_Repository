"""COPY risk rules — the legal review's conditions on the answers to the questions in spec.py.

Each risk has a trigger question and an exception question: it fires when the trigger is «نعم» and the exception
is not.
"""
from extraction.copy.code.spec import CATEGORY

RISKS = {   # internal code: (risk ID, name, level)
    'R01': (f'{CATEGORY}-R01', 'وجود لغتين معتمدتين أو أكثر دون تحديد اللغة التي تسود عند التعارض', 'تنبيه'),
    'R02': (f'{CATEGORY}-R02', 'سماح صريح باعتماد نسخ مختلفة المحتوى أو الالتزامات دون توحيد النص', 'خطر'),
    'R03': (f'{CATEGORY}-R03', 'سماح صريح بتعديل أو استبدال نسخة العقد بعد التوقيع دون موافقة جميع الأطراف', 'خطر'),
}


def evaluate(d):
    """{internal code: fired} from the answer values."""
    return {
        'R01': d.get('approved_multiple_languages') == 'نعم' and d.get('language_priority_specified') != 'نعم',
        'R02': d.get('different_copies_allowed') == 'نعم' and d.get('copies_must_match') != 'نعم',
        'R03': d.get('post_signature_change_allowed') == 'نعم' and d.get('all_parties_approval_required') != 'نعم',
    }


RISK_EVIDENCE = {   # the question whose quote supports each risk, or None for an absence risk
    'R01': 'approved_multiple_languages',
    'R02': 'different_copies_allowed',
    'R03': 'post_signature_change_allowed',
}


assert set(RISKS) == set(RISK_EVIDENCE), 'every risk needs an entry in RISK_EVIDENCE'
