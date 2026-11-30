# PAY — Payment

Information extraction and risk detection for payment clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `experiments/pay_experiment_v2.ipynb` | Experiment notebook, version v2 (gpt-6.1-sol) |
| `experiments/pay_experiment_v2.1.ipynb` | Experiment notebook, version v2.1 (gpt-6.1-sol) |
| `experiments/pay_gold.xlsx` | Reference answers for the 33 evaluation units (13 development contracts and 20 clauses written by the team), written before the model run |
| `experiments/pay_results_v2.1.xlsx` | Results of v2.1: feasibility sheet, risks, field errors, raw outputs |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

PAY is the only category with a list answer that is scored (the installments: trigger, payment period, amount or percentage), so its module has three more files than the other categories: `schema.py` builds the request and schema with the installment list from `spec.py`, `prompt.md` is a readable copy of the generated request, and `postprocess.py` applies two deterministic corrections before the rules (a single lump-sum installment takes the contract total; a quoted «ريال» means the Saudi riyal).

## Version used in the application

v2.3: `experiments/pay_experiment_v2.1.ipynb` (v2.1) with the clarifications below. All payment clauses of a contract are sent in one request; the model answers 32 closed questions with a verbatim quote and the clause for each answer, and `code/risks.py` decides the risks. `tests/test_pay.py` checks, without an API key, that the rules applied to the reference answers reproduce the expected risks for all 33 units.

### Changes from v2 to v2.1

- **Reference answers:** one development contract corrected to a single installment with a 10-day deadline; installment amounts recorded whenever they are determined by the text without assumption.
- **Code:** a single lump-sum installment with no amount takes the contract total; evidence quoted from more than one clause is accepted when every part is found verbatim.
- **Prompt:** three clarifications — stoppage, breach or compensation costs are not execution expenses; a maximum payment period that applies regardless of the triggering event is recorded only as the payment cap; extra work or hours subject to written agreement count as priced later.

### Changes from v2.1 to v2.2

Two prompt clarifications found on a blank contract template processed by the system; the schema, code and reference answers are unchanged:

- **Account number:** dots, dashes, blanks or empty brackets in place of the account number or IBAN mean the number is not stated, even when the words "IBAN" or "account number" appear.
- **Withholding:** limiting the provider's entitlement on termination (for example to expenses incurred or to the value of work completed) is not a right to deduct or withhold, unless the text expressly grants the client that right.

The reference answers contain no example of either case, so the evaluation confirms that v2.2 introduces no regression; the two clarifications were verified on the blank template of development contract D06, where both answers changed to the correct value.

### Changes from v2.2 to v2.3

Changes made after reviewing the outputs on three contracts:

- **Prompt:** «ريال» without a country means the Saudi riyal; a periodic installment is «دوري», and compensation, penalties or possible expenses are not installments of the agreed fee; when the text gives a period for the client's approval, the answer is «مدة محددة للرد» and the period goes in `approval_days`, not the payment or delivery period.
- **Code:** `postprocess.py` sets the currency to the Saudi riyal when the quoted currency names the riyal and no other currency; in `risks.py`, PAY-R3 is withdrawn when the approval period is quoted, and PAY-R1B when every event-triggered installment quotes a payment period. The evaluation applies the same postprocessing and rules as the application.
- **Across categories:** PAY-R3 is also withdrawn when the client-obligations category quotes an approval period (`extraction/cross_clause/resolve.py`).

## Evaluation

### v2.3 (application)

`code/gold/results_gpt-6.1-sol_pay-v2.3.json`: gpt-6.1-sol, 33 units (13 development contracts and 20 clauses written by the team); `python -m extraction.pay.code.eval --no-run` reproduces these numbers from the saved answers. Every quote was found verbatim in its clause. The questions and rules were developed on the same units, so the results show feasibility rather than performance on unseen contracts.

| Field | Accuracy |
|---|---|
| `total_status` | 100% (33 of 33) |
| `total_amount` | 100% (33 of 33) |
| `amount_words_value` | 100% (33 of 33) |
| `pricing_basis` | 97% (31 of 32) |
| `currency` | 100% (33 of 33) |
| `vat` | 100% (33 of 33) |
| `all_inclusive` | 100% (33 of 33) |
| `extra_services_price` | 100% (33 of 33) |
| `deadline_cap` | 100% (33 of 33) |
| `deadline_cap_days` | 100% (33 of 33) |
| `approval_response` | 100% (33 of 33) |
| `approval_days` | 100% (33 of 33) |
| `method` | 100% (33 of 33) |
| `account_mentioned` | 100% (33 of 33) |
| `invoice_required` | 100% (32 of 32) |
| `late_effects` | 100% (33 of 33) |
| `withhold_right` | 100% (33 of 33) |
| `withhold_basis` | 100% (33 of 33) |
| `withhold_notice` | 100% (33 of 33) |
| `expenses` | 100% (33 of 33) |
| Installment triggers | 100% (32 of 32) |
| Installment payment periods | 100% (32 of 32) |
| Installment amounts or percentages | 100% (32 of 32) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| PAY-R1 | No payment due date | 3 of 3 | 0 | 0 | 0 |
| PAY-R1B | Event-triggered payment without a deadline | 10 of 10 | 0 | 0 | 0 |
| PAY-R2 | Payment contingent on an event outside the provider's control | 2 of 2 | 0 | 0 | 0 |
| PAY-R3 | Payment on client approval with no response period | 2 of 2 | 0 | 0 | 0 |
| PAY-R4 | Consideration not specified | 2 of 2 | 0 | 0 | 0 |
| PAY-R5 | No consequence for late payment | 17 of 17 | 0 | 0 | 0 |
| PAY-R6 | Deduction or withholding without safeguards | 4 of 4 | 0 | 0 | 0 |
| PAY-R7 | Expenses borne by the provider | 1 of 1 | 0 | 0 | 0 |
| PAY-R8 | VAT treatment unclear | 13 of 13 | 0 | 0 | 0 |
| PAY-C1 | Installments do not add up to the total | 1 of 1 | 0 | 0 | 0 |
| PAY-C2 | Amount in figures differs from amount in words | 1 of 1 | 0 | 0 | 0 |
| PAY-INT | Interest on late payments | 1 of 1 | 0 | 0 | 0 |

The one field error is the pricing basis of one clause written by the team.

### Earlier versions

Every version is scored against the same final reference answers.

| Version | Expected risks detected | False alarms | Needs review | Field accuracy (development / authored) | Installment amounts (development / authored) |
|---|---|---|---|---|---|
| v2 | 57 / 57 | 0 | 0 | 99.2% / 100% | 91.7% / 95% |
| v2.1 | 57 / 57 | 0 | 0 | 100% / 99.8% | 100% / 100% |
| v2.2 | 57 / 57 | 0 | 0 | 100% / 99.8% | 100% / 100% |
| v2.3 | 57 / 57 | 0 | 0 | 100% / 99.8% | 100% / 100% |
