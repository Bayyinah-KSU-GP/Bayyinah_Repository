"""DISP risk rules: the rules disp_experiment_v2.ipynb used to build the reference risks from the reference answers.

In the notebook the model decided the risks; the reference risks were computed with exactly these conditions,
so the rules reproduce what the notebook evaluated against. Levels follow the taxonomy (all three are warnings).
"""
from extraction.common.evidence import norm

RISKS = {   # code: (id, name, kind)
    'R01': ('DISP-R01', 'عدم تحديد جهة ملزمة للفصل في النزاع بعد تعذر التسوية الودية', 'تنبيه'),
    'R02': ('DISP-R02', 'طرح التحكيم مسارًا للفصل دون تحديد مؤسسة التحكيم أو آلية تشكيل هيئة التحكيم', 'تنبيه'),
    'R03': ('DISP-R03', 'ترك الاختيار بين القضاء والتحكيم بدائل غير محسومة في النص النهائي', 'تنبيه'),
}
NOT_STATED = norm('غير مذكور')


def _v(d, k):
    return norm(d.get(k) or 'غير مذكور')


def evaluate(d):
    forum, selection, institution = _v(d, 'dispute_forum'), _v(d, 'forum_selection'), _v(d, 'arbitration_institution')
    return {
        'R01': forum == NOT_STATED,
        'R02': norm('التحكيم') in forum and institution == NOT_STATED and selection == norm('بدائل غير محسومة'),
        'R03': selection == norm('بدائل غير محسومة'),
    }


RISK_EVIDENCE = {   # the field whose quote supports the risk, or None for an absence risk
    'R01': None,
    'R02': 'dispute_forum',
    'R03': 'forum_selection',
}
assert set(RISKS) == set(RISK_EVIDENCE)
