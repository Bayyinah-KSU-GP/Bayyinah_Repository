# TIME — Term and Delivery

Information extraction and risk detection for term and delivery clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `time_experiment.ipynb` | Experiment notebook, version v2.1 (gpt-6.1-sol) |
| `time_gold.xlsx` | Reference answers, written before the model run |
| `time_results_v1.xlsx` | Results of prompt version v2.1 (as recorded in its settings sheet) |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

`time_experiment.ipynb` (v2.1). The module in `code/` keeps the notebook's question cell (`spec.py`) and risk-rule cell (`risks.py`) unchanged and runs them through `../common/notebook_category.py`; `tests/test_categories.py` checks that the system prompt and schema are identical to the notebook's and that the rules applied to the reference answers reproduce the expected risks.

## Evaluation

`time_results_v1.xlsx`: gpt-6.1-sol, 14 units: 14 validation-set contracts. Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

| Field | Accuracy |
|---|---|
| `start` | 100% (14 of 14) |
| `delivery` | 93% (13 of 14) |
| `delivery_count` | 100% (14 of 14) |
| `term` | 100% (14 of 14) |
| `client_delay_extends` | 100% (14 of 14) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| TIME-R01 | Completion date not specified | 4 of 4 | 1 | 0 | 0 |
| TIME-R02 | Contract term not extended when the client is late | 4 of 4 | 0 | 0 | 0 |
| TIME-R03 | Start date not stated | 1 of 1 | 0 | 0 | 0 |
