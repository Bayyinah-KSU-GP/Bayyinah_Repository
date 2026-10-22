"""Evaluates CLIENT on its reference answers (requires the key in app/backend/.env or OPENAI_API_KEY).

    python -m extraction.client.code.eval            run the model, save results, evaluate
    python -m extraction.client.code.eval --no-run   evaluate saved results only
"""
from pathlib import Path

from extraction.common.notebook_eval import main
from extraction.client.code.extract import ENGINE

if __name__ == "__main__":
    main(ENGINE, Path(__file__).parent / "gold")
