"""Contract analysis: text extraction, then clause splitting.

    analyze_pdf(pdf_bytes, file_name)  PDF upload: v18 extraction, or Azure OCR if any page is scanned
    analyze_text(text)                 pasted contract text

Both return the splitter result (the same structure as split_all.py produces).
"""

import json
import tempfile
from pathlib import Path

from engine import contract_splitter_v3_7 as splitter
from engine import pipeline_v18 as pipeline

EXTRACTION_VERSION = "v18"
FONTS_DIR = Path(__file__).resolve().parent / "reference_fonts"

pipeline.MAKE_REVIEW_PDF = False    # the annotated review PDF is not needed by the app (does not affect the text)
# Use only the project's reference fonts: other system fonts change the extraction result
pipeline.REFERENCE_FONTS = pipeline.ReferenceFonts([FONTS_DIR]) if pipeline.TTFont else None


def _safe_name(file_name: str) -> str:
    name = Path(file_name).name or "contract.pdf"     # file name only, never a user-supplied path
    return name if name.lower().endswith(".pdf") else name + ".pdf"


def extract_pdf(pdf_bytes: bytes, file_name: str = "contract.pdf") -> tuple[dict, str]:
    """v18 extraction; returns (extraction, JSON file name) exactly as run_all.py saves it."""
    name = _safe_name(file_name)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        pdf_path = Path(tmp) / name
        pdf_path.write_bytes(pdf_bytes)
        pipeline.run(pdf_path, Path(tmp) / "extraction")
        json_path = Path(tmp) / "extraction" / f"{pdf_path.stem}.json"
        extraction = json.loads(json_path.read_text(encoding="utf-8"))
    return extraction, json_path.name


def _ocr_pages(extraction: dict) -> list:
    """Pages the extraction marked as needing OCR (same rule as the splitter)."""
    return [p["page"] for p in extraction.get("pages", []) if p.get("status") != "ok"]


def _analyze_scanned(pdf_bytes: bytes, file_name: str) -> dict:
    from ocr_azure import azure_ocr                  # needs the Azure key only when called
    ocr = azure_ocr(pdf_bytes)
    source = f"{Path(_safe_name(file_name)).stem}_azure_ocr.txt"
    result = splitter.analyze_contract(ocr["text"], source_file=source, input_type="ocr")
    if ocr["skipped_pages"]:
        result["validation"]["warnings"].append(
            f"Pages {ocr['skipped_pages']} were not read by OCR (larger than 4MB); their text is missing.")
        result["structure"]["needs_review"] = True
    return result


def analyze_pdf(pdf_bytes: bytes, file_name: str = "contract.pdf") -> dict:
    """If any page needs OCR, the whole contract goes to Azure; otherwise the extraction is split."""
    extraction, json_name = extract_pdf(pdf_bytes, file_name)
    if _ocr_pages(extraction):
        return _analyze_scanned(pdf_bytes, file_name)
    return splitter.analyze_extraction(extraction, source_file=json_name)


def analyze_text(text: str) -> dict:
    """Pasted contract text."""
    return splitter.analyze_contract(text, source_file="pasted_text.txt", input_type="text")
