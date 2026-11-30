# Bayyinah API

FastAPI server that analyzes Arabic service contracts: PDF text extraction (v18), Azure OCR for scanned contracts, clause splitting (v3.8), translation, clause classification, ambiguity detection, category extraction with risk detection, and simplified explanations of clauses and risks.

## Setup (Windows, Python 3.13)

From `app/backend`:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python fonts.py
```

- Fill in `.env`: the OpenAI key, the Azure Translator key, the Azure Document Intelligence values (needed only for scanned contracts), and the paths of the two model folders (`BAYYINAH_MODEL_DIR`, `BAYYINAH_AMBIGUITY_DIR`).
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

The final clause classifier (see [`classifier/README.md`](../../classifier/README.md)) classifies the English text of each unit. The category order is read from the model's `config.json` and the threshold (0.50) from `run_info.json`. Inference matches the training notebooks and `classifier/scripts/verify_model_final.py`: truncation at 512 tokens, sigmoid per category, a category is assigned when its probability is at least the threshold, and a unit with no category is `OTHER`. The model is loaded once when the server starts.

`.env`: `BAYYINAH_MODEL_DIR` (the `model_final` folder, kept outside the repository). Response: `categories` and `scores` on each unit, and `classification` (`status`: `ok`, `not_configured`, `no_translation` or `failed`; `threshold`; `model`).

Working check on a contract of the Saudi training subset (the model was trained on these contracts, so this is not an evaluation):

```
python check_classification.py <contract.pdf> D06
```

## Findings (`findings.py`)

- **Missing important categories (PBI-07):** `missing` lists the important categories (scope of work, payment, duration and delivery, termination) that no classified unit belongs to.
- **Category extraction (PBI-03, PBI-05):** the classified units are sent to `extraction/registry.py`. Each registered category receives its units (Arabic text and predicted categories) in one generative AI request and returns its fields and rule-based risks with evidence. All thirteen categories are registered. Categories run in parallel, one request each, so a failing category does not stop the others.
- **Across categories:** `build_analysis` then applies `extraction/cross_clause` to the extracted answers (no extra request): party roles from the preamble (`roles.py`, using `parties.provider_party`), the five cross-clause risks X-1 to X-5 (`risks.py`, shown on the card of their category), and absence risks that another category settles (`resolve.py`). A settled risk is removed from `risks` and listed under `resolved` (`risk_id`, `name`, `resolved_by`). See [`extraction/cross_clause/README.md`](../../extraction/cross_clause/README.md).

`.env`: `OPENAI_API_KEY`, `BAYYINAH_LLM_MODEL` (default `gpt-6.1-sol`). Response: `categories` (`{category: {fields, risks, error, ...}}`) and `extraction` (`status`: `ok`, `not_configured`, `no_classification` or `failed`).

## Ambiguity detection (`ambiguity.py`, PBI-06)

The ambiguity model (see [`ambiguity/README.md`](../../ambiguity/README.md)) reads the English text of each unit: three Legal-BERT detection models (seeds 2026, 7 and 42) whose probabilities are averaged, and a type model. A unit is `AMBIGUOUS` when the averaged probability is at least the threshold in `detection_thresholds.json` (0.45) or when the Arabic lexicon `lexicon_original.txt` matches its Arabic text (Hybrid). The type comes from the matched lexicon phrases when there are any, otherwise from the most probable of TEMP, DISC, STD and INC.

`.env`: `BAYYINAH_AMBIGUITY_DIR` (the `ambiguity_model` folder, kept outside the repository). Response: `ambiguity` on each unit (`label`, `p_ambiguous`, `by_model`, `by_lexicon`, `spans`, `types`), and `ambiguity` on the contract (`status`: `ok`, `not_configured`, `no_translation` or `failed`; `threshold`; `checked`; `ambiguous`). A failure does not stop the rest of the analysis.

## Explanations (`explain/`, PBI-08)

- **Clauses (`explain/clauses.py`):** the generative model writes a short explanation in simple Arabic of every analyzed unit, eight units per request. An explanation that introduces a figure not found in the clause is rejected. Response: `explanations` (`{unit_id: text | null}`); `null` means that no explanation is available.
- **Risks (`explain/risks.py`):** each found risk keeps its fixed explanation (`why`, from the reviewed legal taxonomy). Risks that do not need review are sent with their quotations and clause text, six per request, and the model may add a short note on the effect in this contract; a note that adds a figure is rejected, and if the request fails the fixed explanation is kept.

`.env`: `BAYYINAH_EXPLAIN_CLAUSES` and `BAYYINAH_EXPLAIN_RISKS` (both `on` by default).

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

A risk that another found risk already covers is shown once: it is removed from `risks` and listed under `covered` (`risk_id`, `name`, `covered_by`). The pairs are in `COVERED_BY` in `findings.py`: `CLIENT-R2` is covered by `PAY-R3`, `LAW-R03` by `DISP-R03`, `IP-R1` by `X-1` and `TIME-R02` by `X-4`.

## Contract parties (`parties`)

One generative AI request per contract on the contract text, run alongside translation, classification and extraction (`extraction/pre/`, from the preamble notebook v4.2). Returned as `parties`:

| Field | Content |
|---|---|
| `status` | `ok`, `not_configured` (no key), `no_text`, `failed` |
| `fields` | `contract_title`, `contract_date`, `contract_city`, `first_party_name`, `first_party_role`, `second_party_name`, `second_party_role`; each `{value, status, evidence, quality_flags}` with status `found`, `missing` (`غير مذكور`), `blank` (`خانة غير معبأة`) or `needs_review` (`يحتاج مراجعة`) |
| `provider_party` | `{value, status, evidence}`: `الطرف الأول` or `الطرف الثاني` (`found`), or `غير واضح` (`needs_review`) |

Party names are taken from the contract text for display only and are not stored.

## Unclear wording list (`review`, optional)

An earlier feature, kept as an option; ambiguity detection is done by the ambiguity model above. Switched on with `BAYYINAH_REVIEW_UNCLEAR=on` in `.env`; when it is off or missing, the response has no `review` field and the interface shows nothing. There is no switch in the interface.

- **Unclear wording:** the clause contains an expression from the reviewed list `review/vague_expressions.json` (16 groups, 165 expressions, version `team-review-1`). Matching ignores diacritics and spelling variants of alef, ya and ta marbuta, and matches whole words only (`review/vague.py`).
- **Concerning wording:** a risk or warning was found in the clause by the category rules (from `analysis`).

| Field | Content |
|---|---|
| `list_version` | Version of the expression list |
| `clauses` | In contract order: `unit_id`, `title`, `subtitle`, `text`, `unclear` (`text`, `start`, `end` in the clause text, `kind_name`, `why`, `question`), `concerning` (`risk_id`, `name`, `kind`, `category`, `category_name`) |

Check on the 265 clauses of the Saudi training subset against the expressions the team accepted in its review (36): the first list found 10 of 36 with 10 of its 16 matches correct; the reviewed list finds 26 of 36 with 26 of its 28 matches correct. The reviewed list includes expressions taken from these same contracts, so its result on them is optimistic and is not an independent evaluation.

## Endpoint: `POST /pdf/highlight`

Form data: `file` (the contract PDF), `clause` (the clause text) and `page` (optional). Returns the PDF with the clause highlighted when its text is found on a page; the headers `X-Bayyinah-Highlighted` and `X-Bayyinah-Page` give the result. The file is not stored.

## Measuring time and cost (`measure_cost.py`)

Analyzes one or more contracts exactly as the application does and reports the time of each analysis and the tokens and cost of every OpenAI request, read from the `usage` field of each response:

```
python measure_cost.py "path\to\contract1.pdf" "path\to\contract2.pdf"
```
