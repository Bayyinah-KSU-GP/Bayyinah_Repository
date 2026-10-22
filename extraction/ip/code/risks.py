"""IP risk rules — converted from ip_experiment_v2.ipynb without changes (only print lines removed)."""
from extraction.ip.code.spec import CATEGORY  # noqa: F401  (used in the risk identifiers)

RISKS = {
 'R1': (f'{CATEGORY}-R1', 'انتقال ملكية المخرجات للعميل دون اشتراط سداد صريح', 'تنبيه'),
 'R2': (f'{CATEGORY}-R2', 'نقل ملكية المخرجات للعميل دون استثناء صريح للحقوق السابقة في البنود المتاحة', 'فحص'),
 'R3': (f'{CATEGORY}-R3', 'المنع الصريح من عرض المخرجات في معرض الأعمال (Portfolio)', 'تنبيه'),
}
def evaluate(d):
    owner = d.get('ip_owner')
    transfer = d.get('ip_transfer')
    portfolio = d.get('ip_portfolio')
    restrictions = d.get('ip_restrictions') or []
    if not isinstance(restrictions, list): restrictions = []
    client_transfer = owner == 'العميل'
    prior_rights = any(x in restrictions for x in ['الاحتفاظ بالحقوق السابقة لأصحابها', 'بقاء الأدوات أو المكتبات وفق تراخيصها الأصلية'])
    return {
      'R1': client_transfer and transfer in ['انتقال دون شرط مذكور', 'بعد الوفاء بكافة الالتزامات دون اشتراط سداد صريح'],
      'R2': client_transfer and transfer != 'لا يوجد نقل صريح' and not prior_rights,
      'R3': portfolio == 'ممنوع صراحة',
    }
# هذه تنبيهات مبنية على البنود المعروضة، ولا تثبت أن العقد الكامل يخلو من استثناءات.
RISK_EVIDENCE = {'R1': 'ip_transfer', 'R2': 'ip_owner', 'R3': 'ip_portfolio'}
TAXONOMY_IDS = {'ip_transfer':'IP-F01', 'ip_portfolio':'IP-F02', 'R1':'IP-R01', 'R3':'IP-R02', 'R2':'IP-R03'}  # تملأ بعد اعتماد الربط مع التاكسونومي
assert set(RISKS) == set(RISK_EVIDENCE)
