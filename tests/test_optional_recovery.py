import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app' / 'backend'))
import main


def test_retry_failed_parties_only(monkeypatch):
    calls = []
    def recover(clauses, kind):
        calls.append((clauses, kind))
        return {'status': 'ok', 'fields': {'verified': True}}
    monkeypatch.setattr(main, '_parties', recover)
    good = {'status': 'ok'}
    assert main._recover_parties([], 'pdf', good) is good
    assert main._recover_parties([], 'pdf', {'status': 'failed'})['status'] == 'ok'
    assert len(calls) == 1


def test_recover_only_missing_explanations(monkeypatch):
    calls = []
    def explain(units):
        uid = units[0]['unit_id']
        calls.append(uid)
        return {uid: 'verified' if uid == 'C2' else None}
    monkeypatch.setattr(main, '_explain', explain)
    units = [{'unit_id': uid, 'text': 'text'} for uid in ['C1', 'C2', 'C3']]
    original = {'C1': 'original', 'C2': None, 'C3': None}
    assert main._recover_explanations(units, original) == {'C1': 'original', 'C2': 'verified', 'C3': None}
    assert calls == ['C2', 'C3'] and original['C2'] is None
