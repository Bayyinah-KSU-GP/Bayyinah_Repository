# IP — Intellectual Property

Information extraction and risk detection for intellectual property clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `experiments/ip_experiment_v1.ipynb` | First version, prepared from the experiment template |
| `experiments/ip_experiment_v2.ipynb` | Experiment notebook, version v2 (gpt-6.1-sol) |
| `experiments/ip_gold.xlsx` | Reference answers for v2, written before the model run |
| `experiments/ip_results_v2.xlsx` | Results of v2: feasibility sheet, risks, field errors, raw outputs |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

`experiments/ip_experiment_v2.ipynb` (v2). The module in `code/` keeps the notebook's question cell (`spec.py`) and risk-rule cell (`risks.py`) unchanged and runs them through `../common/notebook_category.py`; `tests/test_categories.py` checks that the system prompt and schema are identical to the notebook's and that the rules applied to the reference answers reproduce the expected risks.

## Evaluation

### Experiment notebook v2 (the version used in the application)

`experiments/ip_results_v2.xlsx`: gpt-6.1-sol, 6 units from the Saudi training subset. Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

| Field | Accuracy |
|---|---|
| `ip_owner` | 100% (6 of 6) |
| `ip_transfer` | 100% (6 of 6) |
| `ip_restrictions` | 100% (6 of 6) |
| `ip_portfolio` | 83% (5 of 6) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| IP-R1 | Ownership of deliverables passes to the client without an explicit payment condition | no example | 0 | 0 | 0 |
| IP-R2 | Ownership of deliverables transferred with no explicit exception for prior rights | 1 of 1 | 0 | 0 | 0 |
| IP-R3 | Explicit ban on showing the deliverables in the provider's portfolio | no example | 1 | 0 | 0 |
