# DISP — Dispute Resolution

Information extraction and risk detection for dispute resolution clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `disp_experiment_v1.ipynb` | Experiment notebook on gpt-4.1-mini; the model also decides the risks |
| `disp_experiment_v2.ipynb` | The same notebook on gpt-6.1-sol, with DISP-R01 refined |
| `disp_gold.xlsx` | Reference answers, written before the model run |
| `disp_results_v1.xlsx` | Results of `disp_experiment_v1.ipynb` (gpt-4.1-mini) |
| `disp_results_v2.xlsx` | Results of `disp_experiment_v2.ipynb` (gpt-6.1-sol) |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

`disp_experiment_v2.ipynb` (gpt-6.1-sol, DISP-R01 refined). In the notebook the model also decided the three risks; in the application the risks are rules in code (`code/risks.py`): the same conditions the notebook used to build the reference risks from the reference answers. The questions and instructions are the notebook's, without the risk lines (`tests/test_disp.py` checks this).

Replaying the notebook's saved model answers through the rules gives the notebook's results, and the rules agree with the model's own risk decisions on all 36 checks. Because the instructions changed, the evaluation was run again with the module (`python -m extraction.disp.code.eval`, gpt-6.1-sol): fields 71 of 72 correct (`amicable_deadline` 11 of 12), and every reference risk found with no false alarm and nothing to review (DISP-R01 2, DISP-R02 2, DISP-R03 4). Saved answers: `code/gold/results_gpt-6.1-sol_disp-v1.1-rules.json`.

## Evaluation

`disp_results_v2.xlsx`: gpt-6.1-sol, 12 units from the Saudi training subset. Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

| Field | Accuracy |
|---|---|
| `dispute_forum` | 100% (12 of 12) |
| `amicable_resolution` | 100% (12 of 12) |
| `amicable_deadline` | 92% (11 of 12) |
| `court_city` | 100% (12 of 12) |
| `arbitration_institution` | 100% (12 of 12) |
| `forum_selection` | 100% (12 of 12) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| DISP-R01 | No binding forum after amicable settlement fails | 2 of 2 | 0 | 0 | 1 |
| DISP-R02 | Arbitration without an arbitration institution or tribunal formation mechanism | 2 of 2 | 0 | 0 | 0 |
| DISP-R03 | Choice between courts and arbitration left unresolved | 4 of 4 | 0 | 0 | 0 |
