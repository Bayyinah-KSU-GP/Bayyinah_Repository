# LIAB — Warranties and Liability

Information extraction and risk detection for warranties and liability clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `liab_experiment_v1.ipynb` | Experiment notebook on gpt-4.1-mini; the model also decides the risks |
| `liab_experiment_v2.ipynb` | The same notebook on gpt-6.1-sol |
| `liab_gold.xlsx` | Reference answers, written before the model run; its guide sheet lists the answer format shown to the model |
| `liab_results_v1.xlsx` | Results of `liab_experiment_v1.ipynb` (gpt-4.1-mini) |
| `liab_results_v2.xlsx` | Results of `liab_experiment_v2.ipynb` (gpt-6.1-sol) |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

`liab_experiment_v2.ipynb` (gpt-6.1-sol). In this notebook the model answers the questions and also decides the risks. The module in `code/` runs the notebook unchanged, with its instructions, request and evidence check (`../common/model_risks.py`); risk levels follow the taxonomy. Replaying the notebook's saved model answers reproduces its results (`tests/test_model_risk_categories.py`). Each risk has one reference example, so the risk results are indicative only.

## Evaluation

`liab_results_v2.xlsx`: gpt-6.1-sol, 23 units: 23 validation-set contracts. Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

| Field | Accuracy |
|---|---|
| `warranty` | 100% (23 of 23) |
| `defect_repair` | 96% (22 of 23) |
| `liable_party` | 100% (23 of 23) |
| `compensation` | 100% (23 of 23) |
| `penalty` | 100% (23 of 23) |
| `cap` | 100% (23 of 23) |
| `exclusion` | 96% (22 of 23) |
| `penalty_value` | 100% (23 of 23) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| LIAB-R01 | Compensation explicitly waived on termination or breach, without a clear limit on its scope | 1 of 1 | 0 | 0 | 0 |
| LIAB-R02 | Damage claims must be filed within seven days or less | 1 of 1 | 0 | 0 | 0 |
| LIAB-R03 | Right to compensation lost if a claim is not filed within a set period | 1 of 1 | 0 | 0 | 0 |
