# COPY — Contract Copies and Language

Information extraction and risk detection for contract copies and language clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `copy_experiment_v1.ipynb` | First version, prepared from the experiment template; contains no saved results |
| `copy_experiment_v2.ipynb` | Experiment notebook on gpt-4.1-mini; the model also decides the risks |
| `copy_experiment_v3.ipynb` | The same notebook on gpt-6.1-sol |
| `copy_gold.xlsx` | Reference answers, written before the model run |
| `copy_results_v2.xlsx` | Results of `copy_experiment_v2.ipynb` (gpt-4.1-mini) |
| `copy_results_v3.xlsx` | Results of `copy_experiment_v3.ipynb` (gpt-6.1-sol) |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

`copy_experiment_v3.ipynb` (gpt-6.1-sol). In this notebook the model answers the questions and also decides the risks. The module in `code/` runs the notebook unchanged, with its instructions, request and evidence check (`../common/model_risks.py`); risk levels follow the taxonomy. Replaying the notebook's saved model answers reproduces its results (`tests/test_model_risk_categories.py`). The evaluation includes three units written by the team (C-T01 to C-T03), one per risk, so the risk results are indicative only.

## Evaluation

`copy_results_v3.xlsx`: gpt-6.1-sol, 14 units: 11 validation-set contracts and 3 units written by the team (C-T01, C-T02, C-T03; authored text, not from the test set). Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

| Field | Accuracy |
|---|---|
| `copy_count` | 100% (14 of 14) |
| `copy_distribution` | 100% (14 of 14) |
| `copy_format` | 100% (14 of 14) |
| `copy_language` | 100% (14 of 14) |
| `electronic_signature` | 100% (14 of 14) |
| `signature_requirement` | 100% (14 of 14) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| COPY-R01 | Two or more authoritative languages with no prevailing language | 1 of 1 | 0 | 0 | 0 |
| COPY-R02 | Copies with different content or obligations explicitly allowed | 1 of 1 | 0 | 0 | 0 |
| COPY-R03 | Contract copy may be amended or replaced after signing without all parties' consent | 1 of 1 | 0 | 0 | 0 |
