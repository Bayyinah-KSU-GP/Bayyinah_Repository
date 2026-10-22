"""REL risk rules — converted from rel_experiment_v2.ipynb without changes (only print lines removed)."""
from extraction.rel.code.spec import CATEGORY  # noqa: F401  (used in the risk identifiers)

RISKS = {
    'R1': (f'{CATEGORY}-R1', 'وصف العلاقة صراحة بأنها علاقة عمل أو توظيف', 'تنبيه'),
    'R2': (f'{CATEGORY}-R2', 'منح مقدم الخدمة صلاحية صريحة لإلزام العميل', 'تنبيه'),
    'R3': (f'{CATEGORY}-R3', 'فرض حصرية أو منع العمل لعملاء آخرين', 'تنبيه'),
}

def evaluate(d):
    return {
        'R1': d.get('rel_status') == 'علاقة عمل أو توظيف',
        'R2': d.get('rel_authority') == 'صلاحية صريحة',
        'R3': d.get('rel_exclusivity') == 'حصرية أو منع صريح',
    }

RISK_EVIDENCE = {
    'R1': 'rel_status',
    'R2': 'rel_authority',
    'R3': 'rel_exclusivity',
}

# اربطي المعرفات بأرقام التاكسونومي بعد مراجعة الفريق.
TAXONOMY_IDS = {}

assert set(RISKS) == set(RISK_EVIDENCE), 'كل خطر لازم يكون له سطر في RISK_EVIDENCE'
