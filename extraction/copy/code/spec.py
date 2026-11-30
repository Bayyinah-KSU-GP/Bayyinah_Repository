"""COPY questions — copy_experiment_v3.ipynb questions, with closed questions for the risk rules (COPY-R01 to R03).

In the notebook the model also decided the risks; here the model answers the questions and risks.py decides them.
"""
CATEGORY = 'COPY'
VERSION = 'v5'
MODEL = None  # None = the application default (BAYYINAH_LLM_MODEL)

# Questions on the number, distribution, form and language of the contract copies, and on what the risks need.
SPEC = [
    ('copy_count', 'كم عدد نسخ العقد المنصوص عليها؟', 'رقم', None),
    ('copy_distribution', 'كيف توزع النسخ بين الأطراف؟', 'اختيار', ['نسخة لكل طرف', 'توزيع آخر', 'غير مذكور']),
    ('copy_format', 'ما شكل نسخ العقد المنصوص عليه؟', 'اختيار', ['ورقية', 'إلكترونية', 'ورقية أو إلكترونية', 'غير مذكور']),
    ('copy_language', 'ما لغة نسخ العقد المذكورة؟', 'اختيار', ['العربية', 'العربية ولغة أخرى', 'غير مذكور']),
    ('electronic_signature', 'هل ورد نص عن حجية التوقيع الإلكتروني؟', 'اختيار', ['نعم', 'غير مذكور']),
    ('signature_requirement', 'هل نص البند على توقيع الطرفين على العقد؟', 'اختيار', ['نعم', 'غير مذكور']),
    # for COPY-R01
    ('approved_multiple_languages', 'هل يصرح النص باعتماد لغتين أو أكثر بوصفهما نسختين معتمدتين للعقد؟', 'اختيار', ['نعم', 'لا']),
    ('language_priority_specified', 'هل يحدد النص لغة تسود عند التعارض بين النسخ المعتمدة؟', 'اختيار', ['نعم', 'لا']),
    # for COPY-R02
    ('different_copies_allowed', 'هل يسمح النص صراحة بأن تكون نسخ العقد مختلفة في المحتوى أو الالتزامات؟', 'اختيار', ['نعم', 'لا']),
    ('copies_must_match', 'هل يشترط النص توحيد محتوى النسخ أو تطابقها؟', 'اختيار', ['نعم', 'لا']),
    # for COPY-R03
    ('post_signature_change_allowed', 'هل يسمح النص صراحة بتعديل أو استبدال نسخة العقد بعد التوقيع؟', 'اختيار', ['نعم', 'لا']),
    ('all_parties_approval_required', 'هل يشترط النص موافقة جميع الأطراف على ذلك التعديل أو الاستبدال؟', 'اختيار', ['نعم', 'لا']),
]

NOTES = {
    'copy_count': 'العدد كما ورد (مثل: حُرر العقد من نسختين = 2). null إذا ما ذُكر.',
    'approved_multiple_languages': '«نعم» فقط إذا النص يعتمد لغتين أو أكثر صراحة (مثل: حُرر باللغتين العربية والإنجليزية ولكل منهما الحجية نفسها). ذكر الترجمة وحدها = «لا».',
    'language_priority_specified': '«نعم» إذا النص يحدد اللغة المرجّحة عند الاختلاف (مثل: يُعتد بالنص العربي عند التعارض).',
    'different_copies_allowed': '«نعم» فقط إذا النص يسمح صراحة باختلاف محتوى النسخ أو التزاماتها.',
    'copies_must_match': '«نعم» إذا النص يشترط أن تكون النسخ متطابقة أو أن لكل نسخة الحجية نفسها.',
    'post_signature_change_allowed': '«نعم» فقط إذا النص يسمح صراحة بتعديل نسخة العقد أو استبدالها بعد توقيعها.',
    'all_parties_approval_required': '«نعم» إذا النص يشترط موافقة جميع الأطراف أو توقيعهم على التعديل أو الاستبدال.',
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
    'copy_count': 'عدد نسخ العقد',
    'copy_distribution': 'توزيع النسخ',
    'copy_format': 'شكل النسخ',
    'copy_language': 'لغة العقد',
    'electronic_signature': 'حجية التوقيع الإلكتروني',
    'signature_requirement': 'توقيع الطرفين',
}
WARN = {}
LISTS = [
    {'key': 'other_terms', 'title': 'شروط أخرى عن نسخ العقد ولغته', 'columns': [('clause', 'البند'), ('text', 'النص')]},
]
