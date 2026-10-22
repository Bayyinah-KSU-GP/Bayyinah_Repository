"""DISP questions — from disp_experiment_v2.ipynb (Batool's version on gpt-6.1-sol, DISP-R01 refined).

The questions (FIELDS) and the extraction instructions are the notebook's, unchanged. One change, agreed with the
team (decision log): in the notebook the model also decided the three risks; here the risks are rules in code
(risks.py), the same rules the notebook used to build the reference risks from the reference answers. So the
instructions and the request no longer contain the risk lines, and the model returns the fields only.
tests/test_disp.py checks that every other line of the instructions is the notebook's.
"""
CATEGORY = 'DISP'
VERSION = 'v1.1-rules'   # disp_experiment_v2.ipynb (gpt-6.1-sol, R01 refined); risks moved from the model to rules
MODEL = None             # None = the application default (BAYYINAH_LLM_MODEL); notebook model: gpt-6.1-sol

FIELDS = {
 'dispute_forum': ('ما الجهة أو الوسيلة المحددة للفصل في النزاع؟', ['القضاء','التحكيم','القضاء والتحكيم','القضاء أو التحكيم','القضاء أو التحكيم باتفاق لاحق','غير مذكور']),
 'amicable_resolution': ('هل ينص البند على محاولة التسوية الودية قبل التصعيد؟', ['نعم','غير مذكور']),
 'amicable_deadline': ('ما المهلة المحددة للتسوية الودية؟', 'المدة كما وردت بالنص، أو غير مذكور'),
 'court_city': ('ما المدينة المحددة للاختصاص القضائي؟', 'اسم المدينة أو غير مذكور'),
 'arbitration_institution': ('ما مؤسسة التحكيم المذكورة؟', 'اسم المؤسسة أو غير مذكور'),
 'forum_selection': ('هل حُسم مسار الفصل في النزاع أم تُركت بدائل أو شروط؟', ['محسوم','بدائل غير محسومة','مشروط باتفاق لاحق','غير مذكور']),
}

SYSTEM = """أنت محلل بنود عقود عربية متخصص في فض النزاعات. استخرج من البنود المقدمة فقط.
لا تستنتج مدينة أو مؤسسة أو مهلة أو جهة فصل من القانون العام أو العرف.
إذا لم يذكر النص المعلومة فأجب «غير مذكور». اذكر المدة مع وحدتها كما وردت.
فرّق بين مسار حُسم نهائيًا، وبين خيارات تحكيم/قضاء لم يحدد أيها المختار،
وبين التحكيم المشروط باتفاق لاحق. لا تعتبر اتفاق التحكيم اللاحق بديلًا غير محسوم.
لا تخلط بين جهة الفصل في النزاع والوساطة أو التسوية الودية.
عبارات مثل «تعذر حله وديًا» و«فشل الحل الودي» تدل على وجود محاولة تسوية ودية قبل التصعيد.
لكل حقل أرجع value وevidence وclause_id.
أرجع كائن JSON بمفتاح fields فقط. الأدلة اقتباسات حرفية قصيرة من البند.
عند غياب دليل صريح اترك evidence وclause_id فارغين."""


def make_prompt(unit, items):
    """The notebook's request, without the risks section."""
    spec = '\n'.join(f'{k}: {q} | {options}' for k, (q, options) in FIELDS.items())
    source = '\n\n'.join(f'[{cid}] {txt}' for cid, txt in items)
    return f'الوحدة: {unit}\n\nالحقول:\n{spec}\n\nالبنود:\n{source}'


# ---- interface display (extraction/common/display.py) ----
SPEC = [(k, q, 'اختيار' if isinstance(o, list) else 'نص', o if isinstance(o, list) else None)
        for k, (q, o) in FIELDS.items()]
LABELS = {
    'dispute_forum': 'جهة الفصل في النزاع',
    'forum_selection': 'هل حُسمت جهة الفصل',
    'amicable_resolution': 'تسوية ودية قبل التصعيد',
    'amicable_deadline': 'مهلة التسوية الودية',
    'court_city': 'مدينة الاختصاص القضائي',
    'arbitration_institution': 'مؤسسة التحكيم',
}
WARN = {
    'dispute_forum': ['غير مذكور'],
    'forum_selection': ['بدائل غير محسومة'],
}
LISTS = []
