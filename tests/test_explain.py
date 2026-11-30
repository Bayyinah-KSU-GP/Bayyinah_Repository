"""PBI-08: tests of the clause explanation module, with a fake model (no network, no API key)."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app" / "backend"))

from explain import clauses  # noqa: E402
from extraction.common import llm  # noqa: E402

llm.time.sleep = lambda s: None          # no waiting between retries in tests


class FakeClient:
    """Answers every request with `reply(payload)`; counts requests and records their sizes."""
    def __init__(self, reply):
        self.reply, self.sizes = reply, []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        payload = json.loads(kw["messages"][1]["content"])
        self.sizes.append(len(payload["clauses"]))
        content = self.reply(payload)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


def unit(i, text="يلتزم الطرف الأول بدفع المبلغ للطرف الثاني.", cats=("PAY",)):
    return {"unit_id": i, "text": text, "categories": list(cats)}


def echo(text="يلتزم العميل بالدفع."):
    return lambda p: json.dumps({"items": [{"unit_id": c["unit_id"], "explanation": text} for c in p["clauses"]]})


def test_every_unit_gets_an_entry_and_explanations_are_returned():
    out = clauses.build([unit("C1"), unit("C2")], client=FakeClient(echo()))
    assert set(out) == {"C1", "C2"} and all(out.values())


def test_model_null_and_unknown_ids_become_unavailable():
    reply = lambda p: json.dumps({"items": [{"unit_id": "C1", "explanation": None},
                                            {"unit_id": "ZZZ", "explanation": "شرح لبند غير موجود"}]})
    out = clauses.build([unit("C1"), unit("C2")], client=FakeClient(reply))
    assert out == {"C1": None, "C2": None}


def test_invented_figure_is_rejected_but_figure_from_the_clause_is_kept():
    u = unit("C1", "يدفع الطرف الأول مبلغ (15,000) ريال خلال ٣٠ يومًا من الاستلام.")
    ok = clauses.build([u], client=FakeClient(echo("يدفع العميل 15,000 ريال خلال 30 يومًا من الاستلام.")))
    bad = clauses.build([u], client=FakeClient(echo("يدفع العميل 25,000 ريال خلال 30 يومًا.")))
    assert ok["C1"] and bad["C1"] is None


def test_single_digits_are_not_treated_as_invented_figures():
    u = unit("C1", "مدة العقد ثلاثة أشهر من تاريخ التوقيع.")
    assert clauses.build([u], client=FakeClient(echo("مدة العقد 3 أشهر من التوقيع.")))["C1"]


def test_overlong_explanation_is_rejected():
    assert clauses.build([unit("C1")], client=FakeClient(echo("كلمة " * 200)))["C1"] is None


def test_requests_are_split_into_chunks():
    units = [unit(f"C{i}") for i in range(20)]
    client = FakeClient(echo())
    out = clauses.build(units, client=client, max_workers=1)
    assert max(client.sizes) <= clauses.CHUNK and len(client.sizes) == 3
    assert all(out.values())


def test_failed_request_does_not_lose_other_categories():
    def reply(p):
        if p["clauses"][0]["unit_id"].startswith("P"):
            return "not json"                      # the model failed for the payment clauses
        return echo()(p)
    units = [unit("P1", cats=("PAY",)), unit("E1", cats=("END",))]
    out = clauses.build(units, client=FakeClient(reply))
    assert out["P1"] is None and out["E1"]


def test_empty_text_is_skipped_and_unclassified_units_are_still_explained():
    client = FakeClient(echo())
    out = clauses.build([unit("C1", text="  "), unit("C2", cats=("OTHER",))], client=client)
    assert out["C1"] is None and out["C2"] and client.sizes == [1]


def test_reference_is_category_specific_and_limited():
    ref = clauses.reference_for_category("PAY")
    assert 0 < len(ref) <= 3
    assert clauses.reference_for_category("OTHER") == []


if __name__ == "__main__":
    names = [n for n in dir() if n.startswith("test_")]
    for n in names:
        globals()[n]()
        print("ok  ", n)
    print(f"{len(names)} tests passed")
