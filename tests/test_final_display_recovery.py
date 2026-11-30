from extraction.scope.code.extract import recover_named_outputs

def test_recover_explicit_file_output():
    text = 'تسليم الملفات المفتوحة للتصاميم.'
    conditional = 'تسليم الملفات بعد الدفع.'
    fields = {'outputs': [], 'other_terms': [{'text': text, 'clause': '1'}, {'text': conditional, 'clause': '2'}, {'text': 'تسليم الملفات الأصلية.', 'clause': '3'}]}
    contract = {'clauses': [{'id': '1', 'text': text}, {'id': '2', 'text': conditional}]}
    recover_named_outputs(fields, contract)
    assert fields['outputs'] == [{'name': 'الملفات المفتوحة للتصاميم', 'kind': 'مخرج', 'clause': '1', 'evidence': text}]
    assert len(fields['other_terms']) == 2
    fields['other_terms'].append({'text': text, 'clause': '1'})
    recover_named_outputs(fields, contract)
    assert len(fields['outputs']) == 1
