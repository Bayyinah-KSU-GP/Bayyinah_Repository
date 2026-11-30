"""Regression checks for intermittent per-category extraction failures."""
from unittest.mock import patch
from extraction import registry


def test_failed_category_retries_without_losing_successful_categories():
    calls = {}
    class Module:
        def __init__(self, category):
            self.category = category
        def extract(self, contract, **kw):
            name = self.category
            calls[name] = calls.get(name, 0) + 1
            if name == 'TIME' and calls[name] == 1:
                return {'category': name, 'fields': None, 'error': 'فشل الاتصال بالنموذج'}
            return {'category': name, 'fields': {'ok': True}, 'risks': [], 'error': None}
    def load(name):
        cat = next(cat for cat, path in registry.CATEGORIES.items() if path == name)
        return Module(cat)
    clauses = [{'id': 'a', 'text': 'مدة', 'labels': ['TIME']},
               {'id': 'b', 'text': 'سرية', 'labels': ['CONF']}]
    with patch.object(registry, 'import_module', side_effect=load), patch.object(registry.time, 'sleep'):
        results = registry.run_contract('x', clauses)
    assert results['TIME']['fields'] == {'ok': True}
    assert results['CONF']['fields'] == {'ok': True}
    assert calls['TIME'] == 2
    assert calls['CONF'] == 1
    assert 'PAY' not in calls


def test_persistent_failure_is_not_reported_as_success():
    class Module:
        def extract(self, contract, **kw):
            return {'fields': None, 'error': 'فشل الاتصال بالنموذج'}
    with patch.object(registry, 'import_module', return_value=Module()), patch.object(registry.time, 'sleep'):
        result = registry.run_contract('x', [{'id': 'a', 'text': 'مدة', 'labels': ['TIME']}])
    assert result['TIME']['error']
    assert result['TIME']['fields'] is None
