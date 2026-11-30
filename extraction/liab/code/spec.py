"""LIAB questions — liab_experiment_v2.ipynb questions and its notes on each question, with closed questions for the
risk rules (LIAB-R01 to R03).

In the notebook the model also decided the risks; here the model answers the questions and risks.py decides them.
"""
CATEGORY = 'LIAB'
VERSION = 'v4.1'
MODEL = None  # None = the application default (BAYYINAH_LLM_MODEL)

# Questions on warranties, liability, compensation and penalties, and on what the risks need.
# Elsewhere: the provider's delivery dates (TIME), late payment by the client (PAY).
SPEC = [
    ('warranty', 'هل ينص البند على ضمان صريح؟', 'اختيار', ['نعم', 'لا']),
    ('defect_repair', 'هل يلزم البند أحد الأطراف بإصلاح العيوب أو الأخطاء؟', 'اختيار', ['نعم', 'لا']),
    ('liable_party', 'هل يحدد البند الطرف الذي يتحمل المسؤولية؟', 'اختيار', ['نعم', 'لا']),
    ('compensation', 'هل ينص البند على حق أحد الأطراف في التعويض؟', 'اختيار', ['نعم', 'لا']),
    ('penalty', 'هل ينص البند على غرامة أو شرط جزائي؟', 'اختيار', ['نعم', 'لا']),
    ('cap', 'هل يحدد البند سقفًا ماليًا للمسؤولية أو الغرامة؟', 'اختيار', ['نعم', 'لا']),
    ('exclusion', 'هل يتضمن البند إعفاءً أو استثناءً صريحًا من المسؤولية؟', 'اختيار', ['نعم', 'لا']),
    ('penalty_value', 'ما قيمة الغرامة أو نسبتها؟', 'نص', None),
    # for LIAB-R01
    ('compensation_waiver_on_termination_or_breach', 'هل ينص البند صراحة على إسقاط حق التعويض عند إنهاء العقد أو الإخلال به؟', 'اختيار', ['نعم', 'لا']),
    ('waiver_scope_clearly_limited', 'هل نطاق هذا الإسقاط محدد بوضوح؟', 'اختيار', ['نعم', 'لا']),
    # for LIAB-R02
    ('damage_claim_deadline_days', 'ما مهلة تقديم المطالبة بالأضرار بالأيام؟', 'رقم', None),
    # for LIAB-R03
    ('compensation_right_forfeited_on_late_claim', 'هل يسقط حق المطالبة بالتعويض إذا لم تقدم المطالبة خلال المهلة؟', 'اختيار', ['نعم', 'لا']),
]

NOTES = {
    'warranty': 'ذكر «فترة الضمان» صراحةً يدل على وجود ضمان حتى دون كلمة «يضمن». لكن وجود إصلاح عيوب دون أي ذكر للضمان لا يثبت ضمانًا صريحًا.',
    'defect_repair': 'إصلاح الإخلال بالعقد أو تصحيح المخالفة أو الحالة التعاقدية ليس إصلاح عيوب العمل أو أخطاء المنتج، حتى لو استُخدمت كلمة «إصلاح الخلل» أو «إصلاحه». أما إلزام المطور بإصلاح عيوب البرمجيات خلال الضمان فهو إصلاح عيوب صريح.',
    'liable_party': 'تحديد الطرف المسؤول يشمل تحميل طرف تبعات أخطائه أو تقصيره أو خصم تكلفة عدم توفيره متطلبات العقد من مستحقاته، حتى لو لم ترد كلمة مسؤولية حرفيًا. مجرد التزام المطور بإصلاح عيوب البرمجيات خلال الضمان لا يعني تحديد الطرف الذي يتحمل المسؤولية عن خطأ أو تقصير؛ فهذه إجابة ضمان وإصلاح عيوب فقط.',
    'compensation': 'حق التعويض لا يثبت لمجرد ورود عبارة «دون تعويضات» أو «لا يحق له التعويض». لا تخلط بين التعويض والغرامة.',
    'penalty': 'الغرامات الجمركية أو الحكومية التي يتحملها طرف نتيجة مخالفته ليست شرطًا جزائيًا تعاقديًا ما لم ينشئ البند جزاءً ماليًا بين طرفي العقد. خصم تكاليف إصلاح الأخطاء من المستحقات لا يعني غرامة. لا تخلط بين مبلغ العقد والغرامة.',
    'cap': 'لا تخلط بين حد الغرامة وحد المسؤولية. ذكر 10% في نص يسمح بتجاوزها ليس سقفًا، وخصم تكاليف إصلاح الأخطاء أو تجاوزها نسبة 10% لا يعني سقفًا للمسؤولية.',
    'exclusion': 'الإعفاء المشروط من المسؤولية قد يكون استثناءً، لكنه ليس خطرًا تلقائيًا.',
    'penalty_value': 'مبلغ الغرامة أو نسبتها وطريقة حسابها وحدها الأعلى إن ورد، كما وردت في النص (مثل: 1% عن كل يوم تأخير بحد أقصى 10%). لا تحذف قيمة الغرامة اليومية أو السقف المالي. «غير مذكور» إذا ما فيه.',
    'compensation_waiver_on_termination_or_breach': '«نعم» فقط إذا النص يسقط التعويض صراحة (مثل: لا يحق للطرف الثاني المطالبة بأي تعويض عند إنهاء العقد).',
    'waiver_scope_clearly_limited': '«نعم» إذا الإسقاط مقصور بوضوح على حالة أو نوع ضرر محدد (مثل: إلا في حالة الغش أو الخطأ الجسيم). «لا» إذا ما فيه إسقاط أو كان عامًا.',
    'damage_claim_deadline_days': 'عدد الأيام كما ورد. لا تخلط بين مهلة المطالبة بالأضرار ومهلة الإشعار أو التنفيذ. null إذا ما فيه مهلة للمطالبة.',
    'compensation_right_forfeited_on_late_claim': '«نعم» فقط إذا النص يقول صراحة إن الحق يسقط بعد فوات المهلة (مثل: وإلا سقط حقه في المطالبة).',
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
    'warranty': 'ضمان صريح',
    'defect_repair': 'إصلاح العيوب أو الأخطاء',
    'liable_party': 'تحديد الطرف المسؤول',
    'compensation': 'حق التعويض',
    'penalty': 'غرامة أو شرط جزائي',
    'penalty_value': 'قيمة الغرامة',
    'cap': 'سقف مالي للمسؤولية أو الغرامة',
    'exclusion': 'إعفاء أو استثناء من المسؤولية',
}
WARN = {}
LISTS = [
    {'key': 'other_terms', 'title': 'شروط أخرى عن الضمان والمسؤولية', 'columns': [('clause', 'البند'), ('text', 'النص')]},
]
