# LAW — Governing Law and Jurisdiction

Information extraction and risk detection for governing law and jurisdiction clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `experiments/law_experiment_v1.ipynb` | Experiment notebook, version v1 (gpt-6.1-sol) |
| `experiments/law_gold.xlsx` | Reference answers, written before the model run |
| `experiments/law_results_v1.xlsx` | Results of v1: feasibility sheet, risks, field errors, raw outputs |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

`experiments/law_experiment_v1.ipynb` (v1). The module in `code/` keeps the notebook's question cell (`spec.py`) and risk-rule cell (`risks.py`) and runs them through `../common/notebook_category.py`; `tests/test_categories.py` checks that the system prompt and schema are identical to the notebook's and that the rules applied to the reference answers reproduce the expected risks. Changes after conversion: LAW-R03 is named «الجهة المختصة غير محددة أو غير محسومة» as in the taxonomy, and LAW-R02 and LAW-R03 take their quote from the answer that made them fire; when they fire does not change. When DISP-R03 reports the same open choice, LAW-R03 is not shown twice.

## Evaluation

### Experiment notebook v1 (the version used in the application)

`experiments/law_results_v1.xlsx`: gpt-6.1-sol, 12 units from the Saudi training subset. Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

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
