"""Regression checks for integration of the November extraction bundle."""
from extraction.pay.code.postprocess import postprocess
from extraction.pay.code.risks import _payment_deadline_stated


def test_placeholder_amount_not_treated_as_zero_price():
    payload = {"total_status": {"value": "محدد", "evidence": "القيمة (000,000) ريال"},
               "total_amount": {"value": 0, "evidence": "(000,000)"},
               "pricing_basis": {"value": "مبلغ مقطوع"}, "installments": []}
    result = postprocess(payload)
    assert result["total_status"]["value"] == "فاضي أو أصفار"
    assert result["total_amount"]["value"] is None
    assert payload["total_amount"]["value"] == 0


def test_deadline_in_days_detected_without_installments():
    assert _payment_deadline_stated({"installments": []}, "يتم السداد خلال 10 أيام عمل من الاعتماد.")
