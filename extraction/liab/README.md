# LIAB — Warranties and Liability

Information extraction and risk detection for warranties and liability clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `experiments/liab_experiment_v1.ipynb` | Experiment notebook on gpt-4.1-mini; the model also decides the risks |
| `experiments/liab_experiment_v2.ipynb` | The same notebook on gpt-6.1-sol |
| `experiments/liab_gold.xlsx` | Reference answers, written before the model run; its guide sheet lists the answer format shown to the model |
| `experiments/liab_results_v1.xlsx` | Results of `experiments/liab_experiment_v1.ipynb` (gpt-4.1-mini) |
| `experiments/liab_results_v2.xlsx` | Results of `experiments/liab_experiment_v2.ipynb` (gpt-6.1-sol) |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

v4.1. In `experiments/liab_experiment_v2.ipynb` the model also decided the risks; here the model answers closed questions only, with a quote and the clause for each answer, and `code/risks.py` decides the risks with the legal review's conditions. The questions: eight questions of the notebook (warranty, defect repair, liable party, compensation, penalty, cap, exclusion, penalty value) with the notebook's notes on each of them (for example, correcting a breach of the contract is not repairing a defect in the work, and customs or government fines are not a contractual penalty), and four questions for the risks: a waiver of compensation on termination or breach / whether it is clearly limited; the claim period in days; the loss of the right after the period. The request runs through `../common/notebook_category.py`.

The reference answers in `code/gold/liab_gold.json` include the expected risks. `tests/test_categories.py` checks that the rules reproduce them and that the request works end to end. Its results are below.

## Evaluation

### v4.1 (application)

`code/gold/results_gpt-6.1-sol_liab-v4.1.json`: gpt-6.1-sol, the same 23 units and reference answers as the notebook evaluation below; `python -m extraction.liab.code.eval --no-run` reproduces these numbers from the saved answers. Every quote was found verbatim in its clause (45 of 45).

| Field | Accuracy |
|---|---|
| `warranty` | 100% (23 of 23) |
| `defect_repair` | 96% (22 of 23) |
| `liable_party` | 100% (23 of 23) |
| `compensation` | 100% (23 of 23) |
| `penalty` | 100% (23 of 23) |
| `cap` | 100% (23 of 23) |
| `exclusion` | 100% (23 of 23) |
| `compensation_waiver_on_termination_or_breach` | 96% (22 of 23) |
| `waiver_scope_clearly_limited` | 96% (22 of 23) |
| `damage_claim_deadline_days` | 100% (23 of 23) |
| `compensation_right_forfeited_on_late_claim` | 100% (23 of 23) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| LIAB-R01 | Compensation explicitly waived on termination or breach, without a clear limit on its scope | 1 of 1 | 0 | 0 | 0 |
| LIAB-R02 | Damage claims must be filed within seven days or less | 1 of 1 | 0 | 0 | 0 |
| LIAB-R03 | Right to compensation lost if a claim is not filed within a set period | 1 of 1 | 0 | 0 | 0 |

The remaining field errors do not change a risk: in D05-003 the model read the project phase «الاختبار وإصلاح الأخطاء» as an obligation to repair defects, and in D10-041 it read the loss of an unclaimed compensation after 30 days as a waiver limited to that case; LIAB-R03 was detected there, as expected.

### Experiment notebook v2 (the model decided the risks)

`experiments/liab_results_v2.xlsx`: gpt-6.1-sol, 23 units: 23 validation-set contracts. Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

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
