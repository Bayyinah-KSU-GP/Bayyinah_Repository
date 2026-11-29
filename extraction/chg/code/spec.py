"""CHG questions — converted from chg_experiment_v1.ipynb without changes to the questions, notes, rules text
or the schema and system prompt the notebook builds (only print lines removed).
tests/test_categories.py checks that SYSTEM and SCHEMA are identical to the notebook's.
"""
CATEGORY = 'CHG'
VERSION = 'v1'
MODEL = None  # None = the application default (BAYYINAH_LLM_MODEL)

# Questions on revision rounds, extra work, the effect of a change, and how the contract is amended.
# The examples in NOTES are written by the team, not taken from any contract.
# Elsewhere: the original scope (SCOPE), the base price (PAY), delivery dates (TIME).
SPEC = [
    ('revision_limit', 'هل البنود تحدد عدد جولات التعديل المجانية على المخرجات؟', 'اختيار',
        ['عدد محدد', 'غير محدود صراحة', 'غير مذكور']),
    ('revision_count', 'كم جولة تعديل مجانية؟', 'رقم', None),
    ('extra_work', 'وش يصير إذا طلب العميل عملًا إضافيًا أو تغييرًا في النطاق؟', 'اختيار',
        ['خارج الأجر الأصلي (بمقابل أو باتفاق جديد أو مستثنى)', 'مجانًا أو ضمن الأجر الأصلي', 'غير مذكور']),
    ('change_effect', 'هل البنود تقول إن التغيير أو العمل الإضافي يأثر على السعر أو المدة؟', 'اختيار متعدد',
        ['السعر', 'المدة']),
    ('amendment', 'كيف يتعدل العقد نفسه؟', 'اختيار',
        ['باتفاق مكتوب من الطرفين', 'بقرار طرف واحد', 'غير مذكور']),
    ('extra_work_text', 'نص معالجة العمل الإضافي كما ورد', 'نص', None),
]

NOTES = {
    'revision_limit': '«عدد محدد» = رقم لجولات أو مرات التعديل (مثل: جولتين تعديل، ثلاث مراجعات). «غير محدود صراحة» = النص يلزم مقدم الخدمة بكل التعديلات أو حتى رضا العميل (مثل: يجري التعديلات حتى يعتمد العميل العمل). «غير مذكور» = ما فيه أي كلام عن جولات التعديل.',
    'revision_count': 'رقم الجولات إذا «عدد محدد». null غير كذا.',
    'extra_work': '«خارج الأجر الأصلي» = العمل الإضافي يحتاج أجر إضافي أو ملحق أو اتفاق جديد، أو البنود تقول صراحة إنه مو مشمول (مثل: أي إضافة تُسعّر بعرض مستقل، لا تشمل الخدمات أي أعمال غير مذكورة). التعديلات الزايدة عن العدد المجاني إذا كانت بمقابل تدخل هنا. «مجانًا أو ضمن الأجر الأصلي» = مقدم الخدمة ينفذ الإضافات أو التغييرات بدون أجر إضافي. «غير مذكور» = ما فيه كلام عن عمل إضافي أو تغيير النطاق. بند «لا يعدّل العقد إلا كتابة» لوحده مو عن العمل الإضافي، مكانه سؤال amendment.',
    'change_effect': 'اختر «السعر» إذا النص يربط التغيير بأجر أو تكلفة إضافية، و«المدة» إذا يربطه بتمديد أو جدولة جديدة. قائمة فاضية إذا ما فيه.',
    'amendment': '«باتفاق مكتوب من الطرفين» = تعديل العقد يحتاج اتفاق أو ملحق مكتوب وموقع من الطرفين (مثل: لا يعتد بأي تعديل إلا بملحق موقع). «بقرار طرف واحد» = طرف واحد يقدر يعدّل الشروط أو النطاق أو المدة بإرادته. بنود «العقد كامل الاتفاق» وحدها = «غير مذكور» إلا إذا ذكرت طريقة التعديل.',
    'extra_work_text': 'انسخ العبارة اللي تحدد معالجة العمل الإضافي. فاضي إذا ما فيه.',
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
    'revision_limit': 'جولات التعديل المجانية',
    'revision_count': 'عدد جولات التعديل',
    'extra_work': 'العمل الإضافي أو تغيير النطاق',
    'change_effect': 'أثر التغيير على السعر أو المدة',
    'amendment': 'طريقة تعديل العقد',
}
WARN = {
    'revision_limit': ['غير محدود صراحة', 'غير مذكور'],
    'extra_work': ['مجانًا أو ضمن الأجر الأصلي', 'غير مذكور'],
    'amendment': ['بقرار طرف واحد'],
}
LISTS = [
    {'key': 'other_terms', 'title': 'شروط أخرى عن التعديلات', 'columns': [('clause', 'البند'), ('text', 'النص')]},
]
