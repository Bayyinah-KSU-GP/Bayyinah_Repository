"""Preamble text checks: copied unchanged from Nour's notebook (Bayyinah_Preamble_Universal_v4_2.ipynb).

Generated from the notebook by source segment, not retyped. tests/test_preamble.py checks that every function and
constant here is the notebook's. Cells: cell04 (records), cell07 (Arabic repair and quality flags),
cell09 (evidence check, blank-date rule, final clean-up).

Not taken from the notebook: reading the file (the application already splits the contract), the checks on page
images, and the whole-document name audit (up to 30 model calls per contract). The one function below that is not
the notebook's, vision_check_broken_party_name, returns what the notebook returns when the image check is off.
"""
import re
import unicodedata

FIELDS = ['contract_title','contract_date','contract_city','first_party_name','first_party_role','second_party_name','second_party_role']

MISSING='غير مذكور'; BLANK='خانة غير معبأة'; REVIEW='يحتاج مراجعة'

def normalize(s):
    s=unicodedata.normalize('NFKC',str(s or ''))
    s=re.sub(r'[\u064b-\u065f\u0670\u0640]', '', s)
    return re.sub(r'\s+', ' ', s).strip()

def record(value=REVIEW, status='needs_review', evidence='', method='none'):
    # evidence_raw keeps the text exactly as quoted; evidence is cleaned for display in finalize_fields.
    return {'value':value,'status':status,'evidence':evidence,'evidence_raw':evidence,'method':method,'quality_flags':[]}

_AR = '\u0621-\u064A'

_PFX = '([وفبك]?)'

_REPAIR_RULES = [
    (re.compile(rf'(?<![{_AR}]){_PFX}ا([أإآ])ل'), r'\1ال\2'),      # األول -> الأول, اإلقرار -> الإقرار
    (re.compile(rf'(?<![{_AR}]){_PFX}اال'), r'\1الا'),               # االتفاق -> الاتفاق
    (re.compile(rf'(?<![{_AR}]){_PFX}امل(?![أإ])'), r'\1الم'),       # املنتج -> المنتج, املوافق -> الموافق
    (re.compile(rf'(?<![{_AR}]){_PFX}هللا(?![{_AR}])'), r'\1الله'),  # هللا -> الله, بهللا -> بالله
]

_BIDI_TATWEEL = re.compile(r'[\u200e\u200f\u202a-\u202e\u2066-\u2069\u0640]')

_CTRL = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]')   # control chars, excluding tab/newline/CR

_ARTIFACT = re.compile(rf'(?<![{_AR}])[وفبك]?(?:ا[أإآ]ل|اال|امل(?![أإ])|هللا)')

def repair_arabic_text(s):
    s=unicodedata.normalize('NFKC',str(s or ''))
    s=_BIDI_TATWEEL.sub('',s)
    for rx,rep in _REPAIR_RULES: s=rx.sub(rep,s)
    return s

def quality_flags(s):
    s=str(s or ''); flags=[]
    if '\ufffd' in s: flags.append('replacement_char')
    if _CTRL.search(s): flags.append('control_char')
    if _ARTIFACT.search(s): flags.append('arabic_ligature_artifact')
    return flags

def evidence_is_damaged(ev):
    ev=str(ev or '')
    flags=quality_flags(ev)
    if 'replacement_char' in flags or 'control_char' in flags: return True
    marks=len(re.findall(r'[\u064b-\u065f\u0670]', ev))      # stray vowel marks = garbled extraction
    letters=sum(c.isalpha() for c in ev) or 1
    return marks>=4 and marks/letters>0.04

def clean_evidence(s):
    s=unicodedata.normalize('NFKC',str(s or ''))
    s=re.sub(r'[\u064b-\u065f\u0670\u0640\u200e\u200f\u202a-\u202e\u2066-\u2069\ufffd]', '', s)
    s=_CTRL.sub('',s)
    return re.sub(r'\s+',' ',s).strip()

def is_explicitly_blank_conclusion_date(text):
    """Detect empty date components near execution phrases, not signature blocks.

    A printed year by itself is NOT a complete execution date. Conservative:
    this rule only upgrades review -> blank; never guesses a date.
    """
    opening = normalize(text[:6500]).translate(str.maketrans('٠١٢٣٤٥٦٧٨٩','0123456789'))
    markers = list(re.finditer(r'(?:بتاريخ|بتار\s*يخ|تم\s+إبرام|تم\s+ابرام|حرر\s+هذا\s+العقد|حُرِّر\s+هذا\s+العقد|الموافق|في\s+يوم)', opening))
    for marker in markers:
        context = opening[max(0,marker.start()-60):marker.end()+180]
        # No evidence of a blank execution-date field near this marker.
        if re.search(r'(?:0\s*0|[_…\.]{2,})\s*/\s*(?:0\s*0|[_…\.]{2,})',context):
            return True
        if re.search(r'/\s*\.{2,}\s*/\s*\.{2,}',context):
            return True
        if re.search(r'(?:/\s*\.{2,}){2}|(?:\.{2,}\s*/){2}',context):
            return True
    return False

def verify_model_fields(raw,text):
    out={}; norm=normalize(text)
    for field in FIELDS:
        obj=raw.get(field,{}) if isinstance(raw,dict) else {}
        if not isinstance(obj,dict):obj={}
        status=obj.get('status','needs_review'); value=str(obj.get('value') or REVIEW)
        evidence=str(obj.get('evidence') or '').strip()
        if status in ('found','blank') and evidence and normalize(evidence) in norm and (status != 'blank' or value == BLANK):
            out[field]=record(value,status,evidence,'semantic_verified_evidence')
        elif status=='missing':
            out[field]=record(MISSING,'missing','','semantic_unverified_absence')
        else:out[field]=record(REVIEW,'needs_review',evidence,'evidence_not_verified')
    # Deterministic correction only for explicit unfilled conclusion-date placeholders.
    # This is independent of document title, filename, or expected Gold answer.
    date=out['contract_date']
    if date['status']=='needs_review' and is_explicitly_blank_conclusion_date(text):
        evidence=date['evidence'] or 'Unfilled conclusion-date placeholder in introduction'
        out['contract_date']=record(BLANK,'blank',evidence,'placeholder_rule_reviewable')
    return out

def clean_arabic_output(value):
    import unicodedata, re
    v=unicodedata.normalize('NFKC', str(value or ''))
    v=re.sub(r'[\u064b-\u065f\u0670\u0640]', '', v)
    v=re.sub(r'[\u200e\u200f\u202a-\u202e\u2066-\u2069]', '', v)
    v=re.sub(r'\s+', ' ', v).strip()
    return v

def name_has_broken_source(value):
    import re
    # Control characters embedded inside a supposed name often represent lost glyphs.
    return bool(re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\ufffd]', str(value or '')))

def finalize_fields(path, fields, notes):
    for f in FIELDS:
        e=fields[f]
        if e['status']=='found':
            if f in ('first_party_name','second_party_name') and name_has_broken_source(e['value']):
                fixed,issue=vision_check_broken_party_name(path,f,e)
                fields[f]=e=fixed
                if issue: notes.append(issue)
            else:
                e['value']=repair_arabic_text(clean_arabic_output(e['value']))
                if {'replacement_char','control_char'} & set(quality_flags(e['value'])):
                    fields[f]=e=record(REVIEW,'needs_review',e.get('evidence_raw',''),'value_text_corrupted')
                    notes.append(f+': value contained damaged characters; marked for review')
        raw=e.get('evidence_raw') or e.get('evidence','')
        flags=(['damaged_evidence'] if evidence_is_damaged(raw) else [])
        flags+=[x for x in quality_flags(raw) if x not in flags]
        e['evidence_raw']=raw; e['evidence']=clean_evidence(raw); e['quality_flags']=flags
    return fields


def vision_check_broken_party_name(path, field, existing):
    """The notebook's result when the image check is off (ENABLE_VISION_REVIEW = False): the name is left for review."""
    return record(REVIEW,'needs_review',existing.get('evidence',''),'unverified_corrupted_name'), 'Visual name verification unavailable'
