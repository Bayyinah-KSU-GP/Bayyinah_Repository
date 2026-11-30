"""Regression: partial valid JSON must not erase the entire preamble result."""
from extraction.pre.code import extract as pre


def test_partial_model_response_is_usable():
    class Message:
        content = '{"first_party_name":{"value":"شركة المثال","status":"found","evidence":"شركة المثال"}}'
    class Response:
        choices = [type('Choice', (), {'message': Message()})()]
    class Completions:
        def create(self, **kwargs):
            return Response()
    class Client:
        chat = type('Chat', (), {'completions': Completions()})()
    raw, error = pre.semantic_extract('شركة المثال اتفقت مع الطرف الثاني على تطوير نظام.', client=Client(), retries=1)
    assert error is None
    assert raw['first_party_name']['value'] == 'شركة المثال'
    assert raw['second_party_name']['status'] == 'needs_review'


def test_retry_uses_structured_schema_after_empty_response(monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setattr(pre.time, 'sleep', lambda _: None)
    class Client:
        def __init__(self):
            self.chat = self.completions = self
            self.formats = []
        def create(self, **kwargs):
            self.formats.append(kwargs['response_format']['type'])
            content = '{}' if len(self.formats) == 1 else '{"first_party_name":{"value":"شركة المثال","status":"found","evidence":"شركة المثال"}}'
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])
    client = Client()
    raw, error = pre.semantic_extract('شركة المثال', client=client, retries=2)
    assert error is None and raw['first_party_name']['value'] == 'شركة المثال'
    assert client.formats == ['json_object', 'json_schema']
