"""IP risk rules — converted from ip_experiment_v2.ipynb without changes.

The warnings describe the clauses that were read; they do not confirm that the whole contract has no exception.
"""
from extraction.ip.code.spec import CATEGORY

RISKS = {   # internal code: (risk ID, name, level)
    'R1': (f'{CATEGORY}-R1', 'انتقال ملكية المخرجات للعميل دون اشتراط سداد صريح', 'تنبيه'),
    'R2': (f'{CATEGORY}-R2', 'نقل ملكية المخرجات للعميل دون استثناء صريح للحقوق السابقة في البنود المتاحة', 'فحص'),
    'R3': (f'{CATEGORY}-R3', 'المنع الصريح من عرض المخرجات في معرض الأعمال (Portfolio)', 'تنبيه'),
}


def evaluate(d):
    """{internal code: fired} from the answer values."""
    owner = d.get('ip_owner')
    transfer = d.get('ip_transfer')
    portfolio = d.get('ip_portfolio')
    restrictions = d.get('ip_restrictions') or []
    if not isinstance(restrictions, list):
        restrictions = []
    client_transfer = owner == 'العميل'
    prior_rights = any(x in restrictions for x in ['الاحتفاظ بالحقوق السابقة لأصحابها', 'بقاء الأدوات أو المكتبات وفق تراخيصها الأصلية'])
    return {
        'R1': client_transfer and transfer in ['انتقال دون شرط مذكور', 'بعد الوفاء بكافة الالتزامات دون اشتراط سداد صريح'],
        'R2': client_transfer and transfer != 'لا يوجد نقل صريح' and not prior_rights,
        'R3': portfolio == 'ممنوع صراحة',
    }


RISK_EVIDENCE = {   # the question whose quote supports each risk, or None for an absence risk
    'R1': 'ip_transfer',
    'R2': 'ip_owner',
    'R3': 'ip_portfolio',
}


assert set(RISKS) == set(RISK_EVIDENCE), 'every risk needs an entry in RISK_EVIDENCE'
