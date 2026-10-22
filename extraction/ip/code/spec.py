"""IP questions — converted from ip_experiment_v2.ipynb without changes to the questions, notes, rules text
or the schema and system prompt the notebook builds (only print lines removed).
tests/test_categories.py checks that SYSTEM and SCHEMA are identical to the notebook's.
"""
CATEGORY = 'IP'
VERSION = 'v2'
MODEL = None  # None = the application default (BAYYINAH_LLM_MODEL); notebook model: gpt-6.1-sol

SPEC = [
 ('ip_owner', 'لمن تعود حقوق الملكية الفكرية في المخرجات أو الأعمال، بحسب البنود المتاحة؟', 'اختيار',
  ['العميل', 'الطرف الثاني (دوره غير محسوم من البند)', 'الطرف الثاني للمخرجات مع احتفاظ كل طرف بحقوقه السابقة', 'كل طرف يحتفظ بحقوقه', 'الطرف الثاني يحتفظ بالحقوق الأدبية مع ترخيص محدد للطرف الأول', 'غير مذكور', 'غير واضح']),
 ('ip_transfer', 'متى تنتقل ملكية المخرجات أو الحقوق الجديدة، وما الشرط الذي يحدد لحظة انتقالها؟', 'اختيار',
  ['بعد سداد كامل المستحقات', 'بعد الوفاء بكافة الالتزامات دون اشتراط سداد صريح', 'انتقال دون شرط مذكور', 'لا يوجد نقل صريح', 'ترخيص استخدام محدد دون نقل ملكية', 'غير واضح']),
 ('ip_restrictions', 'ما القيود أو الاستثناءات الصريحة المتعلقة باستعمال المخرجات أو الحقوق السابقة؟', 'اختيار متعدد',
  ['حظر الاستغلال خارج نطاق العقد', 'ترخيص محدود بالمدة والنطاق', 'الاستخدام المدفوع يتطلب اتفاقًا ومقابلًا إضافيين', 'الاحتفاظ بالحقوق السابقة لأصحابها', 'بقاء الأدوات أو المكتبات وفق تراخيصها الأصلية', 'حظر الاستفادة من المخرجات إلا بموافقة خطية', 'حظر استخدام أو نشر أو مشاركة المخرجات أثناء العقد وبعده', 'غير مذكور']),
 ('ip_portfolio', 'هل يحق لمقدم الخدمة عرض المخرجات في معرض أعماله (Portfolio)، وهل يحتاج موافقة العميل؟', 'اختيار',
  ['مسموح صراحة دون موافقة مسبقة', 'مسموح بشرط موافقة العميل', 'ممنوع صراحة', 'غير مذكور', 'غير واضح']),
]
NOTES = {
 'ip_owner': 'لا تفترضي أن الطرف الثاني هو العميل دون نص يثبت دوره. إذا كانت الملكية السابقة محفوظة والمخرجات الجديدة للطرف الثاني، اختاري الخيار المركب.',
 'ip_transfer': 'حددي الحدث الذي يفعّل انتقال الملكية: السداد، الوفاء بالالتزامات، أو انتقال دون شرط مذكور. لا تساوي الوفاء بالالتزامات بسداد المقابل؛ ميّزيهما. إذا لم ينص البند على نقل ملكية جديدة اختاري لا يوجد نقل صريح.',
 'ip_portfolio': 'ميّزي بين السماح الصريح بعرض الأعمال، والسماح المشروط بموافقة العميل، والمنع الصريح، وعدم وجود نص. لا تستنتجي المنع من شرط سرية عام دون ربطه بعرض الأعمال.',
 'ip_restrictions': 'اختاري فقط ما ورد صراحةً في البنود، ولا تستنتجي غياب الاستثناءات من بقية العقد. لا تختاري غير مذكور مع خيارات أخرى.',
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
    'ip_owner': 'صاحب حقوق المخرجات',
    'ip_transfer': 'انتقال ملكية المخرجات',
    'ip_restrictions': 'القيود والاستثناءات',
    'ip_portfolio': 'عرض المخرجات في معرض الأعمال',
}
WARN = {
    'ip_transfer': ['انتقال دون شرط مذكور', 'بعد الوفاء بكافة الالتزامات دون اشتراط سداد صريح'],
    'ip_portfolio': ['ممنوع صراحة'],
}
LISTS = [
    {'key': 'other_terms', 'title': 'شروط أخرى عن الملكية الفكرية', 'columns': [('clause', 'البند'), ('text', 'النص')]},
]
