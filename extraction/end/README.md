# END — Termination

Information extraction and risk detection for termination clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `experiments/end_experiment_v1.ipynb` | Experiment notebook, version v1 (gpt-6.1-sol) |
| `experiments/end_gold.xlsx` | Reference answers, written before the model run |
| `experiments/end_results_v1.xlsx` | Results of v1: feasibility sheet, risks, field errors, raw outputs |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

`experiments/end_experiment_v1.ipynb` (v1). The module in `code/` keeps the notebook's question cell (`spec.py`) and risk-rule cell (`risks.py`) unchanged and runs them through `../common/notebook_category.py`; `tests/test_categories.py` checks that the system prompt and schema are identical to the notebook's and that the rules applied to the reference answers reproduce the expected risks. One change after conversion: END-R02 is shown as an alert, matching the taxonomy; the rule itself is unchanged.

## Evaluation

### Experiment notebook v1 (the version used in the application)

`experiments/end_results_v1.xlsx`: gpt-6.1-sol, 11 units: 8 from the Saudi training subset and 3 written by the team (T01, T02, T03; authored text, not from the Saudi test subset). Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

| Field | Accuracy |
|---|---|
| `termination_right` | 91% (10 of 11) |
| `termination_reasons` | 82% (9 of 11) |
| `ordinary_notice` | 100% (11 of 11) |
| `ordinary_notice_days` | 100% (11 of 11) |
| `cure_period` | 91% (10 of 11) |
| `earned_payment` | 91% (10 of 11) |
| `immediate_termination` | 100% (11 of 11) |
| `immediate_cases` | 100% (11 of 11) |
| `termination_distinction` | 100% (11 of 11) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| END-R01 | Immediate termination without payment for completed work | 1 of 1 | 0 | 0 | 0 |
| END-R02 | No notice period for ordinary termination | 2 of 2 | 0 | 0 | 0 |
| END-R03 | No distinction between termination for cause and without cause | 1 of 1 | 0 | 0 | 0 |
