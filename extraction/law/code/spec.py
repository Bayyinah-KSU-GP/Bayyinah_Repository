"""LAW questions — converted from law_experiment_v1.ipynb without changes to the questions, notes, rules text
or the schema and system prompt the notebook builds (only print lines removed).
tests/test_categories.py checks that SYSTEM and SCHEMA are identical to the notebook's.
"""
CATEGORY = 'LAW'
VERSION = 'v1'
MODEL = None  # None = the application default (BAYYINAH_LLM_MODEL)

# Questions on the governing law and the competent forum. The examples in NOTES are written by the team, not
# taken from any contract. Elsewhere: amicable settlement and arbitration steps (DISP).
SPEC = [
    ('governing_law', 'وش القانون أو النظام اللي يحكم العقد؟', 'اختيار',
        ['أنظمة المملكة العربية السعودية', 'قانون دولة أخرى', 'غير مذكور']),
    ('forum', 'وش الجهة المختصة بنظر النزاع؟', 'اختيار متعدد',
        ['محاكم أو جهات قضائية سعودية', 'تحكيم', 'محاكم أو جهات خارج المملكة', 'خيارات غير محسومة']),
    ('venue', 'هل تحدد البنود مدينة أو محكمة بعينها؟', 'اختيار',
        ['مدينة أو محكمة محددة', 'لا']),
    ('law_text', 'نص القانون الحاكم والجهة المختصة كما ورد', 'نص', None),
]

NOTES = {
    'governing_law': '«أنظمة المملكة العربية السعودية» = النص يذكر أنظمة المملكة أو القانون السعودي أو الشريعة وأنظمة المملكة. «قانون دولة أخرى» = قانون أي دولة أو ولاية غير السعودية. «غير مذكور» = ما فيه أي ذكر للقانون الحاكم.',
    'forum': 'اختر كل جهة مذكورة في البنود. «محاكم أو جهات قضائية سعودية» = مثل: المحكمة المختصة في المملكة، المحاكم التجارية في الرياض. «تحكيم» = هيئة أو مركز تحكيم. «محاكم أو جهات خارج المملكة» = محاكم أو تحكيم في دولة أخرى. «خيارات غير محسومة» = البنود تعرض جهتين أو أكثر كبدائل ما انحسم بينها (مثل: خانات [ ] تحكيم [ ] المحكمة المختصة، أو «القضاء أو التحكيم حسب ما يتفق عليه الطرفان لاحقًا»)؛ في هالحالة اختر الجهات المذكورة ومعها «خيارات غير محسومة». إذا البنود تذكر الجهتين معًا بدون «أو» (مثل: القضاء والتحكيم) لا تختر «غير محسومة». قائمة فاضية إذا ما فيه أي جهة.',
    'venue': '«مدينة أو محكمة محددة» = البنود تسمّي مدينة أو محكمة أو مركز تحكيم بعينه (مثل: محاكم مدينة جدة، المركز السعودي للتحكيم التجاري)، حتى لو جاء ضمن خيارات غير محسومة. مجرد «المحكمة المختصة» أو «الجهة القضائية المختصة في المملكة» بدون تسمية = «لا». مراكز الصلح والمصالحة مو جهة قضائية.',
    'law_text': 'انسخ العبارة اللي تحدد القانون والجهة. فاضي إذا ما فيه.',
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
    'governing_law': 'القانون الحاكم',
    'forum': 'الجهة المختصة بنظر النزاع',
    'venue': 'هل حُددت مدينة أو محكمة بعينها؟',
}
DISPLAY_VALUES = {'venue': {'مدينة أو محكمة محددة': 'نعم', 'لا': 'لا'}}
WARN = {
    'governing_law': ['قانون دولة أخرى', 'غير مذكور'],
    'forum': ['لا شيء', 'محاكم أو جهات خارج المملكة'],
}
LISTS = [
    {'key': 'other_terms', 'title': 'شروط أخرى عن القانون والاختصاص', 'columns': [('clause', 'البند'), ('text', 'النص')]},
]
