"""CONF risk rules — converted from conf_experiment_v2.ipynb without changes.

The warnings describe the clauses that were read; they are not legal judgments and do not confirm that the
contract has no other clauses on the subject.
"""
from extraction.conf.code.spec import CATEGORY

RISKS = {   # internal code: (risk ID, name, level)
    'R1': (f'{CATEGORY}-R1', 'التزام سرية على مقدم الخدمة وحده', 'تنبيه'),
    'R2': (f'{CATEGORY}-R2', 'استمرار السرية بعد انتهاء العقد دون حد زمني مذكور', 'تنبيه'),
    'R3': (f'{CATEGORY}-R3', 'حظر إفصاح صريح دون استثناء مذكور', 'تنبيه'),
}


def evaluate(d):
    """{internal code: fired} from the answer values."""
    disclosure = d.get('conf_disclosure') or []
    return {
        'R1': d.get('conf_parties') == 'مقدم الخدمة فقط',
        'R2': d.get('conf_duration') == 'بعد انتهاء العقد دون مدة نهائية مذكورة',
        'R3': ('حظر صريح دون استثناء مذكور' in disclosure and
               not any(x in disclosure for x in ['موافقة خطية', 'لأغراض تنفيذ العقد', 'استثناء آخر منصوص عليه', 'غير واضح بسبب إحالة'])),
    }


RISK_EVIDENCE = {   # the question whose quote supports each risk, or None for an absence risk
    'R1': 'conf_parties',
    'R2': 'conf_duration',
    'R3': 'conf_disclosure',
}


assert set(RISKS) == set(RISK_EVIDENCE), 'every risk needs an entry in RISK_EVIDENCE'
