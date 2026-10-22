# Payment extraction (PAY) — v2.2

## Approach

- **One request per contract:** all payment clauses of a contract are sent together, each prefixed by its clause ID (e.g. `[D01-005]`).
- **Closed-option questions** (`spec.py`): 32 questions; the model responds in strict JSON (structured outputs).
- **Evidence for every answer:** `value`, `evidence` (verbatim quote) and `clause` (source clause ID).
- **Rule-based risks** (`risks.py`): risks are computed in code from the answers, not decided by the model.
- **Evidence check:** if a risk fires but its quoted evidence is not found verbatim in the contract text, the risk is marked *needs review*.

## Files

| File | Description |
|---|---|
| `pay_experiment.ipynb` | Experiment notebook (v2.1, Colab) |
| `pay_gold.xlsx` | Reference answers for the 33 evaluation units (13 development contracts + 20 authored clauses): field values, installments, expected risks, and clause texts |
| `pay_results_v2.1.xlsx` | Results: feasibility assessment, risk and field accuracy, error details, and raw model outputs |
| `code/` | Module code used by the system and the tests |

### `code/`

| File | Description |
|---|---|
| `spec.py` | Questions, options and general prompt rules |
| `schema.py` | Builds the JSON schema and the prompt from `spec.py` |
| `prompt.md` | Generated, readable copy of the prompt |
| `postprocess.py` | Deterministic corrections before risk evaluation (single-installment amount) |
| `risks.py` | Risk rules and evidence check |
| `extract.py` | Unified interface `extract(contract)` |
| `ids.py` | Mapping to taxonomy IDs (completed after legal approval) |
| `eval.py` | Evaluation against the reference answers |
| `gold/` | Reference answers and inputs in JSON (machine-readable form of `pay_gold.xlsx`) |
| `experiment_v2.ipynb` | Earlier experiment notebook (v2) |

## Risks

| ID | Risk | Type |
|---|---|---|
| PAY-R1 | No payment due date | Risk |
| PAY-R1B | Event-triggered payment without a deadline | Alert |
| PAY-R2 | Payment contingent on an event outside the provider's control | Risk |
| PAY-R3 | Payment on client approval with no response period | Risk |
| PAY-R4 | Consideration not specified | Risk |
| PAY-R5 | No consequence for late payment | Risk |
| PAY-R6 | Deduction or withholding without safeguards | Risk |
| PAY-R7 | Expenses borne by the provider | Alert |
| PAY-R8 | VAT treatment unclear | Risk |
| PAY-C1 | Installments do not add up to the total | Check |
| PAY-C2 | Amount in figures differs from amount in words | Check |
| PAY-INT | Interest on late payments | Alert |

## Usage

```python
from extraction.pay.code.extract import extract
r = extract({"contract_id": "D01", "clauses": [{"id": "D01-005", "text": "..."}]})
for x in r["risks"]:
    print(x["risk_id"], x["status"], x["evidence"])
```

```bash
python -m extraction.pay.code.eval            # run the model and evaluate (key from app/backend/.env or OPENAI_API_KEY)
python -m extraction.pay.code.eval --no-run   # re-evaluate saved results
```

## Results

Model: gpt-6.1-sol. Both versions are scored against the same final reference answers.

| Version | Expected risks detected | False alarms | Needs review | Field accuracy (development / authored) | Installment amounts (development / authored) |
|---|---|---|---|---|---|
| v2 | 57 / 57 | 0 | 0 | 99.2% / 100% | 91.7% / 95% |
| v2.1 | 57 / 57 | 0 | 0 | 100% / 99.8% | 100% / 100% |
| **v2.2** | **57 / 57** | **0** | **0** | **100% / 99.8%** | **100% / 100%** |

- The only remaining field error in v2.1 (pricing basis in one authored clause) was answered correctly in v2, indicating run-to-run variation on borderline questions.
- The prompt was developed on these same units; the results demonstrate feasibility and do not measure performance on unseen contracts.

### Changes from v2 to v2.1

- **Reference answers:** one development contract corrected to a single installment with a 10-day deadline; installment amounts recorded whenever they are determined by the text without assumption.
- **Code:** a single lump-sum installment with no amount takes the contract total; evidence quoted from more than one clause is accepted when every part is found verbatim.
- **Prompt:** three clarifications — stoppage, breach or compensation costs are not execution expenses; a maximum payment period that applies regardless of the triggering event is recorded only as the payment cap; extra work or hours subject to written agreement count as priced later.

### Changes from v2.1 to v2.2

Two prompt clarifications found on a blank contract template processed by the system; the schema, code and reference answers are unchanged:

- **Account number:** dots, dashes, blanks or empty brackets in place of the account number or IBAN mean the number is not stated, even when the words "IBAN" or "account number" appear.
- **Withholding:** limiting the provider's entitlement on termination (for example to expenses incurred or to the value of work completed) is not a right to deduct or withhold, unless the text expressly grants the client that right.

The reference answers contain no example of either case, so the evaluation confirms that v2.2 introduces no regression; the two clarifications were verified on the blank template of development contract D06, where both answers changed to the correct value. Results of each run are saved per prompt version (`gold/results_<model>_<version>.json`).

`tests/test_pay.py` verifies, without an API key, that the risk rules applied to the reference answers reproduce the expected risks for all 33 units.
