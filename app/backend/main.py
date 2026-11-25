"""Bayyinah API (FastAPI).

Run locally from app/backend:
    python -m uvicorn main:app --reload
Then open:
    http://127.0.0.1:8000/health   server status and versions
    http://127.0.0.1:8000/docs     interactive API page
"""

import logging
import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

import pymupdf
from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

load_dotenv(Path(__file__).resolve().parent / ".env")

import analyzer      # noqa: E402  (after load_dotenv)
import api_format    # noqa: E402
import fonts         # noqa: E402
import ocr_azure     # noqa: E402
import postprocess   # noqa: E402
import translate     # noqa: E402
import classify      # noqa: E402
import ambiguity     # noqa: E402
import findings      # noqa: E402
from review import clauses as review_clauses  # noqa: E402

MAX_UPLOAD_MB = 20
MAX_TEXT_CHARS = 200_000

log = logging.getLogger("bayyinah")
fonts.copy_from_system()


@asynccontextmanager
async def lifespan(_app):
    if classify.configured():             # load the model once when the server starts
        classify.get_model()
    if ambiguity.configured():            # ambiguity model, also loaded once
        ambiguity.get_model()
    yield


app = FastAPI(title="Bayyinah API", version="0.5.0", lifespan=lifespan)

ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in ALLOWED_ORIGINS if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "versions": {"extraction": analyzer.EXTRACTION_VERSION, "splitter": analyzer.splitter.VERSION},
        "ocr_configured": bool(os.getenv("AZURE_DI_ENDPOINT") and os.getenv("AZURE_DI_KEY")),
        "translation_configured": translate.configured(),
        "classifier_configured": classify.configured(),
        "ambiguity_configured": ambiguity.configured(),
        "extraction_configured": findings.extraction_configured(),
        "fonts": f"{len(fonts.REQUIRED) - len(fonts.missing())}/{len(fonts.REQUIRED)}",
    }


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content=api_format.error(code, message))


def _read_pdf(file: UploadFile):
    """Returns (pdf_bytes, None) or (None, error response)."""
    data = file.file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        return None, _error(413, "too_large", f"حجم الملف أكبر من {MAX_UPLOAD_MB} ميجابايت.")
    if not data.startswith(b"%PDF"):
        return None, _error(400, "unsupported_format", "صيغة الملف غير مدعومة. ارفع العقد بصيغة PDF.")
    try:
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            if doc.needs_pass:
                return None, _error(400, "protected_pdf", "الملف محمي بكلمة مرور. ارفع نسخة بدون حماية.")
            if doc.page_count == 0:
                raise ValueError("no pages")
    except Exception:
        return None, _error(400, "invalid_pdf", "تعذّر فتح الملف. تأكد أنه PDF سليم.")
    return data, None


@app.post("/analyze")
def analyze(
    file: UploadFile | None = File(None, description="Contract PDF"),
    text: str | None = Form(None, description="Pasted contract text"),
):
    """Analyzes a contract sent either as a PDF file or as pasted text (exactly one of the two)."""
    has_file = file is not None and bool(file.filename)
    has_text = text is not None and text.strip() != ""
    if has_file and has_text:
        return _error(400, "both_inputs", "أرسل ملف PDF أو نص العقد، وليس الاثنين معاً.")
    if not has_file and not has_text:
        return _error(400, "empty_input", "أدخل نص العقد أو ارفع ملف PDF.")

    try:
        if has_file:
            data, err = _read_pdf(file)
            if err:
                return err
            file_name = postprocess.clean_file_name(file.filename)
            result = analyzer.analyze_pdf(data, file_name)
        else:
            if len(text) > MAX_TEXT_CHARS:
                return _error(413, "text_too_long", "النص أطول من الحد المسموح.")
            file_name = ""
            result = analyzer.analyze_text(text)
    except ocr_azure.OCRNotConfigured:
        return _error(422, "needs_ocr", "العقد صورة ممسوحة ويحتاج قراءة آلية (OCR)، وهي غير متاحة حالياً.")
    except ValueError as exc:
        if "كلمة مرور" in str(exc):
            return _error(400, "protected_pdf", "الملف محمي بكلمة مرور. ارفع نسخة بدون حماية.")
        return _error(400, "invalid_pdf", "تعذّر فتح الملف. تأكد أنه PDF سليم.")
    except Exception as exc:
        if exc.__class__.__module__.startswith("azure"):
            log.exception("Azure OCR failed")
            return _error(502, "ocr_failed", "تعذّرت القراءة الآلية للعقد الممسوح حالياً. حاول مرة ثانية بعد قليل.")
        log.exception("analyze failed")
        return _error(500, "server_error", "حدث خطأ غير متوقع أثناء تحليل العقد.")

    response = api_format.to_api(
        result,
        contract_id=str(uuid.uuid4()),
        file_name=file_name,
        created_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    contract = response["contract"]
    contract.update(postprocess.build(contract["clauses"]))
    with ThreadPoolExecutor(max_workers=1) as pool:   # the parties request runs alongside the other steps
        parties = pool.submit(_parties, contract["clauses"], contract["input_type"])
        contract["translation"] = _translate(contract["units"])
        contract["classification"] = _classify(contract["units"])
        contract["ambiguity"] = _ambiguity(contract["units"])
        if contract["classification"]["status"] == "ok":
            findings.reconcile_categories(contract["units"])
        contract["missing"] = (findings.missing_categories(contract["units"])
                               if contract["classification"]["status"] == "ok" else None)
        contract["extraction"], contract["categories"] = _extract(contract)
        contract["analysis"] = _analysis(contract)
        contract["parties"] = parties.result()
    if review_clauses.enabled():                   # PBI-06, switched on in .env only
        contract["review"] = _review(contract)
    return response


def _parties(clauses: list, input_type: str) -> dict:
    """Contract title, date, city, parties and roles, and which party is the service provider (preamble).
    One generative AI request on the contract text. Analysis still returns without it."""
    if not findings.extraction_configured():
        return {"status": "not_configured"}
    try:
        from extraction.pre.code import extract as preamble
        return preamble.extract(clauses, input_type)
    except Exception:
        log.exception("preamble extraction failed")
        return {"status": "failed"}


def _review(contract: dict):
    """Clauses with unclear or concerning wording. Analysis still returns without them."""
    try:
        return review_clauses.build(contract["units"], contract.get("analysis"))
    except Exception:
        log.exception("review of unclear wording failed")
        return None


def _analysis(contract: dict):
    """Display-ready result per category for the interface. Analysis still returns without it."""
    if contract["classification"]["status"] != "ok":
        return None
    try:
        return findings.build_analysis(contract["units"], contract["categories"], contract["clauses"])
    except Exception:
        log.exception("analysis display failed")
        return None


def _extract(contract: dict):
    """Runs the category extraction modules (fields + risks). Analysis still returns without them."""
    if contract["classification"]["status"] != "ok":
        return {"status": "no_classification"}, None
    if not findings.extraction_configured():
        return {"status": "not_configured"}, None
    try:
        return {"status": "ok"}, findings.run_extraction(contract["contract_id"], contract["units"])
    except Exception:
        log.exception("extraction failed")
        return {"status": "failed"}, None


def _ambiguity(units: list) -> dict:
    """Adds ambiguity (label, probability, lexicon spans, types) to each translated unit (ambiguity model, Hybrid).
    Analysis still returns without it."""
    if not ambiguity.configured():
        result = {"status": "not_configured"}
    elif not any(u.get("text_en") for u in units):
        result = {"status": "no_translation"}
    else:
        try:
            result = {"status": "ok", **ambiguity.detect_units(units)}
        except Exception:
            log.exception("ambiguity detection failed")
            result = {"status": "failed"}
    for u in units:
        u.setdefault("ambiguity", None)
    return result


def _classify(units: list) -> dict:
    """Adds categories and scores to each translated unit. Analysis still returns without them."""
    if not classify.configured():
        result = {"status": "not_configured"}
    elif not any(u.get("text_en") for u in units):
        result = {"status": "no_translation"}
    else:
        try:
            result = {"status": "ok", **classify.classify_units(units)}
        except Exception:
            log.exception("classification failed")
            result = {"status": "failed"}
    for u in units:
        u.setdefault("categories", None)
        u.setdefault("scores", None)
    return result


def _translate(units: list) -> dict:
    """Adds text_en to each unit. Analysis still returns if translation is unavailable."""
    status, retranslated = "ok", []
    if not translate.configured():
        status = "not_configured"
    else:
        try:
            retranslated = translate.translate_units(units)
        except Exception:
            log.exception("translation failed")
            status = "failed"
    for u in units:
        u.pop("source_parts", None)
        u.setdefault("text_en", None)
    return {"status": status, "retranslated_by_sentence": retranslated}
