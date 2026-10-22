"""LIAB — converted from liab_experiment_v2.ipynb (Batool's version on gpt-6.1-sol) without changes.

In this notebook the model answers the questions and also decides the three risks; the application runs it the
same way (extraction/common/model_risks.py). The notebook reads its questions from the guide sheet of
liab_gold.xlsx (column «القيم المتوقعة» is the answer format shown to the model); FIELDS below is that sheet.
RISKS, SYSTEM, prompt_for and the evidence check are the notebook's text; tests/test_model_risk_categories.py
checks they are identical.
"""
import re
import unicodedata

CATEGORY = 'LIAB'
VERSION = 'v2-gpt-6.1-sol'
MODEL = None   # None = the application default (BAYYINAH_LLM_MODEL); notebook model: gpt-6.1-sol

FIELDS = {
 "warranty": (
  "هل ينص البند على ضمان صريح؟",
  "نعم / لا"
 ),
 "defect_repair": (
  "هل يلزم البند أحد الأطراف بإصلاح العيوب أو الأخطاء؟",
  "نعم / لا"
 ),
 "liable_party": (
  "هل يحدد البند الطرف الذي يتحمل المسؤولية؟",
  "نعم / لا"
 ),
 "compensation": (
  "هل ينص البند على حق أحد الأطراف في التعويض؟",
  "نعم / لا"
 ),
 "penalty": (
  "هل ينص البند على غرامة أو شرط جزائي؟",
  "نعم / لا"
 ),
 "cap": (
  "هل يحدد البند سقفًا ماليًا للمسؤولية أو الغرامة؟",
  "نعم / لا"
 ),
 "exclusion": (
  "هل يتضمن البند إعفاءً أو استثناءً صريحًا من المسؤولية؟",
  "نعم / لا"
 ),
 "penalty_value": (
  "ما قيمة الغرامة أو نسبتها؟",
  "قيمة الغرامة أو نسبتها كما وردت في النص / غير مذكور"
 )
}

RISKS = {
 'LIAB-R01': 'نص صريح على إسقاط التعويض عند إنهاء العقد أو الإخلال، دون تقييد واضح لنطاقه',
 'LIAB-R02': 'اشتراط تقديم المطالبة بالأضرار خلال مهلة قصيرة لا تتجاوز سبعة أيام',
 'LIAB-R03': 'سقوط حق المطالبة بالتعويض بسبب عدم تقديم المطالبة خلال مهلة محددة',
}

RISK_KIND = {'LIAB-R01': 'خطر', 'LIAB-R02': 'تنبيه', 'LIAB-R03': 'خطر'}   # levels from the taxonomy

def norm(s):
 s=unicodedata.normalize('NFKC',str(s or ''))
 s=re.sub(r'[\u064b-\u065f\u0670\u0640]','',s)
 s=re.sub('[إأآ]','ا',s).replace('ى','ي').replace('ة','ه')
 return re.sub(r'\s+',' ',re.sub(r'[^\w%]+',' ',s)).strip()

def clean_evidence(quote, clause_id, clauses):
 quote=str(quote or '').strip()
 cid=str(clause_id or '').strip()
 if quote.startswith(f'[{cid}] '):
  candidate=quote[len(cid)+3:].strip()
  if any(str(k)==cid and candidate in str(txt) for k,txt in clauses):
   return candidate
 return quote

def exact_evidence(quote, clause_id, clauses):
 if not str(quote or '').strip() or not str(clause_id or '').strip():return False
 quote=clean_evidence(quote,clause_id,clauses)
 return '...' not in quote and '…' not in quote and any(str(cid)==str(clause_id) and quote in str(txt) for cid,txt in clauses)

def evidence_status(quote, cid, clauses, required):
    if not required and not str(quote or '').strip(): return 'غير مطلوب'
    if not str(quote or '').strip(): return 'دليل مفقود'
    if '...' in str(quote) or '…' in str(quote): return 'اقتباس غير متصل'
    return 'صحيح' if exact_evidence(quote,cid,clauses) else 'غير موجود حرفيًا'

SYSTEM = """أنت محلل نصوص عقود عربية متخصص في الضمان وحدود المسؤولية.
استخرج المعلومات من النص المقدم فقط دون استنتاج أحكام أو التزامات غير مذكورة.
لكل حقل أرجع value و evidence و clause_id. الأسئلة السبعة الأولى: «نعم» أو «لا» حصراً.
إذا لم يرد شرط صريح فأجب «لا»، وليس «غير مذكور». عند «لا» اترك الدليل فارغاً.
penalty_value: أرجع مبلغ/نسبة الغرامة وطريقة حسابها وحدها الأعلى إن ورد، وإلا «غير مذكور». لا تحذف قيمة الغرامة اليومية أو السقف المالي. وذكر 10% في نص يسمح بتجاوزها ليس سقفًا.
لا تخلط بين مبلغ العقد والغرامة؛ ولا بين التعويض والغرامة؛ ولا بين حد الغرامة وحد المسؤولية.
ذكر «فترة الضمان» صراحةً يدل على وجود ضمان حتى دون كلمة «يضمن». لكن وجود إصلاح عيوب دون أي ذكر للضمان لا يثبت ضمانًا صريحًا.
الغرامات الجمركية أو الحكومية التي يتحملها طرف نتيجة مخالفته ليست شرطًا جزائيًا تعاقديًا ما لم ينشئ البند جزاءً ماليًا بين طرفي العقد. خصم تكاليف إصلاح الأخطاء من المستحقات أو تجاوزها نسبة 10% لا يعني غرامة أو سقفًا للمسؤولية. إصلاح الإخلال بالعقد أو تصحيح المخالفة أو الحالة التعاقدية ليس إصلاح عيوب العمل أو أخطاء المنتج، حتى لو استُخدمت كلمة «إصلاح الخلل» أو «إصلاحه». أما إلزام المطور بإصلاح عيوب البرمجيات خلال الضمان فهو إصلاح عيوب صريح.
حق التعويض لا يثبت لمجرد ورود عبارة «دون تعويضات» أو «لا يحق له التعويض». تحديد الطرف المسؤول يشمل تحميل طرف تبعات أخطائه أو تقصيره أو خصم تكلفة عدم توفيره متطلبات العقد من مستحقاته، حتى لو لم ترد كلمة مسؤولية حرفيًا. مجرد التزام المطور بإصلاح عيوب البرمجيات خلال الضمان لا يعني تحديد الطرف الذي يتحمل المسؤولية عن خطأ أو تقصير؛ فهذه إجابة ضمان وإصلاح عيوب فقط.
الإعفاء المشروط من المسؤولية قد يكون استثناءً، لكنه ليس خطرًا تلقائيًا.
لا تستخرج مدة الضمان؛ هذا السؤال غير موجود.
لكل خطر أرجع detected بقيمة منطقية و evidence و clause_id.
LIAB-R01: نص صريح بإسقاط التعويض عند الفسخ أو الإخلال؛ لا يكفي غياب ذكر التعويض.
LIAB-R02: اشتراط المطالبة بالأضرار خلال سبعة أيام أو أقل؛ لا تكفي مهلة تنفيذ أو إشعار عادية.
LIAB-R03: النص صراحةً على سقوط أو التنازل عن حق التعويض عند فوات مهلة مطالبة؛ يشمل «يُعدّ المقاول متنازلاً عن أي تعويض لا يطالب به خلال (30) ثلاثين يوماً». لا تكفي مهلة مطالبة دون أثر سقوط صريح. إذا تحققت العبارة فـ detected=true مع اقتباسها حرفيًا.
لا تطلق خطرًا لأن البند لا يتضمن ضمانًا أو سقفًا ماليًا.
الأدلة لا تبدأ برقم البند بين أقواس مثل [D05-016]؛ رقم البند يوضع في clause_id فقط. الأدلة اقتباس متصل من النص حرفيًا بحروفه ومسافاته وعلامات ترقيمه، ممنوع استخدام (...) أو (…) أو إعادة صياغة أو حذف وسط الاقتباس. عند نعم اذكر دليلًا واضحًا؛ وعند لا اتركه فارغًا. مع رقم البند نفسه.
أرجع JSON بمفتاحين fields وrisks فقط."""

def prompt_for(unit,clauses):
 qs='\n'.join(f'{k}: {q} | القيم: {v}' for k,(q,v) in FIELDS.items())
 rs='\n'.join(f'{k}: {v}' for k,v in RISKS.items())
 body='\n\n'.join(f'[{cid}] {txt}' for cid,txt in clauses)
 return f'الوحدة: {unit}\n\nالأسئلة:\n{qs}\n\nالأخطار:\n{rs}\n\nالنص:\n{body}'


def make_prompt(unit, items):
    return prompt_for(unit, items)


def clean_quote(quote, clause_id, items):
    return clean_evidence(quote, clause_id, items)


def evidence_ok(quote, clause_id, items):
    return evidence_status(quote, clause_id, items, True) == 'صحيح'


# ---- interface display (extraction/common/display.py) ----
SPEC = [(k, q, 'نص', None) for k, (q, o) in FIELDS.items()]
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
LISTS = []
