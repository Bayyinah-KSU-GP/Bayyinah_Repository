"""CLIENT risk rules — converted from client_experiment_v3.ipynb.

Change after conversion (22 Oct 2026): CLIENT-R1 takes its quote from whichever question is «التزام عام أو غير
محدد», so the interface shows the general wording. When the risk fires does not change.
"""
from extraction.client.code.spec import CATEGORY

RISKS = {   # internal code: (risk ID, name, level)
    'R1': (f'{CATEGORY}-R1', 'التزام العميل بتقديم المعلومات أو الدعم بصياغة عامة وغير محددة', 'تنبيه'),
    'R2': (f'{CATEGORY}-R2', 'اشتراط اعتماد العميل دون تحديد مهلة للرد', 'تنبيه'),
    'R3': (f'{CATEGORY}-R3', 'تحميل مقدم الخدمة تبعات التأخير رغم تأخر العميل', 'خطر'),
}


def evaluate(d):
    """{internal code: fired} from the answer values."""
    return {
        'R1': (d.get('client_information') == 'التزام عام أو غير محدد' or d.get('client_support') == 'التزام عام أو غير محدد'),
        'R2': d.get('client_approval') == 'اعتماد دون مهلة محددة',
        'R3': d.get('client_delay') == 'تحميل مقدم الخدمة تبعات التأخير رغم تأخر العميل',
    }


RISK_EVIDENCE = {   # the question whose quote supports each risk, or None for an absence risk
    'R1': {'client_information': 'التزام عام أو غير محدد', 'client_support': 'التزام عام أو غير محدد'},
    'R2': 'client_approval',
    'R3': 'client_delay',
}


assert set(RISKS) == set(RISK_EVIDENCE), 'every risk needs an entry in RISK_EVIDENCE'
