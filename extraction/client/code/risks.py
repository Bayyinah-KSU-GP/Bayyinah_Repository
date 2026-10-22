"""CLIENT risk rules — converted from client_experiment_v3.ipynb without changes (only print lines removed)."""
from extraction.client.code.spec import CATEGORY  # noqa: F401  (used in the risk identifiers)

RISKS = {
    'R1': (f'{CATEGORY}-R1', 'التزام العميل بتقديم المعلومات أو الدعم بصياغة عامة وغير محددة', 'تنبيه'),
    'R2': (f'{CATEGORY}-R2', 'اشتراط اعتماد العميل دون تحديد مهلة للرد', 'تنبيه'),
    'R3': (f'{CATEGORY}-R3', 'تحميل مقدم الخدمة تبعات التأخير رغم تأخر العميل', 'خطر'),
}

def evaluate(d):
    return {
        'R1': (d.get('client_information') == 'التزام عام أو غير محدد' or d.get('client_support') == 'التزام عام أو غير محدد'),
        'R2': d.get('client_approval') == 'اعتماد دون مهلة محددة',
        'R3': d.get('client_delay') == 'تحميل مقدم الخدمة تبعات التأخير رغم تأخر العميل',
    }

RISK_EVIDENCE = {
    # changed after conversion (22 Oct 2026): the quote comes from whichever question is «عام أو غير محدد»,
    # so the interface shows the general wording instead of «no text». When the risk fires does not change.
    'R1': {'client_information': 'التزام عام أو غير محدد', 'client_support': 'التزام عام أو غير محدد'},
    'R2': 'client_approval',
    'R3': 'client_delay',
}

TAXONOMY_IDS = {}  # تضاف المعرفات بعد مطابقتها مع التاكسونومي المعتمد

assert set(RISKS) == set(RISK_EVIDENCE), 'كل خطر لازم يكون له سطر في RISK_EVIDENCE'
