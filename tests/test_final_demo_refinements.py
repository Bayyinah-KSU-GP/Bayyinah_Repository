import sys
from pathlib import Path
from copy import deepcopy
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app/backend'))
import findings
from explain import risks

def test_scope_context():
    texts = ['إعداد دليل الهوية (الألوان والخطوط وطريقة استخدام الشعار).','تصميم بطاقة العمل والورق الرسمي والظرف.','تسليم الملفات المفتوحة للتصاميم.']
    units = [{'title':'المادة الثانية: نطاق العمل','text':t,'categories':['CLIENT'] if i==2 else ['OTHER']} for i,t in enumerate(texts)]
    units += [{'title':'التزامات العميل','text':'تسليم الملفات المفتوحة للتصاميم.','categories':['CLIENT']}, {'title':'نطاق العمل','text':'تقديم العميل المعلومات اللازمة','categories':['CLIENT']}]
    findings.reconcile_categories(units)
    assert all('SCOPE' in u['categories'] for u in units[:3])
    assert units[2]['categories']==['SCOPE']
    assert units[3]['categories']==['CLIENT']

def test_explanation_preserves_impact_and_fallback(monkeypatch):
    monkeypatch.setenv('BAYYINAH_EXPLAIN_RISKS','on')
    a=[{'risks':[{'risk_id':'PAY-R5','found':True,'basis':'absent','name':'تأخر الدفع'}]}]
    findings.explain_risks(a)
    old=deepcopy(a)
    monkeypatch.setattr(risks.llm,'call_json',lambda *a,**k: {'items':[{'id':'0','explanation':'قد يتأخر تحصيل المستحقات دون إجراء تعاقدي واضح.'}]})
    risks.enrich(a,[],client=object())
    r=a[0]['risks'][0]
    assert 'لم نجد في البنود المحللة' in r['why']
    assert findings._RISK_IMPACTS['PAY-R5'] in r['why']
    assert 'قد يتأخر تحصيل المستحقات' in r['why']
    assert {k:v for k,v in r.items() if k!='why'}=={k:v for k,v in old[0]['risks'][0].items() if k!='why'}
    monkeypatch.setattr(risks.llm,'call_json',lambda *a,**k: {'items':[]})
    fallback=deepcopy(old); risks.enrich(fallback,[],client=object()); assert fallback==old

    for value in [old[0]['risks'][0]['why'], 'لم نجد في البنود المحللة شرطًا واضحًا.', None]:
        monkeypatch.setattr(risks.llm,'call_json',lambda *a,**k: {'items':[{'id':'0','explanation':value}]})
        fallback=deepcopy(old); risks.enrich(fallback,[],client=object()); assert fallback==old


def test_final_presentation_only():
    a = [{'risks': [{'risk_id': rid, 'found': True, 'basis': basis, 'name': 'original', 'kind': 'تنبيه', 'quotes': quotes} for rid, basis, quotes in [('PAY-R5','absent',[]), ('TIME-R02','absent',[]), ('CHG-R02','absent',[]), ('CHG-R03','absent',[]), ('PAY-R1B','clause',['quote'])]]}]
    old = deepcopy(a)
    findings.explain_risks(a)
    for r, before in zip(a[0]['risks'], old[0]['risks']):
        assert {k:v for k,v in r.items() if k not in ('why','name')} == {k:v for k,v in before.items() if k != 'name'}
        assert findings._RISK_IMPACTS[r['risk_id']] in r['why']
    assert len({r['why'].split('.')[0] for r in a[0]['risks'][:4]}) == 4
    assert 'مهلة للسداد' in a[0]['risks'][-1]['name']
