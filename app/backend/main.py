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
from fastapi.responses import JSONResponse, Response

load_dotenv(Path(__file__).resolve().parent / ".env")

import analyzer      # noqa: E402
import api_format    # noqa: E402
import fonts         # noqa: E402
import ocr_azure     # noqa: E402
import postprocess   # noqa: E402
import translate     # noqa: E402
import classify      # noqa: E402
import ambiguity     # noqa: E402
import findings      # noqa: E402
from review import clauses as review_clauses  # noqa: E402
from explain import clauses as explain_clauses  # noqa: E402

MAX_UPLOAD_MB = 20
MAX_TEXT_CHARS = 200_000

log = logging.getLogger("bayyinah")
fonts.copy_from_system()


@asynccontextmanager
async def lifespan(_app):
    if classify.configured():
        classify.get_model()

    # Load the ambiguity models once at server startup.
    try:
        if ambiguity.configured():
            ambiguity.get_model()
    except Exception:
        log.exception("Ambiguity model loading failed")

    yield


app = FastAPI(title="Bayyinah API", version="0.5.0", lifespan=lifespan)

ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
).split(",")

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
        "versions": {
            "extraction": analyzer.EXTRACTION_VERSION,
            "splitter": analyzer.splitter.VERSION,
        },
        "ocr_configured": bool(
            os.getenv("AZURE_DI_ENDPOINT") and os.getenv("AZURE_DI_KEY")
        ),
        "translation_configured": translate.configured(),
        "classifier_configured": classify.configured(),
        "ambiguity_configured": ambiguity.configured(),
        "extraction_configured": findings.extraction_configured(),
        "fonts": f"{len(fonts.REQUIRED) - len(fonts.missing())}/{len(fonts.REQUIRED)}",
    }


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=api_format.error(code, message),
    )


def _read_pdf(file: UploadFile):
    """Returns (pdf_bytes, None) or (None, error response)."""
    data = file.file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)

    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        return None, _error(
            413,
            "too_large",
            f"حجم الملف أكبر من {MAX_UPLOAD_MB} ميجابايت.",
        )

    if not data.startswith(b"%PDF"):
        return None, _error(
            400,
            "unsupported_format",
            "صيغة الملف غير مدعومة. ارفع العقد بصيغة PDF.",
        )

    try:
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            if doc.needs_pass:
                return None, _error(
                    400,
                    "protected_pdf",
                    "الملف محمي بكلمة مرور. ارفع نسخة بدون حماية.",
                )

            if doc.page_count == 0:
                raise ValueError("no pages")

    except Exception:
        return None, _error(
            400,
            "invalid_pdf",
            "تعذّر فتح الملف. تأكد أنه PDF سليم.",
        )

    return data, None


def _pdf_tokens(value: str):
    """Normalize Arabic OCR/PDF presentation differences without guessing words."""
    import re
    import unicodedata

    value = unicodedata.normalize("NFKC", value or "")
    value = re.sub(r"[\u064b-\u065f\u0670\u0640]", "", value)
    value = re.sub(r"[إأآٱ]", "ا", value)
    value = value.replace("ى", "ي").replace("ؤ", "و").replace("ئ", "ي")
    value = re.sub(r"[^\w\u0621-\u064a]+", " ", value, flags=re.UNICODE)

    return [x for x in value.split() if x]


def _matching_word_rects(pg, clause: str):
    """Conservative word-sequence matching for Arabic PDFs with line breaks.

    Require substantial local coverage of the requested clause.
    """
    from difflib import SequenceMatcher

    target = _pdf_tokens(clause)

    if len(target) < 5:
        return []

    # Preserve the PDF's native reading order as well as geometric order.
    candidates = []

    for raw_words in (
        pg.get_text("words", sort=False),
        pg.get_text("words", sort=True),
    ):
        words = [
            (tok, pymupdf.Rect(item[:4]))
            for item in raw_words
            for tok in _pdf_tokens(item[4])
        ]

        for ordered in (words, list(reversed(words))):
            tokens = [w[0] for w in ordered]
            matcher = SequenceMatcher(None, target, tokens, autojunk=False)
            blocks = [b for b in matcher.get_matching_blocks() if b.size]

            # Join nearby matching runs only when both sequences have small gaps.
            groups = []

            for block in blocks:
                if groups:
                    prev = groups[-1][-1]

                    if (
                        block.a - prev.a - prev.size <= 2
                        and block.b - prev.b - prev.size <= 2
                    ):
                        groups[-1].append(block)
                        continue

                groups.append([block])

            for group in groups:
                count = sum(b.size for b in group)
                first, last = group[0], group[-1]
                span = last.b + last.size - first.b

                if (
                    count >= max(5, int(len(target) * .65 + .999))
                    and count / span >= .8
                ):
                    candidates.append(
                        (
                            count,
                            [
                                ordered[i][1]
                                for i in range(first.b, last.b + last.size)
                            ],
                        )
                    )

    if not candidates:
        return []

    return max(candidates, key=lambda item: item[0])[1]


@app.post("/pdf/highlight")
def highlight_pdf(
    file: UploadFile = File(...),
    clause: str = Form(...),
    page: int = Form(0),
):
    """Highlight a verified text match in the uploaded PDF without persisting it."""
    data, err = _read_pdf(file)

    if err:
        return err

    if len(clause) > 20000:
        return _error(
            413,
            "clause_too_long",
            "نص البند طويل جدًا.",
        )

    try:
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            page_index = page - 1 if 1 <= page <= doc.page_count else None

            candidates = (
                [page_index] if page_index is not None else []
            ) + [
                i for i in range(doc.page_count) if i != page_index
            ]

            found = False
            found_page = page_index if page_index is not None else 0

            for pi in candidates:
                pg = doc[pi]
                rects = _matching_word_rects(pg, clause)

                if rects:
                    # Preserve line boundaries in Arabic PDFs.
                    for rect in rects:
                        annot = pg.add_highlight_annot(rect)
                        annot.set_colors(stroke=(0.95, 0.65, 0.15))
                        annot.update()

                    found = True
                    found_page = pi
                    break

            output = doc.tobytes(
                garbage=3,
                deflate=True,
            ) if found else data

        return Response(
            output,
            media_type="application/pdf",
            headers={
                "X-Bayyinah-Highlighted": "true" if found else "false",
                "X-Bayyinah-Page": str(
                    found_page + 1 if found_page is not None else 1
                ),
                "Cache-Control": "no-store",
            },
        )

    except Exception:
        log.exception("PDF highlight failed")

        return _error(
            422,
            "pdf_highlight_failed",
            "تعذّر عرض التظليل داخل ملف PDF.",
        )


@app.post("/analyze")
def analyze(
    file: UploadFile | None = File(None, description="Contract PDF"),
    text: str | None = Form(None, description="Pasted contract text"),
):
    """Analyzes a contract sent either as a PDF file or as pasted text."""
    has_file = file is not None and bool(file.filename)
    has_text = text is not None and text.strip() != ""

    if has_file and has_text:
        return _error(
            400,
            "both_inputs",
            "أرسل ملف PDF أو نص العقد، وليس الاثنين معاً.",
        )

    if not has_file and not has_text:
        return _error(
            400,
            "empty_input",
            "أدخل نص العقد أو ارفع ملف PDF.",
        )

    try:
        if has_file:
            data, err = _read_pdf(file)

            if err:
                return err

            file_name = postprocess.clean_file_name(file.filename)
            result = analyzer.analyze_pdf(data, file_name)

        else:
            if len(text) > MAX_TEXT_CHARS:
                return _error(
                    413,
                    "text_too_long",
                    "النص أطول من الحد المسموح.",
                )

            file_name = ""
            result = analyzer.analyze_text(text)

    except ocr_azure.OCRNotConfigured:
        return _error(
            422,
            "needs_ocr",
            "العقد صورة ممسوحة ويحتاج قراءة آلية (OCR)، وهي غير متاحة حالياً.",
        )

    except ValueError as exc:
        if "كلمة مرور" in str(exc):
            return _error(
                400,
                "protected_pdf",
                "الملف محمي بكلمة مرور. ارفع نسخة بدون حماية.",
            )

        return _error(
            400,
            "invalid_pdf",
            "تعذّر فتح الملف. تأكد أنه PDF سليم.",
        )

    except Exception as exc:
        if exc.__class__.__module__.startswith("azure"):
            log.exception("Azure OCR failed")

            return _error(
                502,
                "ocr_failed",
                "تعذّرت القراءة الآلية للعقد الممسوح حالياً. حاول مرة ثانية بعد قليل.",
            )

        log.exception("analyze failed")

        return _error(
            500,
            "server_error",
            "حدث خطأ غير متوقع أثناء تحليل العقد.",
        )

    response = api_format.to_api(
        result,
        contract_id=str(uuid.uuid4()),
        file_name=file_name,
        created_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )

    contract = response["contract"]
    contract.update(postprocess.build(contract["clauses"]))

    # Parties and explanations run alongside the other steps.
    with ThreadPoolExecutor(max_workers=2) as pool:

        parties = pool.submit(
            _parties,
            contract["clauses"],
            contract["input_type"],
        )

        explanations = None

        # Step 1: Arabic-to-English translation.
        contract["translation"] = _translate(contract["units"])

        # Step 2: Clause category classification.
        contract["classification"] = _classify(contract["units"])

        if contract["classification"]["status"] == "ok":
            findings.reconcile_categories(contract["units"])

        # Step 3: Hybrid ambiguity detection.
        contract["ambiguity"] = _detect_ambiguity(contract["units"])

        # Step 4: Simplified clause explanations.
        if explain_clauses.enabled() and findings.extraction_configured():
            explanations = pool.submit(
                _explain,
                contract["units"],
            )

        # Step 5: Missing categories.
        contract["missing"] = (
            findings.missing_categories(contract["units"])
            if contract["classification"]["status"] == "ok"
            else None
        )

        # Step 6: Information extraction and risk analysis.
        contract["extraction"], contract["categories"] = _extract(contract)

        contract["parties"] = parties.result()

        # Retry optional failed requests after category extraction.
        contract["parties"] = _recover_parties(
            contract["clauses"],
            contract["input_type"],
            contract["parties"],
        )

        contract["analysis"] = _analysis(contract)
        try:
            from explain import risks as risk_explanations
            risk_explanations.enrich(contract["analysis"], contract["units"])
        except Exception:
            log.warning("Optional risk explanation unavailable; retaining fallback")

        findings.link_blanks(
            contract["analysis"],
            contract.get("unfilled"),
        )

        if explanations is not None:
            contract["explanations"] = _recover_explanations(
                contract["units"],
                explanations.result(),
            )

    # Preserve the existing optional wording-review feature.
    if review_clauses.enabled():
        contract["review"] = _review(contract)

    return response


def _parties(clauses: list, input_type: str) -> dict:
    """Contract title, date, city, parties and roles, and service provider.

    One generative AI request on the contract text.
    Analysis still returns without it.
    """
    if not findings.extraction_configured():
        return {"status": "not_configured"}

    try:
        from extraction.pre.code import extract as preamble

        return preamble.extract(clauses, input_type)

    except Exception:
        log.exception("preamble extraction failed")

        return {"status": "failed"}


def _explain(units: list):
    """Simplified explanation of each clause (PBI-08)."""
    try:
        return explain_clauses.build(units)

    except Exception:
        log.exception("clause explanations failed")

        return {str(u["unit_id"]): None for u in units}


def _recover_parties(
    clauses: list,
    input_type: str,
    existing: dict,
) -> dict:
    if existing.get("status") != "failed":
        return existing

    log.warning(
        "Retrying failed preamble extraction after category extraction"
    )

    return _parties(clauses, input_type)


def _recover_explanations(units: list, existing: dict) -> dict:
    """Retry only missing explanations; never overwrite successful ones."""
    result = dict(existing)

    # Bound extra calls to avoid unbounded delays on long contracts.
    missing = [
        u for u in units
        if not result.get(str(u["unit_id"]))
        and str(u.get("text") or "").strip()
    ]

    for unit in missing[:4]:
        uid = str(unit["unit_id"])

        if (
            not result.get(uid)
            and str(unit.get("text") or "").strip()
        ):
            recovered = _explain([unit]).get(uid)

            if recovered:
                result[uid] = recovered

    return result


def _review(contract: dict):
    """Clauses with unclear or concerning wording."""
    try:
        return review_clauses.build(
            contract["units"],
            contract.get("analysis"),
        )

    except Exception:
        log.exception("review of unclear wording failed")

        return None


def _analysis(contract: dict):
    """Display-ready result per category for the interface."""
    if contract["classification"]["status"] != "ok":
        return None

    try:
        return findings.build_analysis(
            contract["units"],
            contract["categories"],
            contract["clauses"],
            provider=((contract.get("parties") or {}).get("provider_party") or {}).get("value"),
        )

    except Exception:
        log.exception("analysis display failed")

        return None


def _extract(contract: dict):
    """Runs the category extraction modules (fields + risks)."""
    if contract["classification"]["status"] != "ok":
        return {"status": "no_classification"}, None

    if not findings.extraction_configured():
        return {"status": "not_configured"}, None

    try:
        return (
            {"status": "ok"},
            findings.run_extraction(
                contract["contract_id"],
                contract["units"],
            ),
        )

    except Exception:
        log.exception("extraction failed")

        return {"status": "failed"}, None


def _classify(units: list) -> dict:
    """Adds categories and scores to each translated unit."""
    if not classify.configured():
        result = {"status": "not_configured"}

    elif not any(u.get("text_en") for u in units):
        result = {"status": "no_translation"}

    else:
        try:
            result = {
                "status": "ok",
                **classify.classify_units(units),
            }

        except Exception:
            log.exception("classification failed")

            result = {"status": "failed"}

    for u in units:
        u.setdefault("categories", None)
        u.setdefault("scores", None)

    return result


def _detect_ambiguity(units: list) -> dict:
    """Detect ambiguous wording using Legal-BERT and the Arabic lexicon.

    Failure does not interrupt the remaining contract analysis.
    """
    try:
        if not ambiguity.configured():
            result = {"status": "not_configured"}

        elif not any(u.get("text_en") for u in units):
            result = {"status": "no_translation"}

        else:
            result = {
                "status": "ok",
                **ambiguity.detect_units(units),
            }

            # Keep the response structure consistent for unchecked units.
            for u in units:
                u.setdefault("ambiguity", None)

            return result

    except Exception:
        log.exception("Ambiguity detection failed")

        result = {"status": "failed"}

    # Unavailable results must not be interpreted as clear clauses.
    for u in units:
        u["ambiguity"] = None

    return result


def _translate(units: list) -> dict:
    """Adds text_en to each unit.

    Analysis still returns if translation is unavailable.
    """
    status, retranslated, error_code = "ok", [], None

    if not translate.configured():
        status, error_code = "not_configured", "missing_azure_key"

    else:
        try:
            retranslated = translate.translate_units(units)

        except Exception as exc:
            log.exception("translation failed")

            status, error_code = "failed", translate.error_code(exc)

    for u in units:
        u.pop("source_parts", None)
        u.setdefault("text_en", None)

    result = {
        "status": status,
        "retranslated_by_sentence": retranslated,
    }

    if error_code:
        # Safe category only; never expose keys or Azure response bodies.
        result["error_code"] = error_code

    return result