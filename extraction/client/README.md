# CLIENT — Client Obligations

Information extraction and risk detection for client obligations clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `experiments/client_experiment_v1.ipynb` | First version, prepared from the experiment template |
| `experiments/client_experiment_v3.ipynb` | Experiment notebook, version v3 (gpt-6.1-sol) |
| `experiments/client_gold.xlsx` | Reference answers for v3, written before the model run |
| `experiments/client_results_v3.xlsx` | Results of v3: feasibility sheet, risks, field errors, raw outputs |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

`experiments/client_experiment_v3.ipynb` (v3). The module in `code/` keeps the notebook's question cell (`spec.py`) and risk-rule cell (`risks.py`) unchanged and runs them through `../common/notebook_category.py`; `tests/test_categories.py` checks that the system prompt and schema are identical to the notebook's and that the rules applied to the reference answers reproduce the expected risks. One change after conversion: CLIENT-R1 shows the general wording found in the clause as its evidence.

## Evaluation

### Experiment notebook v3 (the version used in the application)

`experiments/client_results_v3.xlsx`: gpt-6.1-sol, 9 units from the Saudi training subset. Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

| Field | Accuracy |
|---|---|
| `client_information` | 78% (7 of 9) |
| `client_support` | 100% (9 of 9) |
| `client_approval` | 100% (9 of 9) |
| `client_delay` | 100% (9 of 9) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| CLIENT-R1 | Client's duty to provide information or support is general and unspecified | 2 of 2 | 0 | 0 | 0 |
| CLIENT-R2 | Client approval required with no response period | 2 of 2 | 0 | 0 | 0 |
| CLIENT-R3 | Provider bears the consequences of delay caused by the client | no example | 0 | 0 | 0 |
