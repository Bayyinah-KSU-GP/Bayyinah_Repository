# LAW — Governing Law and Jurisdiction

Information extraction and risk detection for governing law and jurisdiction clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `law_experiment.ipynb` | Experiment notebook, version v1 (gpt-6.1-sol) |
| `law_gold.xlsx` | Reference answers, written before the model run |
| `law_results_v1.xlsx` | Results of v1: feasibility sheet, risks, field errors, raw outputs |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

`law_experiment.ipynb` (v1). The module in `code/` keeps the notebook's question cell (`spec.py`) and risk-rule cell (`risks.py`) unchanged and runs them through `../common/notebook_category.py`; `tests/test_categories.py` checks that the system prompt and schema are identical to the notebook's and that the rules applied to the reference answers reproduce the expected risks.

## Evaluation

`law_results_v1.xlsx`: gpt-6.1-sol, 12 units: 12 validation-set contracts. Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

| Field | Accuracy |
|---|---|
| `governing_law` | 100% (12 of 12) |
| `forum` | 100% (12 of 12) |
| `venue` | 100% (12 of 12) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| LAW-R01 | Governing law not stated | 3 of 3 | 0 | 0 | 0 |
| LAW-R02 | Foreign governing law or forum | no example | 0 | 0 | 0 |
| LAW-R03 | Competent forum not specified | 5 of 5 | 0 | 0 | 0 |
