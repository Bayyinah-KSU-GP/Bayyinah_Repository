"""Preamble (PRE): the code is Nour's notebook (checked here), plus the team's provider and service questions."""
import ast
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from extraction.pre.code import checks, extract, spec  # noqa: E402

NOTEBOOK = ROOT / "extraction" / "pre" / "experiments" / "pre_experiment_v4.2.ipynb"
CELLS = {c["id"]: "".join(c["source"]) for c in json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]}


def _defs(code):
    out = {}
    for node in ast.parse(code).body:
        if isinstance(node, ast.FunctionDef):
            out[node.name] = ast.dump(node)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    out[t.id] = ast.dump(node)
    return out


def test_instructions_are_the_notebooks():
    g = {}
    exec(CELLS["cell09"].splitlines()[0], g)
    assert spec.SYSTEM_PROMPT == g["SYSTEM_PROMPT"]


def test_checks_are_the_notebooks():
    notebook = {}
    for cell in ("cell04", "cell07", "cell09"):
        notebook.update(_defs(CELLS[cell]))
    ours = _defs((ROOT / "extraction" / "pre" / "code" / "checks.py").read_text(encoding="utf-8"))
    ours.pop("vision_check_broken_party_name")          # the notebook's «image check off» result, see checks.py
    assert ours and all(notebook[name] == dump for name, dump in ours.items())


def test_notebook_unit_checks_pass():
    exec(CELLS["cell10"], vars(checks).copy())


CLAUSES = [
    {"clause_id": "C000", "title": "الديباجة", "type": "preamble",
     "text": "عقد تقديم خدمات تصميم\nإنه في يوم .../.../1446 تم الاتفاق بين كل من:\n"
             "الطرف الأول: مؤسسة مثال للتجارة ويشار إليه بالعميل.\nالطرف الثاني: مصمم مستقل."},
    {"clause_id": "C001", "title": "نطاق العمل", "type": "clause",
     "text": "يلتزم الطرف الثاني بتصميم الهوية البصرية للطرف الأول خلال ثلاثين يومًا من تاريخ توقيع العقد."},
]


def _answer(**over):
    f = lambda v, s, e="": {"value": v, "status": s, "evidence": e}  # noqa: E731
    out = {
        "contract_title": f("عقد تقديم خدمات تصميم", "found", "عقد تقديم خدمات تصميم"),
        "contract_date": f("يحتاج مراجعة", "needs_review"),
        "contract_city": f("غير مذكور", "missing"),
        "first_party_name": f("مؤسسة مثال للتجارة", "found", "الطرف الأول: مؤسسة مثال للتجارة"),
        "first_party_role": f("العميل", "found", "ويشار إليه بالعميل"),
        "second_party_name": f("خانة غير معبأة", "blank", "الطرف الثاني: مصمم مستقل"),
        "second_party_role": f("مصمم مقدم الخدمة", "found", "اقتباس غير موجود في العقد"),
        "provider_party": {"value": "الطرف الثاني", "evidence": "يلتزم الطرف الثاني بتصميم الهوية البصرية"},
        "service_stated": {"value": "نعم", "service": "تصميم الهوية البصرية", "evidence": "عقد تقديم خدمات تصميم"},
    }
    out.update(over)
    return out


class FakeClient:
    def __init__(self, answer):
        self.answer, self.sent = answer, []
        self.chat = self.completions = self

    def create(self, **kw):
        self.sent.append(kw)
        content = self.answer if isinstance(self.answer, str) else json.dumps(self.answer, ensure_ascii=False)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


def test_contract_text_in_reading_order():
    text = extract.contract_text(CLAUSES, "text")
    assert text.startswith("عقد تقديم خدمات تصميم") and "الديباجة" not in text
    assert text.index("نطاق العمل") < text.index("يلتزم الطرف الثاني")


def test_extract_checks_evidence_like_the_notebook():
    client = FakeClient(_answer())
    out = extract.extract(CLAUSES, "text", client=client, model="m")
    assert out["status"] == "ok"
    f = out["fields"]
    assert f["first_party_name"]["value"] == "مؤسسة مثال للتجارة" and f["first_party_name"]["status"] == "found"
    assert f["second_party_name"]["status"] == "blank"
    assert f["second_party_role"]["status"] == "needs_review"          # its evidence is not in the contract
    assert f["contract_date"]["status"] == "blank"                     # the notebook's blank-date rule
    assert f["contract_city"]["value"] == "غير مذكور"
    assert out["provider_party"]["value"] == "الطرف الثاني" and out["provider_party"]["status"] == "found"
    system = client.sent[0]["messages"][0]["content"]
    assert system == spec.SYSTEM_PROMPT + spec.PROVIDER_PROMPT + spec.SERVICE_PROMPT
    assert out["service_stated"]["value"] == "نعم" and out["service_stated"]["status"] == "found"
    assert out["service_stated"]["service"] == "تصميم الهوية البصرية"
    assert [r["status"] for r in out["risks"]] == ["غير موجود"]                 # PRE-1 not raised


def test_provider_kept_only_with_evidence_in_the_text():
    bad = _answer(provider_party={"value": "الطرف الأول", "evidence": "نص غير موجود"})
    out = extract.extract(CLAUSES, "text", client=FakeClient(bad), model="m")
    assert out["provider_party"]["value"] == "غير واضح" and out["provider_party"]["status"] == "needs_review"
    unclear = _answer(provider_party={"value": "غير واضح", "evidence": ""})
    assert extract.extract(CLAUSES, "text", client=FakeClient(unclear), model="m")["provider_party"]["value"] == "غير واضح"
    no_key = _answer()
    del no_key["provider_party"]
    assert extract.extract(CLAUSES, "text", client=FakeClient(no_key), model="m")["provider_party"]["value"] == "غير واضح"


def test_failed_request(monkeypatch):
    monkeypatch.setattr(extract.time, "sleep", lambda s: None)
    out = extract.extract(CLAUSES, "text", client=FakeClient("not json"), model="m")
    assert out["status"] == "failed" and out["fields"] is None


def _service(answer, clauses=CLAUSES):
    return extract.extract(clauses, "text", client=FakeClient(_answer(service_stated=answer)), model="m")


def test_service_yes_kept_only_with_evidence_in_the_text():
    out = _service({"value": "نعم", "service": "تصميم", "evidence": "نص غير موجود"})
    assert out["service_stated"]["status"] == "needs_review"
    assert out["risks"][0]["status"] == "غير موجود"                          # unverified «نعم» does not raise PRE-1


def test_service_no_raises_pre1():
    out = _service({"value": "لا", "service": "", "evidence": ""})
    assert out["service_stated"]["value"] == "لا" and out["service_stated"]["status"] == "found"
    pre1 = out["risks"][0]
    assert pre1["risk_id"] == "PRE-R01" and pre1["kind"] == "تنبيه" and pre1["status"] == "موجود"


def test_service_no_on_a_cut_text_is_left_for_review():
    long_clauses = CLAUSES + [{"clause_id": "C002", "title": "", "type": "clause", "text": "ب" * spec.MAX_CHARS}]
    out = _service({"value": "لا", "service": "", "evidence": ""}, long_clauses)
    assert out["service_stated"]["status"] == "needs_review" and out["service_stated"]["method"] == "text_truncated"
    assert out["risks"][0]["status"] == "غير موجود"
    assert any("longer than" in n for n in out["notes"])


def test_service_missing_key_is_left_for_review():
    answer = _answer()
    del answer["service_stated"]
    out = extract.extract(CLAUSES, "text", client=FakeClient(answer), model="m")
    assert out["service_stated"]["status"] == "needs_review" and out["risks"][0]["status"] == "غير موجود"
