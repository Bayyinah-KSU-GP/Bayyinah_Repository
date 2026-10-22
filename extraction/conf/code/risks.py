"""CONF risk rules — converted from conf_experiment_v2.ipynb without changes (only print lines removed)."""
from extraction.conf.code.spec import CATEGORY  # noqa: F401  (used in the risk identifiers)

RISKS = {
 'R1': (f'{CATEGORY}-R1', 'التزام سرية على مقدم الخدمة وحده', 'تنبيه'),
 'R2': (f'{CATEGORY}-R2', 'استمرار السرية بعد انتهاء العقد دون حد زمني مذكور', 'تنبيه'),
 'R3': (f'{CATEGORY}-R3', 'حظر إفصاح صريح دون استثناء مذكور', 'تنبيه'),
}
def evaluate(d):
    disclosure = d.get('conf_disclosure') or []
    # التنبيهات تصف النصوص المتاحة، وليست أحكامًا قانونية أو تأكيدًا بعدم وجود بنود أخرى.
    return {
      'R1': d.get('conf_parties') == 'مقدم الخدمة فقط',
      'R2': d.get('conf_duration') == 'بعد انتهاء العقد دون مدة نهائية مذكورة',
      'R3': ('حظر صريح دون استثناء مذكور' in disclosure and
             not any(x in disclosure for x in ['موافقة خطية', 'لأغراض تنفيذ العقد', 'استثناء آخر منصوص عليه', 'غير واضح بسبب إحالة'])),
    }
RISK_EVIDENCE = {'R1': 'conf_parties', 'R2': 'conf_duration', 'R3': 'conf_disclosure'}
TAXONOMY_IDS = {}  # أضيفي أرقام التاكسونومي بعد اعتمادها
assert set(RISKS) == set(RISK_EVIDENCE)
