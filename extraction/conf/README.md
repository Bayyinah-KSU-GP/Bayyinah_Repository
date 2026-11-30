# CONF — Confidentiality

Information extraction and risk detection for confidentiality clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `experiments/conf_experiment_v1.ipynb` | First version, prepared from the experiment template |
| `experiments/conf_experiment_v2.ipynb` | Experiment notebook, version v2 (gpt-6.1-sol) |
| `experiments/conf_gold.xlsx` | Reference answers for v2, written before the model run |
| `experiments/conf_results_v2.xlsx` | Results of v2: feasibility sheet, risks, field errors, raw outputs |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

`experiments/conf_experiment_v2.ipynb` (v2). The module in `code/` keeps the notebook's question cell (`spec.py`) and risk-rule cell (`risks.py`) unchanged and runs them through `../common/notebook_category.py`; `tests/test_categories.py` checks that the system prompt and schema are identical to the notebook's and that the rules applied to the reference answers reproduce the expected risks.

## Evaluation

### Experiment notebook v2 (the version used in the application)

`experiments/conf_results_v2.xlsx`: gpt-6.1-sol, 10 units from the Saudi training subset. Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

| Field | Accuracy |
|---|---|
| `conf_parties` | 100% (10 of 10) |
| `conf_duration` | 90% (9 of 10) |
| `conf_disclosure` | 100% (10 of 10) |
| `conf_information` | 80% (8 of 10) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| CONF-R1 | Confidentiality obligation on the provider only | no example | 0 | 0 | 0 |
| CONF-R2 | Confidentiality continues after the contract with no stated time limit | 2 of 2 | 0 | 0 | 0 |
| CONF-R3 | Explicit disclosure ban with no stated exception | 1 of 1 | 0 | 0 | 0 |
