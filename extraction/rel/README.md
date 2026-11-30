# REL — Relationship of the Parties

Information extraction and risk detection for relationship of the parties clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `experiments/rel_experiment_v1.ipynb` | First version, prepared from the experiment template |
| `experiments/rel_experiment_v2.ipynb` | Experiment notebook, version v2 (gpt-6.1-sol) |
| `experiments/rel_gold.xlsx` | Reference answers for v2, written before the model run |
| `experiments/rel_results_v2.xlsx` | Results of v2: feasibility sheet, risks, field errors, raw outputs |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

`experiments/rel_experiment_v2.ipynb` (v2). The module in `code/` keeps the notebook's question cell (`spec.py`) and risk-rule cell (`risks.py`) unchanged and runs them through `../common/notebook_category.py`; `tests/test_categories.py` checks that the system prompt and schema are identical to the notebook's and that the rules applied to the reference answers reproduce the expected risks.

## Evaluation

### Experiment notebook v2 (the version used in the application)

`experiments/rel_results_v2.xlsx`: gpt-6.1-sol, 10 units from the Saudi training subset. Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

| Field | Accuracy |
|---|---|
| `rel_status` | 100% (10 of 10) |
| `rel_authority` | 100% (10 of 10) |
| `rel_control` | 100% (10 of 10) |
| `rel_exclusivity` | 90% (9 of 10) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| REL-R1 | Relationship explicitly described as employment | no example | 0 | 0 | 0 |
| REL-R2 | Provider explicitly authorized to bind the client | no example | 0 | 0 | 0 |
| REL-R3 | Exclusivity or a ban on working for other clients | 1 of 1 | 1 | 0 | 0 |
