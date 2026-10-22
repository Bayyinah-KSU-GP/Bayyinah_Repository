"""REL questions — converted from rel_experiment_v2.ipynb without changes to the questions, notes, rules text
or the schema and system prompt the notebook builds (only print lines removed).
tests/test_categories.py checks that SYSTEM and SCHEMA are identical to the notebook's.
"""
CATEGORY = 'REL'
VERSION = 'v2'
MODEL = None  # None = the application default (BAYYINAH_LLM_MODEL); notebook model: gpt-6.1-sol

SPEC = [
    ('rel_status', 'كيف تصف البنود العلاقة بين مقدم الخدمة والعميل؟', 'اختيار',
        ['علاقة تعاقدية مستقلة', 'علاقة عمل أو توظيف', 'وصف آخر صريح', 'غير مذكورة']),
    ('rel_authority', 'هل تمنح البنود مقدم الخدمة صلاحية تمثيل العميل أو إلزامه أمام الغير؟', 'اختيار',
        ['صلاحية صريحة', 'منع صريح', 'غير مذكورة']),
    ('rel_control', 'هل تنص البنود صراحة على تحكم العميل في وقت عمل مقدم الخدمة أو مكانه أو طريقة تنفيذ العمل؟', 'اختيار',
        ['تحكم صريح في وقت العمل أو مكانه أو طريقة تنفيذه', 'استقلال صريح في تحديد وقت العمل ومكانه وطريقة تنفيذه', 'غير مذكور']),
    ('rel_exclusivity', 'هل تفرض البنود على مقدم الخدمة حصرية أو تمنعه من العمل لعملاء آخرين؟', 'اختيار',
        ['حصرية أو منع صريح', 'السماح الصريح بالعمل للغير', 'غير مذكورة']),
]

NOTES = {
    'rel_status': 'اختر علاقة عمل أو توظيف فقط إذا ورد وصف صريح بذلك. لا تستنتج علاقة العمل من التزامات عامة.',
    'rel_authority': 'صلاحية صريحة تعني تمثيل العميل أو إبرام التزامات باسمه؛ مجرد التواصل أو التنسيق لا يكفي.',
    'rel_control': 'اختر التحكم الصريح فقط عند وجود تعليمات ملزمة عن أوقات العمل أو مكانه أو طريقة تنفيذه. لا تستنتج التحكم من مواعيد التسليم أو متطلبات الجودة أو التنسيق العام. اختر الاستقلال الصريح فقط إذا ورد نص واضح بذلك.',
    'rel_exclusivity': 'الحصرية تعني منع العمل لعملاء آخرين أو اشتراط موافقة العميل لذلك؛ السرية وحدها ليست حصرية.',
}

ITEMS_NAME = 'items'

RULES_TXT = f'''أنت تستخرج معلومات من بنود فئة «{CATEGORY}» لعقد خدمات سعودي واحد. البنود مرسلة مع بعض، وقبل كل بند رقمه بين قوسين مربعين مثل [X-001].
القواعد العامة:
1. أجب من النص المرسل فقط. لا تفترض شيئًا من معرفتك ولا مما قد يكون في بنود غير مرسلة.
2. «مقدم الخدمة» هو الطرف الذي ينفذ العمل ويستلم المال (قد يُسمى الطرف الأول أو الثاني أو باسم مهنته). «العميل» هو الطرف الذي يدفع.
3. لكل معلومة: انسخ في evidence العبارة التي بنيت عليها جوابك من النص حرفيًا كما هي بدون أي تعديل، من بند واحد إن أمكن، واكتب في clause رقم البند الذي جاءت منه. إذا كانت المعلومة غير موجودة اترك evidence و clause فارغين.
4. إذا لم يذكر النص المعلومة اختر «غير مذكور/غير مذكورة» أو «لا» أو «لا ينطبق» حسب خيارات السؤال، أو اترك الرقم null.
5. لا تكتب رقم أي حساب بنكي أو آيبان أو هوية في أي خانة أبدًا.
'''

# ———— لا تعدّلين تحت هذا الخط ————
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
    'rel_status': 'وصف العلاقة بين الطرفين',
    'rel_authority': 'صلاحية تمثيل العميل أو إلزامه',
    'rel_control': 'تحكم العميل في وقت العمل ومكانه وطريقته',
    'rel_exclusivity': 'الحصرية أو المنع من العمل للغير',
}
WARN = {
    'rel_status': ['علاقة عمل أو توظيف'],
    'rel_authority': ['صلاحية صريحة'],
    'rel_control': ['تحكم صريح في وقت العمل أو مكانه أو طريقة تنفيذه'],
    'rel_exclusivity': ['حصرية أو منع صريح'],
}
LISTS = [
    {'key': 'other_terms', 'title': 'شروط أخرى عن علاقة الطرفين', 'columns': [('clause', 'البند'), ('text', 'النص')]},
]
