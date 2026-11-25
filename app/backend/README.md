# Bayyinah API

FastAPI server that analyzes Arabic service contracts: PDF text extraction (v18), Azure OCR for scanned contracts, clause splitting (v3.7), translation, clause classification, and category extraction with risk detection.

## Setup (Windows, Python 3.13)

From `app/backend`:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python fonts.py
```

- Fill in the Azure values in `.env` (required only for scanned contracts).
- `fonts.py` copies the nine reference fonts used by the extraction from the Windows fonts folder into `reference_fonts/` (not committed). It must report `fonts: 9/9`.

## Run

```
python -m uvicorn main:app --reload
```

- `http://127.0.0.1:8000/health`: status, versions, OCR configuration and fonts
- `http://127.0.0.1:8000/docs`: interactive API page

## Endpoint: `POST /analyze`

Form data with exactly one of:

| Field | Type | Description |
|---|---|---|
| `file` | file | Contract PDF (max 20 MB) |
| `text` | string | Pasted contract text |

Success: `{"ok": true, "contract": {...}}`. `input_type` is `pdf`, `ocr` or `text`. Clause fields: `clause_id`, `number`, `title`, `type`, `text`, `intro`, `pages`, `subclauses`. `warnings` are Arabic messages for the user; `processing_notes` list the automatic corrections made by the splitter.

Errors: `{"ok": false, "error": {"code", "message"}}` with an Arabic message ready to display.

| Code | Case |
|---|---|
| `empty_input` | No file and no text |
| `both_inputs` | Both a file and text were sent |
| `unsupported_format` | The file is not a PDF (TXT files are read by the interface and sent as text) |
| `invalid_pdf` | The PDF cannot be opened |
| `protected_pdf` | The PDF is password-protected |
| `too_large` / `text_too_long` | Size limits exceeded |
| `needs_ocr` | Scanned contract and Azure is not configured |
| `ocr_failed` | Azure OCR request failed |
| `server_error` | Unexpected error |

## Clause post-processing (`postprocess.py`)

Applied after splitting so that the classifier receives clauses in the same form as the evaluation data (verified on contract D06: the 25 units match the 25 evaluation clauses; text differs only where values were filled in after extraction):

- The preamble is returned separately (`preamble`) and is not sent to the classifier.
- A clause with sub-clauses becomes one unit per sub-clause; the clause introduction is merged into the first sub-clause (decision 3).
- Line breaks inside a unit are joined.
- Units with fewer than five Arabic letters are not sent to the classifier and are reported as empty clauses (decision 4).
- Unfilled fields (dotted lines, placeholder text) in the preamble and in units are reported with an excerpt around each group of fields (PBI-06).

Additional response fields:

| Field | Content |
|---|---|
| `preamble` | `clause_id`, `text`, `pages` (or `null`) |
| `units` | Classifier input: `unit_id`, `parent_id`, `title` (parent clause title), `subtitle`, `text`, `pages` |
| `unfilled` | `unit_id`, `title`, `kind` (`empty_clause` or `unfilled_field`), `excerpts`, `pages` |

## Translation (`translate.py`)

The classifier reads English. Each unit is translated with the same settings as the evaluation data (Azure AI Translator, Text Translation API v3.0, standard model, `ar` → `en`, no glossary):

- The parts of a unit are translated separately: an introduction merged into its first sub-clause is translated as two texts and the English parts are joined. Parts with fewer than five Arabic letters are not translated.
- Line breaks inside a part are replaced by a space before translation.
- A translation with fewer English words than Arabic words is redone sentence by sentence.
- Translations are cached in `.cache/translations.json` (not committed).

`.env`: `AZURE_TRANSLATOR_KEY`, `AZURE_TRANSLATOR_REGION` (default `uaenorth`). Response: `text_en` on each unit and `translation` (`status`: `ok`, `not_configured` or `failed`; `retranslated_by_sentence`). If translation is unavailable, the analysis is still returned with `text_en: null`.

Check against the evaluation data (development contracts only):

```
python check_translation.py <contract.pdf> D06
```

## Classification (`classify.py`)

The final model (Plan B, Saudi weight ×3, decision 28) classifies the English text of each unit. The category order is read from the model's `config.json` and the threshold (0.50) from `run_info.json`. Inference matches `classifier/verify_model.py`: truncation at 512 tokens, sigmoid per category, a category is assigned when its probability is at least the threshold, and a unit with no category is `OTHER`. The model is loaded once when the server starts.

`.env`: `BAYYINAH_MODEL_DIR` (the `model_planB` folder, kept outside the repository). Response: `categories` and `scores` on each unit, and `classification` (`status`: `ok`, `not_configured`, `no_translation` or `failed`; `threshold`; `model`).

Working check on a development contract (the model was trained on these contracts, so this is not an evaluation):

```
python check_classification.py <contract.pdf> D06
```

## Ambiguity (`ambiguity.py`)

The ambiguity model judges whether each translated unit is ambiguous and, if so, its ambiguity type. Two Legal-BERT models (`nlpaueb/legal-bert-base-uncased`) on `text_en`, truncation at 256 tokens:

- **Detection:** three models (seeds 2026, 7, 42); the probability is their mean. The unit is `AMBIGUOUS` when the probability is at least the threshold (`detection_thresholds.json` → `ensemble_threshold`) or when a phrase from the model's own lexicon `lexicon_original.txt` matched the Arabic text (Hybrid). The lexicon and its matching are exactly those used in the evaluation, so the running Hybrid is the evaluated one; it is separate from `review/vague_expressions.json`, which still provides the explanation and question for unclear wording.
- **Type:** from the matched lexicon phrases when they have one (`OPEN` and `DEFER` → INC), otherwise the most probable of TEMP, DISC, STD, INC from the type model (REF had no training examples).

`.env`: `BAYYINAH_AMBIGUITY_DIR` (the `ambiguity_model` folder, kept outside the repository: `detection_seed2026/`, `detection_seed7/`, `detection_seed42/`, `type_model/`, `detection_thresholds.json`). `lexicon_original.txt` is in `app/backend`. Model weights are not stored in this repository because of their size; they are saved in the team's Google Drive (`Bayyinah/ambiguity_model`). Download the whole folder, keep it outside the repository and set its path in `BAYYINAH_AMBIGUITY_DIR`. Response: `ambiguity` on each unit (`label`, `p_ambiguous`, `by_model`, `by_lexicon`, `spans` [`text`, `start`, `end`, `type`], `types` [`type`, `name`]) and `ambiguity` on the contract (`status`: `ok`, `not_configured`, `no_translation` or `failed`; `threshold`; `checked`; `ambiguous`). When the review is on, every clause the ambiguity model judged `AMBIGUOUS` is listed under `review`, with its `ambiguity`, even if no expression of the reviewed list matched it.

## Findings (`findings.py`)

- **Missing important categories (PBI-07):** `missing` lists the important categories (scope of work, payment, term and delivery, termination) that no classified unit belongs to.
- **Category extraction (PBI-03, PBI-05):** the classified units are sent to `extraction/registry.py`. Each registered category receives its units (Arabic text and predicted categories) in one generative AI request and returns its fields and rule-based risks with evidence. All thirteen categories are registered. Categories run in parallel, one request each, so a failing category does not stop the others.

`.env`: `OPENAI_API_KEY`, `BAYYINAH_LLM_MODEL` (default `gpt-6.1-sol`). Response: `categories` (`{category: {fields, risks, error, ...}}`) and `extraction` (`status`: `ok`, `not_configured`, `no_classification` or `failed`).

## Interface output (`analysis`)

`analysis` gives the interface one display-ready entry per category, in the same layout for every category, so a newly registered category is displayed without interface changes. It is `null` when classification did not run.

| Field | Content |
|---|---|
| `category`, `name`, `important` | Category code, Arabic name, and whether it is an important category |
| `unit_ids` | Units classified under the category |
| `status` | `ok`, `pending` (clauses found, no extraction module yet), `no_clauses` (module registered, no clause in the contract), `unavailable` (extraction did not run), `error` (this category failed) |
| `fields` | `key`, `label`, `value`, `clause`, `evidence`, `warn`. Empty, null and «لا ينطبق» answers are omitted |
| `lists` | `key`, `title`, `columns`, `rows` (a cell is `null` when the contract does not state it) |
| `risks` | `risk_id`, `name`, `kind`, `status`, `found`, `needs_review`, `clauses` (deduplicated), `quotes` |

Labels come from the category's `spec.py` (`LABELS`, `WARN`, `LISTS`) through `extraction/common/display.py`; without `LABELS`, every general field is shown with its question text as the label.

A risk that another found risk already covers is shown once: it is removed from `risks` and listed under `covered` (`risk_id`, `name`, `covered_by`). The pairs are in `COVERED_BY` in `findings.py` (currently `CLIENT-R2` is covered by `PAY-R3`).

## Contract parties (`parties`)

One generative AI request per contract on the contract text, run alongside translation, classification and extraction (`extraction/pre/`, from the preamble notebook v4.2). Returned as `parties`:

| Field | Content |
|---|---|
| `status` | `ok`, `not_configured` (no key), `no_text`, `failed` |
| `fields` | `contract_title`, `contract_date`, `contract_city`, `first_party_name`, `first_party_role`, `second_party_name`, `second_party_role`; each `{value, status, evidence, quality_flags}` with status `found`, `missing` (`غير مذكور`), `blank` (`خانة غير معبأة`) or `needs_review` (`يحتاج مراجعة`) |
| `provider_party` | `{value, status, evidence}`: `الطرف الأول` or `الطرف الثاني` (`found`), or `غير واضح` (`needs_review`) |

Party names are taken from the contract text for display only and are not stored.

## Clauses that need review (`review`, PBI-06)

Switched on with `BAYYINAH_REVIEW_UNCLEAR=on` in `.env`; when it is off or missing, the response has no `review` field and the interface shows nothing. There is no switch in the interface.

- **Unclear wording:** the clause contains an expression from the reviewed list `review/vague_expressions.json` (16 groups, 165 expressions, version `team-review-1`). Matching ignores diacritics and spelling variants of alef, ya and ta marbuta, and matches whole words only (`review/vague.py`).
- **Concerning wording:** a risk or warning was found in the clause by the category rules (from `analysis`).

| Field | Content |
|---|---|
| `list_version` | Version of the expression list |
| `clauses` | In contract order: `unit_id`, `title`, `subtitle`, `text`, `unclear` (`text`, `start`, `end` in the clause text, `kind_name`, `why`, `question`), `concerning` (`risk_id`, `name`, `kind`, `category`, `category_name`) |

Check on the 265 development clauses against the expressions the team accepted in its review (36): the first list found 10 of 36 with 10 of its 16 matches correct; the reviewed list finds 26 of 36 with 26 of its 28 matches correct. The reviewed list includes expressions taken from these same contracts, so its result on them is optimistic and is not an independent evaluation.
