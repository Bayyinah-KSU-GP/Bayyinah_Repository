# SCOPE — Scope of Work

Information extraction and risk detection for scope of work clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `scope_experiment.ipynb` | Experiment notebook, version v3 (gpt-6.1-sol) |
| `scope_gold.xlsx` | Reference answers, written before the model run |
| `scope_results_v1.xlsx` | Results of prompt version v3 (as recorded in its settings sheet) |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

`scope_experiment.ipynb` (v3). The module in `code/` keeps the notebook's question cell (`spec.py`) and risk-rule cell (`risks.py`) unchanged and runs them through `../common/notebook_category.py`; `tests/test_categories.py` checks that the system prompt and schema are identical to the notebook's and that the rules applied to the reference answers reproduce the expected risks.

## Evaluation

`scope_results_v1.xlsx`: gpt-6.1-sol, 13 units: 13 validation-set contracts. Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

| Field | Accuracy |
|---|---|
| `named_items` | 92% (12 of 13) |
| `has_count` | 100% (13 of 13) |
| `exclusions` | 100% (13 of 13) |
| `location` | 92% (12 of 13) |
| `acceptance` | 100% (13 of 13) |
| `annex_ref` | 100% (13 of 13) |
| `open_ended` | 100% (13 of 13) |
| `quality` | 92% (12 of 13) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| SCOPE-R01 | Open-ended, undefined scope of work | 6 of 6 | 0 | 0 | 0 |
| SCOPE-R02 | No definition of completion or acceptance | 10 of 10 | 0 | 0 | 0 |
| SCOPE-R03 | No exclusions clause | 6 of 6 | 0 | 0 | 0 |
| SCOPE-R04 | Scope refers to an annex (check that it is attached and detailed) | 4 of 4 | 0 | 0 | 0 |
| SCOPE-R05 | Open wording that allows the scope to expand | 2 of 2 | 0 | 0 | 0 |
| SCOPE-R06 | Acceptance left to the client's satisfaction or discretion | no example | 0 | 0 | 0 |
