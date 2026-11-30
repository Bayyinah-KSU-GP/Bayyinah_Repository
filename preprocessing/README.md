# Preprocessing — text extraction and clause splitting

Development notebooks and the clause splitter versions for the first stage of the pipeline: turning a contract file into text and clauses. The versions used by the application are in `app/backend/engine/` and `app/backend/ocr_azure.py`.

| Path | Contents | Version in the application |
|---|---|---|
| `pdf_extraction/pdf_extraction_v18.ipynb` | PDF text extraction v18 (Colab) | `app/backend/engine/pipeline_v18.py` (the same extraction code as a module) |
| `ocr/azure_ocr.ipynb` | OCR of scanned contracts with Azure AI Document Intelligence (Colab) | `app/backend/ocr_azure.py` |
| `clause_segmentation/contract_splitter_v3_6.py` | Clause splitter v3.6 | `app/backend/engine/contract_splitter_v3_8.py` |
| `clause_segmentation/contract_splitter_v3_8.py` | Clause splitter v3.8, a copy of the application file | `app/backend/engine/contract_splitter_v3_8.py` (identical) |

## PDF text extraction (v18)

Reads every character from the PDF text layer with its position, font and size (PyMuPDF), and repairs Arabic at the character level: glyphs mapped to the wrong character, ligatures whose letters are reversed on extraction, diacritics placed before their letter, and a dropped alef detected from the gap it leaves. Line segments (Arabic, Latin and digits, punctuation) are ordered right to left by their position; tables are extracted from their cell borders. Each page is checked for text quality (readable, or needs OCR), and layout features used by the clause splitter are kept: alignment, indentation, spacing, relative font size, bold, repeated headers and footers, and page numbers. Outputs: JSON with all data, reading-order text, cleaned text for the models, and a PDF with colored boxes for visual review. Original Windows fonts can be supplied to recover characters missing from embedded fonts.

## OCR (Azure AI Document Intelligence)

Model `prebuilt-read`. The PDF is sent in batches of two pages (the free-tier limit); a batch over 4 MB is sent page by page. Outputs the text per page as TXT and JSON. The endpoint and key are read from the `AZURE_DI_ENDPOINT` and `AZURE_DI_KEY` environment variables.

## Clause splitting (v3.6 → v3.8)

Text-first splitter for Arabic and English contracts: normalizes the text while preserving legal wording, detects heading candidates, selects the main heading level from the document structure, segments main clauses and sub-clauses, separates the preamble and signatures, and reports a structural confidence score with warnings.

Changes in v3.7 (the version used to build the evaluation data): a clause reference that wraps onto a new line is no longer taken as a heading; an explicit heading preceded by a bullet is recognized; in contracts with explicit headings, a short bold line with the same font size as the headings is taken as a clause; lines repeated on every page (page headers, "continued", page-number footers, symbol-only lines) and per-page signature boxes are removed from clause text; signature sections are recognized in more forms.

Changes in v3.8 (application version): numbered party introductions in the preamble («أولاً: … ويشار إليه») are kept in the preamble when the clause numbering restarts after it; the signature block at the end of the contract (parties, names, signatures, date) is separated from the last clause; «الشركة:» and «المؤسسة:» are recognized as signature lines.
