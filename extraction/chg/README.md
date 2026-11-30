# CHG — Changes

Information extraction and risk detection for changes clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `experiments/chg_experiment_v1.ipynb` | Experiment notebook, version v1 (gpt-6.1-sol) |
| `experiments/chg_gold.xlsx` | Reference answers, written before the model run |
| `experiments/chg_results_v1.xlsx` | Results of v1: feasibility sheet, risks, field errors, raw outputs |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

`experiments/chg_experiment_v1.ipynb` (v1). The module in `code/` keeps the notebook's question cell (`spec.py`) and risk-rule cell (`risks.py`) and runs them through `../common/notebook_category.py`; `tests/test_categories.py` checks that the system prompt and schema are identical to the notebook's and that the rules applied to the reference answers reproduce the expected risks. One change after conversion: CHG-R01 takes its quote from the question that made it fire (`revision_limit` or `extra_work`); when it fires does not change.

## Evaluation

### Experiment notebook v1 (the version used in the application)

`experiments/chg_results_v1.xlsx`: gpt-6.1-sol, 8 units from the Saudi training subset. Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

| Field | Accuracy |
|---|---|
| `revision_limit` | 100% (8 of 8) |
| `revision_count` | 100% (8 of 8) |
| `extra_work` | 100% (8 of 8) |
| `change_effect` | 100% (8 of 8) |
| `amendment` | 100% (8 of 8) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| CHG-R01 | Unlimited free revisions or additions | no example | 0 | 0 | 0 |
| CHG-R02 | Number of revision rounds not specified | 6 of 6 | 0 | 0 | 0 |
| CHG-R03 | Treatment of extra work not specified | 2 of 2 | 0 | 0 | 0 |
| CHG-R04 | Contract can be amended by one party | no example | 0 | 0 | 0 |
