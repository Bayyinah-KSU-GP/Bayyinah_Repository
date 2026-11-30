"""TIME questions — converted from time_experiment_v1.ipynb: the questions, notes, rules text and the schema and
system prompt the notebook builds (only print lines removed).

Change after conversion: the note on «delivery_count» was revised after reviewing the outputs on three contracts (see the
NOTES entry). tests/test_categories.py checks that SCHEMA is identical to the notebook's and that SYSTEM differs
only in that revised note (PROMPT_REVISIONS).
"""
CATEGORY = 'TIME'
VERSION = 'v2.2'   # v2.1 notebook prompt with the revised note on delivery_count
MODEL = None  # None = the application default (BAYYINAH_LLM_MODEL)

# v2: every question is about time («place of conclusion» and «depends on the client» were moved out).
# Closed options wherever possible; the examples in NOTES are written by the team, not taken from any contract.
# Elsewhere: the provider's delay penalty (LIAB), the client's review period (CLIENT), changing the period by
# agreement (CHG), termination (END).
SPEC = [
    # start date
    ('start', 'متى تبدأ التزامات مقدم الخدمة أو مدة العقد؟', 'اختيار',
        ['تاريخ محدد', 'مربوط بحدث (التوقيع، الدفعة الأولى، استلام المدخلات…)', 'غير مذكور']),
    # completion date
    ('delivery', 'كيف يتحدد موعد إنجاز العمل أو تسليمه النهائي؟', 'اختيار',
        ['تاريخ محدد', 'مدة بالأيام أو الأسابيع أو الأشهر', 'بعبارة عامة', 'غير مذكور']),
    ('delivery_count', 'كم تسليم في العقد؟', 'اختيار',
        ['تسليم واحد', 'أكثر من تسليم أو مراحل', 'لا يوجد تسليم (خدمة مستمرة أو متكررة)', 'غير واضح']),
    # contract term
    ('term', 'هل للعقد مدة إجمالية أو تاريخ انتهاء؟', 'اختيار',
        ['نعم', 'لا']),
    # extension when the client is late
    ('client_delay_extends', 'إذا تأخر العميل، وش يمدد العقد؟', 'اختيار متعدد',
        ['مدة التسليم', 'مدة العقد']),
    ('delivery_text', 'موعد التسليم كما ورد', 'نص', None),
]

NOTES = {
    'start': '«تاريخ محدد» = تاريخ مكتوب (يوم/شهر/سنة). «مربوط بحدث» = يبدأ من التوقيع أو استلام الدفعة أو المواد أو إشعار البدء. «غير مذكور» = ما فيه أي إشارة لبداية.',
    'delivery': 'موعد الإنجاز = متى لازم يخلص العمل أو يُسلَّم، حتى لو ما انكتبت كلمة «تسليم». يدخل فيه: تاريخ انتهاء الخدمات أو العمل نفسه (مثل: تنتهي الخدمات في 1 مارس)، أو تاريخ تنفيذها إذا كانت حدثًا واحدًا (مثل: تُقام الورشة يوم 5 مايو)، أو التسليم قبل نهاية مدة محددة. أما مدة سريان العقد وتاريخ انتهائه (مثل: يسري هذا العقد من 1 يناير إلى 30 يونيو) فهي مو موعد إنجاز إلا إذا البنود ربطت إنهاء العمل أو التسليم بها صراحة. «مدة» = رقم بوحدة زمنية (مثل: خلال 45 يوم عمل، مراحل مدتها 10 و20 يومًا). «بعبارة عامة» = بدون أي رقم ولا تاريخ (مثل: مدة معقولة، في أقرب وقت، المدة يتفق عليها لاحقًا). إذا فيه أكثر من موعد، جاوب عن الموعد النهائي، وإذا فيه تاريخ ومدة اختر «تاريخ محدد».',
    'delivery_count': '«تسليم واحد» = موعد واحد لإنجاز العمل كله (حتى لو فيه أكثر من مخرج يُسلَّم مع بعض، أو خدمات تبدأ وتنتهي بتاريخين). «أكثر من تسليم أو مراحل» = مراحل، أو مواعيد تسليم مختلفة، أو مخرجات تُنشر أو تُسلَّم على دفعات خلال فترة. «لا يوجد تسليم (خدمة مستمرة أو متكررة)» = الخدمة تُقدَّم عند الطلب أو بشكل دوري طوال مدة العقد، من دون مخرج نهائي واحد مطلوب تسليمه (مثل دعم فني عند الطلب، صيانة دورية، تشغيل حسابات بشكل مستمر، أو حضور كلما طلب العميل). لا تجعل غياب تاريخ التسليم وحده سببًا لاختيار «غير واضح» إذا وصف النص طبيعة الخدمة المستمرة بوضوح. لكن عبارة «عند الطلب» وحدها لا تكفي إذا كان كل طلب ينتج عنه عمل أو مخرج يجب تسليمه؛ عندها حدّد نوع التسليم بحسب العقد. «غير واضح» = البنود لا تذكر موعد إنجاز ولا تصف طبيعة الخدمة بما يكفي للتمييز بين العمل ذي التسليم والخدمة المستمرة (مثل عقد فيه مدة سريان فقط).',
    'term': '«نعم» فقط إذا البنود تذكر صراحة مدة سريان العقد نفسه أو تاريخ انتهائه (مثل: مدة هذا العقد سنة، يسري العقد حتى 30 يونيو، تبدأ الخدمات في تاريخ وتنتهي في تاريخ). «ينتهي العقد بالتسليم» لوحدها مو مدة عقد. مدة تنفيذ نشاط داخل العقد (مثل: إدارة الحملة لمدة شهر، دورة لمدة يومين) مو مدة عقد.',
    'client_delay_extends': 'اختر «مدة التسليم» إذا البنود تمدد أو توقف موعد التسليم عند تأخر العميل، و«مدة العقد» إذا تمدد مدة العقد نفسها. قائمة فاضية إذا ما فيه شي من هذا.',
    'delivery_text': 'انسخ العبارة اللي تحدد موعد التسليم النهائي. فاضي إذا ما فيه.',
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
    'delivery_text': 'موعد التسليم كما ورد',
    'delivery': 'طريقة تحديد موعد الإنجاز',
    'delivery_count': 'عدد التسليمات',
    'start': 'بداية العقد أو العمل',
    'term': 'للعقد مدة إجمالية أو تاريخ انتهاء',
    'client_delay_extends': 'يتمدد عند تأخر العميل',
}
WARN = {
    'delivery': ['بعبارة عامة', 'غير مذكور'],
    'start': ['غير مذكور'],
    'client_delay_extends': ['لا شيء'],
}
LISTS = [
    {'key': 'other_terms', 'title': 'شروط أخرى عن المدة والتسليم', 'columns': [('clause', 'البند'), ('text', 'النص')]},
]
