"""COPY — converted from copy_experiment_v3.ipynb (Batool's version on gpt-6.1-sol) without changes.

In this notebook the model answers the questions and also decides the three risks; the application runs it the
same way (extraction/common/model_risks.py). FIELDS, RISKS, SYSTEM, make_prompt and the evidence check are the
notebook's text; tests/test_model_risk_categories.py checks they are identical.
"""
import re
import unicodedata

CATEGORY = 'COPY'
VERSION = 'v1-gpt-6.1-sol'
MODEL = None   # None = the application default (BAYYINAH_LLM_MODEL); notebook model: gpt-6.1-sol

FIELDS = {
 'copy_count': ('كم عدد نسخ العقد المنصوص عليها؟', 'عدد صحيح أو null'),
 'copy_distribution': ('كيف توزع النسخ بين الأطراف؟', ['نسخة لكل طرف','توزيع آخر','غير مذكور']),
 'copy_format': ('ما شكل نسخ العقد المنصوص عليه؟', ['ورقية','إلكترونية','ورقية أو إلكترونية','غير مذكور']),
 'copy_language': ('ما لغة نسخ العقد المذكورة؟', ['العربية','العربية ولغة أخرى','غير مذكور']),
 'electronic_signature': ('هل ورد نص عن حجية التوقيع الإلكتروني؟', ['نعم','غير مذكور']),
 'signature_requirement': ('هل نص البند على توقيع الطرفين على العقد؟', ['نعم','غير مذكور']),
}
RISKS = {
 'COPY-R01': 'وجود لغتين معتمدتين أو أكثر دون تحديد اللغة التي تسود عند التعارض',
 'COPY-R02': 'سماح صريح باعتماد نسخ مختلفة المحتوى أو الالتزامات دون توحيد النص',
 'COPY-R03': 'سماح صريح بتعديل أو استبدال نسخة العقد بعد التوقيع دون موافقة جميع الأطراف',
}

RISK_KIND = {'COPY-R01': 'تنبيه', 'COPY-R02': 'خطر', 'COPY-R03': 'خطر'}   # levels from the taxonomy

def normalize_text(value):
    s = unicodedata.normalize('NFKC', str(value or ''))
    s = re.sub(r'[\u064b-\u065f\u0670\u0640]', '', s)
    s = re.sub('[إأآ]', 'ا', s).replace('ى','ي').replace('ة','ه')
    return re.sub(r'\s+', ' ', re.sub(r'[^\w]+',' ',s)).strip()


def evidence_valid(quote, clause_id, items):
    if not quote or not clause_id: return False
    candidates = [text for cid,text in items if str(cid)==str(clause_id)]
    return bool(candidates and normalize_text(quote) in normalize_text(candidates[0]))


SYSTEM = """أنت محلل بنود تعاقدية عربية. استخرج المعلومات المذكورة صراحة فقط من البنود المقدمة.
لا تستنتج معلومات من العرف أو من أجزاء العقد غير المقدمة. عند عدم ذكر المعلومة استخدم "غير مذكور"،
وعدد النسخ غير المذكور يساوي null. لا تخلط لغة العقد مع القانون الواجب التطبيق.
أجب بكائن JSON فقط، بمفتاحين fields وrisks. لكل حقل أرجع value وevidence وclause_id.
لكل خطر أرجع detected (قيمة منطقية) وevidence وclause_id.
لا تطلق خطرًا بسبب غياب نص وحده: COPY-R02 وCOPY-R03 يتطلبان سماحًا صريحًا.
COPY-R01 يتطلب وجود أكثر من لغة معتمدة دون أولوية عند التعارض؛ مجرد السماح بلغة إضافية
مع تحديد العربية لغة معتمدة ليس خطرًا. الأدلة مقتطفات حرفية من النص، أو سلسلة فارغة عند الغياب."""


def make_prompt(unit, items):
    spec = '\n'.join(f'{k}: {q} | {options}' for k,(q,options) in FIELDS.items())
    risks = '\n'.join(f'{k}: {desc}' for k,desc in RISKS.items())
    source = '\n\n'.join(f'[{cid}] {txt}' for cid,txt in items)
    return f'الوحدة: {unit}\n\nالحقول:\n{spec}\n\nالأخطار:\n{risks}\n\nالبنود:\n{source}'


def evidence_ok(quote, clause_id, items):
    return evidence_valid(quote, clause_id, items)


# ---- interface display (extraction/common/display.py) ----
SPEC = [(k, q, 'اختيار' if isinstance(o, list) else 'نص', o if isinstance(o, list) else None) for k, (q, o) in FIELDS.items()]
LABELS = {
    'copy_count': 'عدد نسخ العقد',
    'copy_distribution': 'توزيع النسخ',
    'copy_format': 'شكل النسخ',
    'copy_language': 'لغة العقد',
    'electronic_signature': 'حجية التوقيع الإلكتروني',
    'signature_requirement': 'توقيع الطرفين',
}
WARN = {}
LISTS = []
