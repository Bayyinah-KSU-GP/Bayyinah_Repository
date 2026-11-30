# TIME — Duration and Delivery

Information extraction and risk detection for duration and delivery clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `experiments/time_experiment_v1.ipynb` | Experiment notebook, version v2.1 (gpt-6.1-sol) |
| `experiments/time_gold.xlsx` | Reference answers, written before the model run |
| `experiments/time_results_v1.xlsx` | Results of prompt version v2.1 (as recorded in its settings sheet) |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

v2.2: `experiments/time_experiment_v1.ipynb` (v2.1) with one revised note. The module in `code/` keeps the notebook's question cell (`spec.py`) and risk-rule cell (`risks.py`) and runs them through `../common/notebook_category.py`. After reviewing the outputs on three contracts, the note on `delivery_count` was revised so that a service provided on request or periodically is recognized, and TIME-R02 became an absence risk with no quote. `tests/test_categories.py` checks that the schema is identical to the notebook's, that the system prompt differs only in that note, and that the rules applied to the reference answers reproduce the expected risks. The results of v2.2 are below, followed by those of v2.1.

## Evaluation

### v2.2 (application)

`code/gold/results_gpt-6.1-sol_time-v2.2.json`: gpt-6.1-sol, the same 14 units and reference answers as v2.1; `python -m extraction.time.code.eval --no-run` reproduces these numbers from the saved answers. Every quote was found verbatim in its clause (43 of 43).

| Field | Accuracy |
|---|---|
| `start` | 100% (14 of 14) |
| `delivery` | 86% (12 of 14) |
| `delivery_count` | 93% (13 of 14) |
| `term` | 100% (14 of 14) |
| `client_delay_extends` | 100% (14 of 14) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| TIME-R01 | Completion date not specified | 3 of 4 | 1 | 1 | 0 |
| TIME-R02 | Contract term not extended when the client is late | 4 of 4 | 0 | 0 | 0 |
| TIME-R03 | Start date not stated | 1 of 1 | 0 | 0 | 0 |

The two TIME-R01 differences come from `delivery`, which decides that risk:
- D08 (missed): the model took a 48-hour period for submitting customs data as the delivery period, so the risk did not fire; the reference answer has no delivery date for the service.
- D10 (false alarm): «قبل انتهاء مدة العقد بفترة كافية» was read as general wording, while the reference answer takes the contract's stated duration.

### Experiment notebook v2.1

`experiments/time_results_v1.xlsx`: gpt-6.1-sol, 14 units from the Saudi training subset. Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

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
