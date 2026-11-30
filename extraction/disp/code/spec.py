"""DISP questions — disp_experiment_v2.ipynb questions; the arbitration institution is asked as «محددة / غير مذكور»
for DISP-R02, with its name as a separate question, and the notebook's instructions are the notes of their questions.

In the notebook the model also decided the risks; here the model answers the questions and risks.py decides them.
"""
CATEGORY = 'DISP'
VERSION = 'v2'
MODEL = None  # None = the application default (BAYYINAH_LLM_MODEL)

# Questions on how disputes are settled: amicable settlement, then courts or arbitration.
# Elsewhere: the governing law and the competent courts (LAW).
SPEC = [
    ('dispute_forum', 'ما الجهة أو الوسيلة المحددة للفصل في النزاع؟', 'اختيار',
        ['القضاء', 'التحكيم', 'القضاء والتحكيم', 'القضاء أو التحكيم', 'القضاء أو التحكيم باتفاق لاحق', 'غير مذكور']),
    ('forum_selection', 'هل حُسم مسار الفصل في النزاع أم تُركت بدائل أو شروط؟', 'اختيار',
        ['محسوم', 'بدائل غير محسومة', 'مشروط باتفاق لاحق', 'غير مذكور']),
    ('amicable_resolution', 'هل ينص البند على محاولة التسوية الودية قبل التصعيد؟', 'اختيار', ['نعم', 'غير مذكور']),
    ('amicable_deadline', 'ما المهلة المحددة للتسوية الودية؟', 'نص', None),
    ('court_city', 'ما المدينة المحددة للاختصاص القضائي؟', 'نص', None),
    ('arbitration_institution', 'هل يحدد البند مؤسسة التحكيم أو آلية تشكيل هيئة التحكيم؟', 'اختيار', ['محددة', 'غير مذكور']),
    ('arbitration_institution_name', 'ما مؤسسة التحكيم المذكورة؟', 'نص', None),
]

NOTES = {
    'dispute_forum': 'لا تخلط بين جهة الفصل في النزاع والوساطة أو التسوية الودية. «غير مذكور» إذا النص لا يحدد جهة للفصل.',
    'forum_selection': 'فرّق بين مسار حُسم نهائيًا، وبين خيارات تحكيم/قضاء لم يحدد أيها المختار، وبين التحكيم المشروط باتفاق لاحق. لا تعتبر اتفاق التحكيم اللاحق بديلًا غير محسوم.',
    'amicable_resolution': 'عبارات مثل «تعذر حله وديًا» و«فشل الحل الودي» تدل على وجود محاولة تسوية ودية قبل التصعيد.',
    'amicable_deadline': 'اذكر المدة مع وحدتها كما وردت (مثل: 15 يومًا، 30 يوم عمل). «غير مذكور» إذا ما فيه.',
    'court_city': 'لا تستنتج المدينة من القانون العام أو العرف. «غير مذكور» إذا ما فيه.',
    'arbitration_institution': '«محددة» إذا ذُكرت مؤسسة تحكيم أو طريقة تشكيل هيئة التحكيم. لا تستنتجها من القانون العام أو العرف.',
    'arbitration_institution_name': 'اسم المؤسسة كما ورد. «غير مذكور» إذا ما فيه.',
}

ITEMS_NAME = 'items'   # name of the list answer when there are item. questions

RULES_TXT = f'''أنت تستخرج معلومات من بنود فئة «{CATEGORY}» لعقد خدمات سعودي واحد. البنود مرسلة مع بعض، وقبل كل بند رقمه بين قوسين مربعين مثل [X-001].
القواعد العامة:
1. أجب من النص المرسل فقط. لا تفترض شيئًا من معرفتك ولا مما قد يكون في بنود غير مرسلة.
2. «مقدم الخدمة» هو الطرف الذي ينفذ العمل ويستلم المال (قد يُسمى الطرف الأول أو الثاني أو باسم مهنته). «العميل» هو الطرف الذي يدفع.
3. لكل معلومة: انسخ في evidence العبارة التي بنيت عليها جوابك من النص حرفيًا كما هي بدون أي تعديل، من بند واحد إن أمكن، واكتب في clause رقم البند الذي جاءت منه. إذا كانت المعلومة غير موجودة اترك evidence و clause فارغين.
4. إذا لم يذكر النص المعلومة اختر «غير مذكور/غير مذكورة» أو «لا» أو «لا ينطبق» حسب خيارات السؤال، أو اترك الرقم null.
5. لا تكتب رقم أي حساب بنكي أو آيبان أو هوية في أي خانة أبدًا.
'''

# ---- request and schema built from the questions above ----
GEN = [s for s in SPEC if not s[0].startswith('item.')]
ITM = [s for s in SPEC if s[0].startswith('item.')]
def vtype(t, o):
    if t == 'اختيار': return {"type": "string", "enum": o}
    if t == 'اختيار متعدد': return {"type": "array", "items": {"type": "string", "enum": o}}
    if t == 'رقم': return {"type": ["number", "null"]}
    return {"type": "string"}
def obj(props): return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}
props = {k: obj({"value": vtype(t, o), "evidence": {"type": "string"}, "clause": {"type": "string"}}) for k, q, t, o in GEN}
if ITM:
    ip = {"clause": {"type": "string"}, "evidence": {"type": "string"}}
    for k, q, t, o in ITM: ip[k.split('.', 1)[1]] = vtype(t, o)
    props[ITEMS_NAME] = {"type": "array", "items": obj(ip)}
props["other_terms"] = {"type": "array", "items": obj({"text": {"type": "string"}, "clause": {"type": "string"}})}
SCHEMA = obj(props)
def qline(k, q, o):
    n = NOTES.get(k, '')
    return f"- {k}: {q}" + (f" (الخيارات: {' / '.join(o)})" if o else "") + (f" — {n}" if n else "")
SYSTEM = (RULES_TXT + "\nالأسئلة (لكل واحد value و evidence و clause):\n" + "\n".join(qline(k, q, o) for k, q, t, o in GEN)
          + (("\n\nلكل عنصر في " + ITEMS_NAME + ":\n" + "\n".join(qline(k.split('.', 1)[1], q, o) for k, q, t, o in ITM)
              + "\n- clause و evidence: رقم البند والعبارة اللي فيها العنصر.") if ITM else "")
          + "\n\nother_terms: أي شرط يخص هذه الفئة ولم يدخل في الأسئلة، كل شرط مع رقم بنده.")
for k, q, t, o in SPEC:
    assert t in ('اختيار', 'اختيار متعدد', 'رقم', 'نص'), f'نوع غير معروف في {k}: {t}'
    assert (o is not None) == (t in ('اختيار', 'اختيار متعدد')), f'الخيارات في {k}: لازم للاختيار، None لغيره'


# ---- interface display (extraction/common/display.py) ----
LABELS = {
    'dispute_forum': 'جهة الفصل في النزاع',
    'forum_selection': 'هل حُسمت جهة الفصل',
    'amicable_resolution': 'تسوية ودية قبل التصعيد',
    'amicable_deadline': 'مهلة التسوية الودية',
    'court_city': 'مدينة الاختصاص القضائي',
    'arbitration_institution': 'تحديد مؤسسة التحكيم',
    'arbitration_institution_name': 'مؤسسة التحكيم',
}
WARN = {
    'dispute_forum': ['غير مذكور'],
    'forum_selection': ['بدائل غير محسومة'],
}
LISTS = [
    {'key': 'other_terms', 'title': 'شروط أخرى عن فض النزاعات', 'columns': [('clause', 'البند'), ('text', 'النص')]},
]
