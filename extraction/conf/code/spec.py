"""CONF questions — converted from conf_experiment_v2.ipynb without changes to the questions, notes, rules text
or the schema and system prompt the notebook builds (only print lines removed).
tests/test_categories.py checks that SYSTEM and SCHEMA are identical to the notebook's.
"""
CATEGORY = 'CONF'
VERSION = 'v2'
MODEL = None  # None = the application default (BAYYINAH_LLM_MODEL); notebook model: gpt-6.1-sol

SPEC = [
 ('conf_parties', 'من الأطراف الملزمة صراحةً بالسرية؟', 'اختيار',
  ['مقدم الخدمة فقط', 'العميل فقط', 'الطرفان', 'مقدم الخدمة مذكور، التبادل غير محسوم', 'غير واضح', 'غير مذكور']),
 ('conf_duration', 'ما مدة الالتزام بالسرية وفق البنود المتاحة؟', 'اختيار',
  ['أثناء العقد فقط', 'بعد انتهاء العقد لمدة محددة', 'بعد انتهاء العقد دون مدة نهائية مذكورة', 'غير واضح', 'غير مذكور']),
 ('conf_disclosure', 'ما الشروط والاستثناءات المذكورة للإفصاح؟', 'اختيار متعدد',
  ['موافقة خطية', 'لأغراض تنفيذ العقد', 'استثناء آخر منصوص عليه', 'حظر صريح دون استثناء مذكور', 'غير واضح بسبب إحالة', 'غير مذكور']),
 ('conf_information', 'ما أنواع المعلومات التي يحددها العقد صراحةً باعتبارها سرية؟', 'اختيار متعدد',
  ['معلومات العملاء', 'معلومات مالية أو تجارية', 'أسرار تجارية', 'معلومات تقنية أو أنظمة', 'بيانات شخصية', 'معلومات أو مستندات عامة غير محددة النوع', 'نوع آخر منصوص عليه', 'غير مذكور']),
]
NOTES = {
 'conf_information': 'اختر الأنواع المذكورة صراحةً فقط. إذا نص العقد على جميع المعلومات أو المستندات دون تحديد نوعها فاختر معلومات أو مستندات عامة غير محددة النوع. لا تستنتج معلومات العملاء أو البيانات المالية من طبيعة نشاط الأطراف. لا تجمع غير مذكور مع أنواع مثبتة.',
 'conf_parties': 'لا تفترض أن الطرف الثاني هو مقدم الخدمة. إذا ثبت التزام مقدم الخدمة ولم يثبت وجود أو غياب التزام مقابل فاختر مقدم الخدمة مذكور، التبادل غير محسوم. لا تختَر مقدم الخدمة فقط إلا عند وجود دليل صريح على الحصرية. إذا لم تتضح هوية الطرف الملزم من البنود المرسلة اختر غير واضح. لا تستنتج التزام الطرفين من عبارة المعلومات المتبادلة وحدها.',
 'conf_duration': 'لا تخلط بين عدم ذكر المدة وبين النص الصريح على الاستمرار بعد انتهاء العقد. اختر بعد انتهاء العقد دون مدة نهائية مذكورة فقط إذا نص على الاستمرار بعد الانتهاء ولم يحدد حدًا نهائيًا.',
 'conf_disclosure': 'قد تنطبق استثناءات متعددة. لا تجمع غير مذكور أو غير واضح بسبب إحالة مع خيارات مثبتة إلا عند الحاجة لتوضيح نقص مستقل. حظر صريح دون استثناء مذكور ليس حظرًا قانونيًا مطلقًا.',
}
ITEMS_NAME = 'items'
RULES_TXT = f'''أنت تستخرج معلومات من بنود فئة «{CATEGORY}» لعقد خدمات سعودي واحد. البنود مرسلة مع بعض، وقبل كل بند رقمه بين قوسين مربعين مثل [X-001].
القواعد العامة:
1. أجب من النص المرسل فقط، ولا تفترض وجود التزامات في مستندات غير مرسلة.
2. مقدم الخدمة هو من ينفذ العمل؛ العميل هو من يطلب الخدمة. لا تربطهما تلقائيًا بالطرف الأول أو الثاني.
3. لكل سؤال: evidence اقتباس حرفي من النص، وclause رقم البند. عند غياب الدليل اتركهما فارغين.
4. في الاختيار المتعدد أرجع قائمة قيم من الخيارات المحددة فقط.
5. إذا أحال البند لاتفاقية أخرى ولم تتوفر تفاصيلها، اختر غير واضح بسبب إحالة عندما يمنع ذلك تحديد الاستثناءات.
6. لا تنسخ بيانات هوية أو حسابات بنكية.
'''
# ———— بقية بناء التعليمات والـ schema من قالب أفنان كما هي ————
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
    note = NOTES.get(k, '')
    return f"- {k}: {q}" + (f" (الخيارات: {' / '.join(o)})" if o else "") + (f" — {note}" if note else "")
SYSTEM = RULES_TXT + "\nالأسئلة (لكل سؤال value و evidence و clause):\n" + "\n".join(qline(k, q, o) for k, q, t, o in GEN) + "\n\nother_terms: شروط السرية الأخرى مع النص ورقم البند."
for k, q, t, o in SPEC:
    assert t in ('اختيار', 'اختيار متعدد', 'رقم', 'نص')
    assert (o is not None) == (t in ('اختيار', 'اختيار متعدد'))


# ---- interface display (extraction/common/display.py) ----
LABELS = {
    'conf_parties': 'الملزم بالسرية',
    'conf_duration': 'مدة الالتزام بالسرية',
    'conf_disclosure': 'شروط الإفصاح واستثناءاته',
    'conf_information': 'المعلومات السرية المحددة',
}
WARN = {
    'conf_parties': ['مقدم الخدمة فقط'],
    'conf_duration': ['بعد انتهاء العقد دون مدة نهائية مذكورة'],
}
LISTS = [
    {'key': 'other_terms', 'title': 'شروط أخرى عن السرية', 'columns': [('clause', 'البند'), ('text', 'النص')]},
]
