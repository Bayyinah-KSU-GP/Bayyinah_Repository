"""تقييم استخراج الدفع على الإجابات المرجعية (13 عقد تطوير + 20 وحدة مؤلفة).

التشغيل من مجلد المستودع (المفتاح يُقرأ من app/backend/.env أو من متغير البيئة OPENAI_API_KEY):
    python -m extraction.pay.code.eval                # يشغّل النموذج ويحفظ النتائج ثم يقيّم
    python -m extraction.pay.code.eval --no-run       # يقيّم نتائج محفوظة فقط

الاختبار أعمى: النموذج يستقبل النصوص فقط (gold/pay_v2_inputs.json)، والإجابات المرجعية
(gold/pay_v2_gold.json) ما تُفتح إلا بعد التشغيل في مرحلة المقارنة.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from extraction.common.llm import DEFAULT_MODEL
from extraction.common.units import clauses_text, from_legacy_unit
from extraction.pay.code.extract import GENERAL_KEYS, extract
from extraction.pay.code.postprocess import postprocess
from extraction.pay.code.risks import INSTALLMENT_DEPENDENT, RISKS, evaluate, num
from extraction.pay.code.schema import GENERAL, PROMPT_VERSION

HERE = Path(__file__).parent
ENV_FILE = HERE.parents[2] / "app" / "backend" / ".env"


def load_env():
    """يقرأ المفتاح من ملف .env حق الباك إند إذا موجود (بدون ما ينكتب المفتاح في أي مكان ثاني)."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    if ENV_FILE.exists():
        load_dotenv(ENV_FILE)
INPUTS = HERE / "gold" / "pay_v2_inputs.json"
GOLD = HERE / "gold" / "pay_v2_gold.json"


def run_model(model: str, results_path: Path) -> dict:
    res = json.loads(results_path.read_text(encoding="utf-8")) if results_path.exists() else {}
    units = json.loads(INPUTS.read_text(encoding="utf-8"))
    todo = [u for u in units if res.get(u["unit"]) is None]
    print(f"== {model}: باقي {len(todo)} من {len(units)}")
    for n, u in enumerate(todo, 1):
        r = extract(from_legacy_unit(u), model=model)
        res[u["unit"]] = r["fields"]
        results_path.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
        print(f"  {n}/{len(todo)} {u['unit']} {'✓' if r['fields'] else '✗'}")
    return res


def eqnum(a, b):
    a, b = num(a), num(b)
    return (a is None and b is None) or (a is not None and b is not None and abs(a - b) < 0.5)


def _money(i):
    return num(i.get("amount")), num(i.get("percent"))


def _inst_scores(gi: list, pi: list) -> dict:
    """الدفعات تُقارن بالمحتوى مو بالعدد: المحفزات، المهل، المبالغ أو النسب."""
    trig = {t for i in gi for t in i["triggers"]} == {t for i in pi for t in i["triggers"]}
    days = sorted(x for x in (num(i["days"]) for i in gi) if x is not None) == \
        sorted(x for x in (num(i["days"]) for i in pi) if x is not None)
    ga = sorted(a for a, _ in map(_money, gi) if a is not None)
    pa = sorted(a for a, _ in map(_money, pi) if a is not None)
    gp = sorted(p for _, p in map(_money, gi) if p is not None)
    pp = sorted(p for _, p in map(_money, pi) if p is not None)
    money = (bool(ga) and ga == pa) or (bool(gp) and gp == pp) or not (ga or gp or pa or pp)
    return {"المحفزات": trig, "المهل": days, "المبالغ": money}


def compare(res: dict) -> dict:
    """يقارن مخرجات النموذج بالإجابات المرجعية — نفس مقاييس التجربة (الخلية 16 في الدفتر):
    دقة الحقول، الدفعات، نسبة الأدلة الموجودة فعلًا في النص، والأخطار (صحيح/كاذب/فات/مراجعة) لكل مصدر."""
    from extraction.common.evidence import found
    from extraction.pay.code.risks import evidence_gate, to_values

    gold = json.loads(GOLD.read_text(encoding="utf-8"))
    units = {u["unit"]: u for u in json.loads(INPUTS.read_text(encoding="utf-8"))}
    report: dict = {}
    for uid, g in gold.items():
        out = res.get(uid)
        if out is None:
            continue
        out = postprocess(out)  # نفس اللي يصير في extract() — عشان النتائج المحفوظة الخام تنقاس بنفس الطريقة
        src = units[uid].get("source", "؟")
        R = report.setdefault(src, {"حقول": [0, 0], "دفعات": {"المحفزات": [0, 0], "المهل": [0, 0], "المبالغ": [0, 0]},
                                    "أدلة": [0, 0], "أخطار": {"صحيح": 0, "إنذار كاذب": 0, "فات": 0, "يحتاج مراجعة": 0}})
        ex = g.get("exclude", {})
        d = to_values(out, GENERAL_KEYS)
        text = clauses_text(from_legacy_unit(units[uid]))
        # الحقول
        for k, q, t, o in GENERAL:
            if k in ex or t == "نص":
                continue
            pv, gv = d[k], g[k]
            ok = set(pv or []) == set(gv or []) if k == "late_effects" else (eqnum(pv, gv) if t == "رقم" else pv == gv)
            R["حقول"][0] += ok
            R["حقول"][1] += 1
        # الدفعات
        if "inst" not in ex:
            for name, ok in _inst_scores(g["inst"], d["inst"]).items():
                R["دفعات"][name][0] += ok
                R["دفعات"][name][1] += 1
        # الأدلة
        evs = [out[k]["evidence"] for k, *_ in GENERAL if str(out[k]["evidence"]).strip()]
        evs += [i["evidence"] for i in out["installments"]]
        for e in evs:
            R["أدلة"][0] += found(e, text)
            R["أدلة"][1] += 1
        # الأخطار
        fired, gate, exp = evaluate(d), evidence_gate(out, text), set(g["expected_risks"])
        for code in RISKS:
            if "inst" in ex and code in INSTALLMENT_DEPENDENT:
                continue
            f = fired[code]
            rv = f and code in gate and not gate[code]
            pred = f and not rv
            R["أخطار"]["يحتاج مراجعة"] += rv
            R["أخطار"]["صحيح"] += (code in exp) and pred
            R["أخطار"]["إنذار كاذب"] += (code not in exp) and pred
            R["أخطار"]["فات"] += (code in exp) and not pred

    def rate(x):
        return round(x[0] / x[1], 3) if x[1] else None

    return {src: {"دقة الحقول": rate(R["حقول"]),
                  "الدفعات": {k: rate(v) for k, v in R["دفعات"].items()},
                  "الأدلة الموجودة في النص": rate(R["أدلة"]),
                  "الأخطار": R["أخطار"]} for src, R in report.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--no-run", action="store_true")
    a = ap.parse_args()
    load_env()
    # النتائج لكل إصدار في ملف مستقل: التشغيل يكمل من حيث وقف، وما يقيّم نتائج إصدار قديم بالغلط
    path = HERE / "gold" / f"results_{a.model}_{PROMPT_VERSION}.json"
    res = json.loads(path.read_text(encoding="utf-8")) if a.no_run else run_model(a.model, path)
    print(json.dumps(compare(res), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
