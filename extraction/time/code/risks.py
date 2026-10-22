"""TIME risk rules — converted from time_experiment.ipynb without changes (only print lines removed)."""
from extraction.time.code.spec import CATEGORY  # noqa: F401  (used in the risk identifiers)

RISKS = {   # الرمز الداخلي: (المعرّف الثابت، الاسم، النوع)
    'R01': (f'{CATEGORY}-R01', 'موعد الإنجاز غير محدد', 'خطر'),
    'R02': (f'{CATEGORY}-R02', 'لا تمديد لمدة العقد عند تأخر العميل', 'خطر'),
    'R03': (f'{CATEGORY}-R03', 'تاريخ البدء غير مذكور', 'تنبيه'),
}

def evaluate(d):
    r = {}
    # موعد الإنجاز بعبارة عامة أو غير مذكور — ما يعتبر خطر للخدمات المستمرة بلا مخرج نهائي.
    r['R01'] = (d['delivery'] in ('بعبارة عامة', 'غير مذكور')
                and d['delivery_count'] != 'لا يوجد تسليم (خدمة مستمرة أو متكررة)')
    # للعقد مدة ثابتة، وفيه أكثر من تسليم أو خدمة مستمرة، وما فيه أي تمديد عند تأخر العميل.
    r['R02'] = (d['term'] == 'نعم' and d['delivery_count'] != 'تسليم واحد'
                and not d['client_delay_extends'])
    r['R03'] = d['start'] == 'غير مذكور'
    return r

RISK_EVIDENCE = {   # السؤال اللي يثبت كل خطر، أو None للخطر «الغياب»
    'R01': None,
    'R02': 'term',
    'R03': None,
}

# «تأخر العميل في المدخلات لا يوقف عداد المدة» يحتاج بنود CLIENT مع TIME ← خطر بين فئتين، ينبني بعد CLIENT.

TAXONOMY_IDS = {   # التاكسونومي مسودة — يُعبّأ لما تعتمد الأرقام
}

assert set(RISKS) == set(RISK_EVIDENCE), 'كل خطر لازم يكون له سطر في RISK_EVIDENCE'
