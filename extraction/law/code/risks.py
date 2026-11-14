"""LAW risk rules — converted from law_experiment.ipynb without changes (only print lines removed)."""
from extraction.law.code.spec import CATEGORY  # noqa: F401  (used in the risk identifiers)

RISKS = {   # الرمز الداخلي: (المعرّف الثابت، الاسم، النوع)
    'R01': (f'{CATEGORY}-R01', 'القانون الحاكم غير مذكور', 'تنبيه'),
    'R02': (f'{CATEGORY}-R02', 'القانون أو الجهة المختصة أجنبية', 'خطر'),
    'R03': (f'{CATEGORY}-R03', 'الجهة المختصة غير محددة أو غير محسومة', 'تنبيه'),
}

def evaluate(d):
    f = d['forum'] or []
    r = {}
    r['R01'] = d['governing_law'] == 'غير مذكور'
    r['R02'] = d['governing_law'] == 'قانون دولة أخرى' or 'محاكم أو جهات خارج المملكة' in f
    # غير محددة = ما فيه جهة، أو الجهات خيارات ما انحسمت
    r['R03'] = (not f) or 'خيارات غير محسومة' in f
    return r

RISK_EVIDENCE = {   # السؤال اللي يثبت كل خطر، أو None للخطر «الغياب»
    'R01': None,
    'R02': 'governing_law',   # ⚠ إذا طلع بسبب forum، الدليل هناك — راجعي «يحتاج مراجعة»
    'R03': None,
}

# ملاحظات تصميم:
# - التجربة تشتغل على العقود اللي فيها بنود LAW بس. العقد اللي ما فيه ولا بند LAW ما يدخل،
#   فاكتشاف «غياب الفئة كاملة» يعتمد على المصنّف، مو على هالتجربة.
# - استثناء «الطرفين والتنفيذ داخل المملكة» لـ R01 يحتاج معلومات من فئات ثانية ← ما انطبق هنا.

TAXONOMY_IDS = {   # التاكسونومي مسودة — يُعبّأ لما تعتمد الأرقام
}

assert set(RISKS) == set(RISK_EVIDENCE), 'كل خطر لازم يكون له سطر في RISK_EVIDENCE'
