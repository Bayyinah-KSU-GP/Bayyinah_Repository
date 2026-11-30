"""CLIENT questions — converted from client_experiment_v3.ipynb without changes to the questions, notes, rules text
or the schema and system prompt the notebook builds (only print lines removed).
tests/test_categories.py checks that SYSTEM and SCHEMA are identical to the notebook's.
"""
CATEGORY = 'CLIENT'
VERSION = 'v3'
MODEL = None  # None = the application default (BAYYINAH_LLM_MODEL)

SPEC = [
    ('client_information', 'هل يلزم العقد العميل بتقديم معلومات أو بيانات أو مستندات أو مواد لازمة لتنفيذ الخدمة؟', 'اختيار',
        ['التزام صريح', 'التزام عام أو غير محدد', 'غير مذكور']),
    ('client_support', 'هل يلتزم العميل بتوفير دعم تشغيلي أو موارد أو وصول للأنظمة أو تجهيزات أو بيئة عمل لازمة لتنفيذ الخدمة؟', 'اختيار',
        ['التزام صريح', 'التزام عام أو غير محدد', 'غير مذكور']),
    ('client_approval', 'هل حدد العقد مهلة زمنية لرد العميل أو اعتماده للمخرجات؟', 'اختيار',
        ['مهلة محددة', 'اعتماد دون مهلة محددة', 'غير مذكور']),
    ('client_delay', 'هل يحدد العقد أثر تأخر العميل في توفير المتطلبات أو الرد على مواعيد مقدم الخدمة؟', 'اختيار',
        ['تمديد أو تعديل المواعيد صراحة', 'تحميل مقدم الخدمة تبعات التأخير رغم تأخر العميل', 'ذكر التأخير دون تحديد أثره', 'غير مذكور']),
]

NOTES = {
    'client_information': 'استخرج فقط التزام العميل بتقديم بيانات أو معلومات أو وثائق أو مواد. لا تخلطه بالدعم أو الحضور أو تجهيز بيئة العمل. الالتزام الصريح قد يكون بصياغة تقديم أو إتاحة أو تزويد، وليس شرطًا لفظ توفير. لا تعتبر تسليم مقدم الخدمة للمخرجات التزامًا على العميل.',
    'client_support': 'المقصود دعم التنفيذ التشغيلي فقط: توفير الوصول للأنظمة، الموارد أو التجهيزات أو البيئة اللازمة للعمل، أو المساندة الفنية/التشغيلية. «التزام صريح» إذا حُدد نوع الدعم أو المورد المطلوب بوضوح (مثل الوصول للأنظمة أو بيئة عمل آمنة)، حتى لو لم تُذكر كل المواصفات. «التزام عام أو غير محدد» إذا ألزم العميل بالدعم أو توفير بيئة مناسبة دون بيان ماهية الدعم أو خصائص البيئة (مثل الدعم اللازم أو البيئة التدريبية المناسبة). «غير مذكور» إذا لم يوجد التزام دعم تشغيلي؛ لا تحتسب مجرد تسليم مستندات أو بيانات، أو تفويض إداري/نظامي، أو تعيين منسق، أو مراجعة الجهات الحكومية أو سداد الرسوم، أو طلب حضور الطرف المنفذ. استخرج العبارة الدالة من النص ولا تستنتج التزامًا من طبيعة المشروع.',
    'client_approval': 'وجود حق المراجعة دون مدة محددة ليس مهلة محددة.',
    'client_delay': 'لا تستنتج تمديد المواعيد من قواعد قانونية خارج النص؛ اعتمد على صياغة العقد فقط.',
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
    'client_information': 'تقديم العميل للمعلومات والمواد',
    'client_support': 'توفير العميل للدعم والوصول',
    'client_approval': 'مهلة رد العميل أو اعتماده',
    'client_delay': 'أثر تأخر العميل على المواعيد',
}
WARN = {
    'client_information': ['التزام عام أو غير محدد'],
    'client_support': ['التزام عام أو غير محدد'],
    'client_approval': ['اعتماد دون مهلة محددة'],
    'client_delay': ['تحميل مقدم الخدمة تبعات التأخير رغم تأخر العميل'],
}
LISTS = [
    {'key': 'other_terms', 'title': 'شروط أخرى عن التزامات العميل', 'columns': [('clause', 'البند'), ('text', 'النص')]},
]
