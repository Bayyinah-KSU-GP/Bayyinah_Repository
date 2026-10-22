"""Evaluates END on its reference answers (requires the key in app/backend/.env or OPENAI_API_KEY).

    python -m extraction.end.code.eval            run the model, save results, evaluate
    python -m extraction.end.code.eval --no-run   evaluate saved results only
"""
from pathlib import Path

from extraction.common.notebook_eval import main
from extraction.end.code.extract import ENGINE

# Same value normalization as the notebook comparison (normalize_value)
ALIASES = {
    "immediate_termination": {"لا، يشترط إشعارًا": "لا", "غير مذكور": "لا"},
    "earned_payment": {"معالجة مشروطة أو جزئية": "تُدفع بشروط أو جزئيًا"},
}

if __name__ == "__main__":
    main(ENGINE, Path(__file__).parent / "gold", ALIASES)
