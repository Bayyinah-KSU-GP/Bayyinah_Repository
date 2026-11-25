# Bayyinah (بيّنة)

Contract analysis for freelancers and service providers in Saudi Arabia.

Graduation project — King Saud University, IT496.

## Introduction

Freelancers and small service providers often sign service contracts without legal support, and unclear or one-sided terms are easy to miss. Bayyinah helps the service provider understand a contract before signing it: the user uploads a contract (PDF or TXT) or pastes its text, and Bayyinah splits it into clauses, classifies each clause by topic, extracts the key information, and points out potential risks, each with the quoted contract text that supports it.

The goal is to make the main terms and the potential risks of an Arabic service contract clear and verifiable for a non-specialist, while every result remains traceable to the contract text. Bayyinah supports understanding a contract; it does not replace legal advice.

## Features

- Contract input as PDF (text-based or scanned) or TXT file, or as pasted text.
- Clause splitting with stable clause IDs; the preamble and signatures are separated.
- Clause classification into 13 categories (scope of work, payment, term and delivery, changes, termination, client obligations, relationship of the parties, confidentiality, intellectual property, warranties and liability, dispute resolution, governing law, contract copies and language), or none.
- Contract parties and basic information: title, date and city of conclusion, each party's name and role, and which party is the service provider.
- Key information per category and rule-based risk checks, each with a verbatim quote and its clause ID.
- Missing important categories, unfilled fields, and clauses with unclear or concerning wording (optional, enabled in `.env`).

## Pipeline

```
Contract (PDF, TXT or pasted text)
   │
   ▼
1. Text and clauses        PDF text extraction (v18) or OCR for scanned contracts → clause splitting (v3.7)
   ▼
2. Translation             Arabic → English, for the classifier (Azure AI Translator)
   ▼
3. Classification          Legal-BERT, multi-label: 13 categories or none
   ▼
4. Extraction and risks    one generative AI request per category → rule-based risks with evidence;
   │                       contract parties from the full contract text
   ▼
5. Interface               parties, top risks, clauses by category, category analysis, unfilled fields
```

## Technologies

| Area | Technologies |
|---|---|
| Languages | Python 3.13, JavaScript |
| Server | FastAPI, Uvicorn |
| PDF text extraction | PyMuPDF, fontTools, wordfreq |
| OCR and translation | Azure AI Document Intelligence (`prebuilt-read`), Azure AI Translator |
| Classification | PyTorch, Hugging Face Transformers, Legal-BERT (`nlpaueb/legal-bert-base-uncased`); trained on Kaggle |
| Information extraction | OpenAI API (`gpt-6.1-sol`), structured JSON outputs |
| Interface | React 19, Vite |
| Experiments and data | Jupyter notebooks (Google Colab, Kaggle), pandas, openpyxl |
| Testing | pytest, GitHub Actions |

## Repository structure

| Folder | Contents |
|---|---|
| [`app/`](app/) | The application: API server ([`backend/`](app/backend/)) and web interface ([`frontend/`](app/frontend/)) |
| [`preprocessing/`](preprocessing/) | PDF text extraction and OCR notebooks, and the previous clause splitter version |
| [`classifier/`](classifier/) | Clause classifier: training notebooks, results, reports and model verification |
| [`extraction/`](extraction/) | Information extraction and risk detection: one folder per category, and contract parties |
| [`data/`](data/) | Validation and training data, and the legal knowledge (taxonomy) files |
| [`docs/`](docs/) | Decision log and test-set lock log |
| [`tests/`](tests/) | Automated tests (no API key required) |

## Launch

**Requirements:** Windows, Python 3.13, Node.js LTS, the trained classifier folder (`model_planB`, see [`classifier/`](classifier/)), the ambiguity model folder (`ambiguity_model`, from the team's Google Drive, see [`app/backend/README.md`](app/backend/README.md)), and keys for Azure AI Document Intelligence, Azure AI Translator and the OpenAI API.

**1. Server** (from `app/backend`):

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python fonts.py
python -m uvicorn main:app --reload
```

Fill in the keys and the classifier folder path in `.env` before starting the server. `http://127.0.0.1:8000/health` reports the status of each service.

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

- The locked Saudi test set is not stored in this repository; it is reserved for a single evaluation of the final model.
- API keys are never stored in code, notebooks or data files.
- Bank account numbers in contract texts are masked and are never extracted.
- Prompt examples are not taken from test contracts.

## Authors

See [`AUTHORS`](AUTHORS).
