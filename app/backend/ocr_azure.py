"""
ocr_azure.py — قراءة العقود الممسوحة بـ Azure Document Intelligence (نموذج prebuilt-read).

نفس منطق دفتر الزميلة OCR.ipynb بدون أجزاء Colab:
  - الـ PDF يُرسل دفعات من صفحتين (حد الباقة المجانية F0)
  - دفعة أكبر من 4MB تُرسل صفحاتها وحدة وحدة، وصفحة أكبر من 4MB لا تُرسل (تُذكر في skipped_pages)
  - انتظار 1.1 ثانية بعد كل طلب (حد F0)
  - النص الناتج بعلامات "===== PAGE N =====" (نفس ملفات _azure_ocr.txt)

المفتاح والرابط من ملف .env بجانب هذا الملف (انسخ .env.example إلى .env واكتبهم فيه):
  AZURE_DI_ENDPOINT=...
  AZURE_DI_KEY=...
"""

import io
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from pypdf import PdfReader, PdfWriter

load_dotenv(Path(__file__).resolve().parent / ".env")

MODEL_ID = "prebuilt-read"
PAGES_PER_REQUEST = 2
MAX_REQUEST_MB = 4
F0_DELAY_SECONDS = 1.1

_client = None


class OCRNotConfigured(RuntimeError):
    """مفتاح Azure أو رابطه ناقص في .env"""


def get_client():
    global _client
    if _client is None:
        from azure.ai.documentintelligence import DocumentIntelligenceClient
        from azure.core.credentials import AzureKeyCredential
        endpoint, key = os.getenv("AZURE_DI_ENDPOINT"), os.getenv("AZURE_DI_KEY")
        if not endpoint or not key:
            raise OCRNotConfigured("مفتاح Azure غير موجود: اكتب AZURE_DI_ENDPOINT و AZURE_DI_KEY في ملف .env")
        _client = DocumentIntelligenceClient(endpoint=endpoint, credential=AzureKeyCredential(key))
    return _client


def _pages_pdf(reader, indexes) -> io.BytesIO:
    writer = PdfWriter()
    for i in indexes:
        writer.add_page(reader.pages[i])
    buf = io.BytesIO()
    writer.write(buf)
    buf.seek(0)
    return buf


def _size_mb(buf: io.BytesIO) -> float:
    return len(buf.getvalue()) / (1024 * 1024)


def _read(buf: io.BytesIO, first_page_number: int) -> list:
    """يرسل ملف PDF صغير لـ Azure ويرجع [{page_number, text}] لصفحاته."""
    result = get_client().begin_analyze_document(model_id=MODEL_ID, body=buf).result()
    time.sleep(F0_DELAY_SECONDS)
    return [{"page_number": n, "text": "\n".join(line.content for line in (page.lines or []))}
            for n, page in enumerate(result.pages, start=first_page_number)]


def azure_ocr(pdf_bytes: bytes) -> dict:
    """
    يرجع {"text": النص بعلامات الصفحات, "total_pages": .., "pages": [..], "skipped_pages": [..]}.
    """
    reader = PdfReader(io.BytesIO(pdf_bytes))
    total = len(reader.pages)
    pages, skipped = [], []
    for start in range(0, total, PAGES_PER_REQUEST):
        indexes = range(start, min(start + PAGES_PER_REQUEST, total))
        chunk = _pages_pdf(reader, indexes)
        if _size_mb(chunk) <= MAX_REQUEST_MB:
            pages += _read(chunk, start + 1)
            continue
        for i in indexes:                           # الدفعة كبيرة: صفحة صفحة
            single = _pages_pdf(reader, [i])
            if _size_mb(single) > MAX_REQUEST_MB:
                skipped.append(i + 1)
                continue
            pages += _read(single, i + 1)
    pages.sort(key=lambda p: p["page_number"])
    text = "".join(f"\n\n===== PAGE {p['page_number']} =====\n{p['text']}" for p in pages)
    return {"text": text, "total_pages": total, "pages": pages, "skipped_pages": skipped}
