"""END questions — converted from end_experiment_v1.ipynb without changes to the questions, notes, rules text
or the schema and system prompt the notebook builds (only print lines removed).
tests/test_categories.py checks that SYSTEM and SCHEMA are identical to the notebook's.
"""
CATEGORY = 'END'
VERSION = 'v1'
MODEL = None  # None = the application default (BAYYINAH_LLM_MODEL)
EVIDENCE_IN_CLAUSE = True  # the notebook checks the quote inside the cited clause

SPEC = [
 ('termination_right','من يحق له إنهاء العقد؟','اختيار',['الطرف الأول فقط','الطرف الثاني فقط','كلا الطرفين','غير محدد']),
 ('termination_reasons','ما أسباب الإنهاء المذكورة؟','اختيار متعدد',['بسبب إخلال','دون سبب','باتفاق الطرفين','قوة قاهرة','أسباب أخرى','غير مذكور']),
 ('ordinary_notice','هل توجد مهلة إشعار للإنهاء العادي؟','اختيار',['نعم','لا','لا يوجد إنهاء عادي منصوص عليه','غير مذكور']),
 ('ordinary_notice_days','كم مدة الإشعار العادي بالأيام؟','رقم',None),
 ('cure_period','هل توجد مهلة لتصحيح الإخلال قبل الإنهاء؟','اختيار',['نعم','لا','غير مذكور']),
 ('earned_payment','ماذا يحدث لمستحقات الأعمال المنجزة عند الإنهاء؟','اختيار',['تُدفع المستحقات','لا تُدفع المستحقات','تُدفع بشروط أو جزئيًا','معالجة مشروطة أو جزئية','غير مذكور']),
 ('immediate_termination','هل ينص العقد صراحةً على السماح بالإنهاء الفوري دون مهلة إشعار مسبقة؟','اختيار',['نعم','لا']),
 ('immediate_cases','في أي حالات يسمح بالإنهاء الفوري؟','اختيار متعدد',['إخلال جسيم','إخلال عادي','دون سبب','أسباب أخرى','غير مذكور']),
 ('termination_distinction','هل تختلف شروط أو آثار الإنهاء بسبب الإخلال عن الإنهاء دون سبب؟','اختيار',['نعم، تختلف','لا، لا تختلف','ذُكر نوع واحد فقط','غير واضح']),
]

NOTES = {
 'termination_right':'حدد الطرف الأول أو الثاني كما ورد في العقد، ولا تفترض أنه العميل أو مقدم الخدمة.',
 'termination_reasons':'اختر كل الأسباب الصريحة فقط. لا تجمع غير مذكور مع خيارات أخرى.',
 'ordinary_notice':'الإشعار للإنهاء العادي فقط؛ إنذار الإخلال ومهلة التصحيح لا يعدان إشعار إنهاء عادي.',
 'ordinary_notice_days':'عدد الأيام المصرح به للإنهاء العادي فقط؛ null عند عدم ذكر مدة أو عند عدم وجود إنهاء عادي. لا تخمن.',
 'cure_period':'فرّق بين مهلة تصحيح الإخلال وبين إشعار الإنهاء العادي.',
 'immediate_termination':'اختر نعم فقط إذا نص العقد صراحة على السماح بالإنهاء الفوري دون مهلة إشعار مسبقة. اختر لا إذا لم يوجد نص صريح يسمح بذلك، سواء اشترط إشعارًا مسبقًا أو سكت عن المسألة. المقصود مهلة الإشعار المسبقة، وليس مجرد إبلاغ الطرف الآخر بقرار الإنهاء.',
 'immediate_cases':'اختر غير مذكور وحده إذا لم يذكر النص حالات إنهاء فوري.',
 'termination_distinction':'إذا ورد نوع واحد فقط فاختر ذُكر نوع واحد فقط، وليس لا تختلف.',
}

ITEMS_NAME = 'items'

RULES_TXT = f'''أنت تستخرج معلومات من بنود فئة «{CATEGORY}» لعقد واحد. كل بند يبدأ بمعرّفه بين [ ].
اعتمد على البنود المرسلة فقط، ولا تفترض حقوقًا أو التزامات غير منصوص عليها. التزم بالخيارات حرفيًا.
في سؤال immediate_termination تحديدًا، تعني «لا» عدم وجود سماح صريح بالإنهاء الفوري دون مهلة إشعار مسبقة، ولا تعني بالضرورة وجود منع قانوني.
لكل إجابة ضع value و evidence اقتباسًا حرفيًا متصلًا من النص و clause رقم البند الذي ورد فيه الاقتباس.
إذا كانت المعلومة غائبة اترك evidence و clause فارغين. إذا كان السؤال متعدد الاختيارات، ضع قائمة، ولا تجمع «غير مذكور» مع غيره.
مدة الإشعار العادي تختلف عن مهلة تصحيح الإخلال. لا تفترض أن الطرف الأول هو العميل.
لا تدرج أرقام حسابات أو بيانات هوية.
'''

# ---- request and schema built from the questions above ----
GEN = [s for s in SPEC if not s[0].startswith('item.')]
ITM = [s for s in SPEC if s[0].startswith('item.')]

def vtype(t, o):
    if t == 'اختيار':
        return {'type':'string','enum':o}
    if t == 'اختيار متعدد':
        return {'type':'array','items':{'type':'string','enum':o}}
    if t == 'رقم':
        return {'type':['number','null']}
    return {'type':'string'}

def obj(props):
    return {
        'type':'object',
        'properties':props,
        'required':list(props),
        'additionalProperties':False
    }

props = {
    k:obj({
        'value':vtype(t,o),
        'evidence':{'type':'string'},
        'clause':{'type':'string'}
    })
    for k,q,t,o in GEN
}

props['other_terms'] = {
    'type':'array',
    'items':obj({
        'text':{'type':'string'},
        'clause':{'type':'string'}
    })
}

SCHEMA = obj(props)

def qline(k,q,o):
    return (
        f'- {k}: {q}'
        + (f" (الخيارات: {' / '.join(o)})" if o else '')
        + (f' — {NOTES[k]}' if k in NOTES else '')
    )

SYSTEM = (
    RULES_TXT
    + '\nالأسئلة (لكل سؤال value و evidence و clause):\n'
    + '\n'.join(qline(k,q,o) for k,q,t,o in GEN)
    + '\nother_terms: شروط END الأخرى مع رقم البند.'
)

for k,q,t,o in SPEC:
    assert t in ('اختيار','اختيار متعدد','رقم','نص')
    assert (o is not None) == (t in ('اختيار','اختيار متعدد'))


# ---- interface display (extraction/common/display.py) ----
LABELS = {
    'termination_right': 'من يحق له إنهاء العقد',
    'termination_reasons': 'أسباب الإنهاء',
    'ordinary_notice': 'مهلة الإشعار للإنهاء العادي',
    'ordinary_notice_days': 'مدة الإشعار بالأيام',
    'cure_period': 'مهلة لتصحيح الإخلال',
    'earned_payment': 'مستحقات العمل المنجز عند الإنهاء',
    'immediate_termination': 'الإنهاء الفوري دون إشعار',
    'immediate_cases': 'حالات الإنهاء الفوري',
    'termination_distinction': 'التفريق بين الإنهاء لسبب ودون سبب',
}
WARN = {
    'earned_payment': ['لا تُدفع المستحقات', 'غير مذكور'],
    'ordinary_notice': ['لا'],
    'immediate_termination': ['نعم'],
}
LISTS = [
    {'key': 'other_terms', 'title': 'شروط أخرى عن الإنهاء', 'columns': [('clause', 'البند'), ('text', 'النص')]},
]
