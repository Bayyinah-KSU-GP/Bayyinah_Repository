"""REL risk rules — converted from rel_experiment_v2.ipynb without changes."""
from extraction.rel.code.spec import CATEGORY

RISKS = {   # internal code: (risk ID, name, level)
    'R1': (f'{CATEGORY}-R1', 'وصف العلاقة صراحة بأنها علاقة عمل أو توظيف', 'تنبيه'),
    'R2': (f'{CATEGORY}-R2', 'منح مقدم الخدمة صلاحية صريحة لإلزام العميل', 'تنبيه'),
    'R3': (f'{CATEGORY}-R3', 'فرض حصرية أو منع العمل لعملاء آخرين', 'تنبيه'),
}


def evaluate(d):
    """{internal code: fired} from the answer values."""
    return {
        'R1': d.get('rel_status') == 'علاقة عمل أو توظيف',
        'R2': d.get('rel_authority') == 'صلاحية صريحة',
        'R3': d.get('rel_exclusivity') == 'حصرية أو منع صريح',
    }


RISK_EVIDENCE = {   # the question whose quote supports each risk, or None for an absence risk
    'R1': 'rel_status',
    'R2': 'rel_authority',
    'R3': 'rel_exclusivity',
}


assert set(RISKS) == set(RISK_EVIDENCE), 'every risk needs an entry in RISK_EVIDENCE'
