# Bayyinah (بيّنة)

Contract analysis for freelancers and service providers in Saudi Arabia.

Graduation project — King Saud University, IT496.

## Introduction

Freelancers and small service providers often sign service contracts without legal support, and unclear or one-sided terms are easy to miss. Bayyinah helps the service provider understand a contract before signing it: the user uploads a contract (PDF or TXT) or pastes its text, and Bayyinah splits it into clauses, classifies each clause by topic, extracts the key information, and points out potential risks, each with the quoted contract text that supports it.

The goal is to make the main terms and the potential risks of an Arabic service contract clear and verifiable for a non-specialist, while every result remains traceable to the contract text. Bayyinah supports understanding a contract; it does not replace legal advice.

## Features

- Contract input as PDF (text-based or scanned) or TXT file, or as pasted text.
- Clause splitting with stable clause IDs; the preamble and signatures are separated.
- Clause classification into 13 categories (scope of work, payment, duration and delivery, changes, termination, client obligations, relationship of the parties, confidentiality, intellectual property, warranty and liability, dispute resolution, governing law and jurisdiction, contract copies), or OTHER.
- Ambiguity detection: clauses whose wording can reasonably be read in more than one way, with the type of ambiguity.
- Contract parties and basic information: title, date and city of conclusion, each party's name and role, and which party is the service provider.
- Key information per category and rule-based risk checks within each category and across categories, each with a verbatim quote and its clause ID.
- A simplified Arabic explanation of every clause and of each identified risk.
- Missing important categories and unfilled fields.
- The original PDF with the selected clause highlighted, and a downloadable analysis report.

## Pipeline

```
Contract (PDF, TXT or pasted text)
   │
   ▼
1. Text and clauses        PDF text extraction (v18) or OCR for scanned contracts → clause splitting (v3.8)
   ▼
2. Translation             Arabic → English, for the classifier (Azure AI Translator)
   ▼
3. Classification          Legal-BERT, multi-label: 13 categories or OTHER
   │                       ambiguity: Legal-BERT ensemble OR Arabic lexicon, with the ambiguity type
   ▼
4. Extraction and risks    one generative AI request per category → rule-based risks with evidence;
   │                       contract parties from the full contract text; risks across categories
   ▼
5. Explanations            generative AI: a simplified explanation of every clause; each risk keeps its
   │                       fixed explanation from the legal taxonomy, with an optional short note
   ▼
6. Interface               parties, top risks, clauses with explanations, ambiguity, category analysis,
                           unfilled fields, highlighted PDF, analysis report
```

## Technologies

| Area | Technologies |
|---|---|
| Languages | Python 3.13, JavaScript |
| Server | FastAPI, Uvicorn |
| PDF text extraction | PyMuPDF, fontTools, wordfreq |
| OCR and translation | Azure AI Document Intelligence (`prebuilt-read`), Azure AI Translator |
| Classification and ambiguity detection | PyTorch, Hugging Face Transformers, Legal-BERT (`nlpaueb/legal-bert-base-uncased`); both models trained on Google Colab, classical baselines on Kaggle |
| Information extraction and explanations | OpenAI API (`gpt-6.1-sol`), structured JSON outputs |
| Interface | React 19, Vite |
| Experiments and data | Jupyter notebooks (Google Colab, Kaggle), pandas, openpyxl |
| Testing | pytest, GitHub Actions |

## Repository structure

| Folder | Contents |
|---|---|
| [`app/`](app/) | The application: API server ([`backend/`](app/backend/)) and web interface ([`frontend/`](app/frontend/)) |
| [`preprocessing/`](preprocessing/) | PDF text extraction and OCR notebooks, and the previous clause splitter version |
| [`classifier/`](classifier/) | Clause classifier: training notebooks, results and model verification |
| [`ambiguity/`](ambiguity/) | Ambiguity model: training notebook, results and model verification |
| [`extraction/`](extraction/) | Information extraction and risk detection: one folder per category, and contract parties |
| [`data/`](data/) | Data of the clause classifier (BSCC) and of the ambiguity model |
| [`tests/`](tests/) | Automated tests (no API key required) |

## Launch

**Requirements:** Windows, Python 3.13, Node.js LTS, the trained classifier folder (`model_final`, see [`classifier/`](classifier/)), the ambiguity model folder (`detection_seed2026`, `detection_seed7`, `detection_seed42` and `type_model`), and keys for Azure AI Document Intelligence, Azure AI Translator and the OpenAI API.

**1. Server** (from `app/backend`):

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python fonts.py
python -m uvicorn main:app --reload
```

Fill in the keys and the two model folder paths (`BAYYINAH_MODEL_DIR` and `BAYYINAH_AMBIGUITY_DIR`) in `.env` before starting the server. If Windows blocks `activate`, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first. `http://127.0.0.1:8000/health` reports the status of each service.

**2. Interface** (from `app/frontend`, in a second terminal):

```
npm install
npm run dev
```

Open `http://localhost:5173`.

**Tests** (from the repository root):

```
pip install -r requirements.txt
python -m pytest
```

Details: [`app/backend/README.md`](app/backend/README.md) and [`app/frontend/README.md`](app/frontend/README.md).

## Data policy

- The Saudi test set (`data/bscc/saudi_test_*`) was used only for the final evaluation of the final model; it was not used for training, threshold selection or prompt design. It is included so that the reported results can be checked.
- API keys are never stored in code, notebooks or data files.
- Bank account numbers in contract texts are masked and are never extracted.
- Prompt examples are not taken from test contracts.

## Use of generative AI

As stated in the report's Generative AI Use Disclosure, the following code was written or revised with the help of generative AI tools. In every case the team reviewed, applied and tested it.

| File | Tool | Use |
|---|---|---|
| `app/backend/engine/contract_splitter_v3_8.py` | ChatGPT (GPT-6) | Suggested fixes for splitting the preamble and the signature lines (changes from v3.7 to v3.8) |
| `app/backend/measure_cost.py` | Claude (Claude Opus 5.5) | Script that measures the time and token usage of each analysis |
| `app/backend/findings.py` (`reconcile_categories`, service obligation rule) | Claude (Claude Opus 5.5) | Rule that adds the scope of work category to clauses of the form «يلتزم الطرف الثاني بـ…» |
| Classifier files | Claude (Claude Opus 5.5) | Listed in [`classifier/README.md`](classifier/README.md) |

## Authors

See [`AUTHORS.md`](AUTHORS.md).
