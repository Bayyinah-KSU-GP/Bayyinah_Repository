# COPY — Contract Copies

Information extraction and risk detection for contract copies clauses (copies, languages and the prevailing text). Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `experiments/copy_experiment_v1.ipynb` | First version, prepared from the experiment template |
| `experiments/copy_experiment_v2.ipynb` | Experiment notebook on gpt-4.1-mini; the model also decides the risks |
| `experiments/copy_experiment_v3.ipynb` | The same notebook on gpt-6.1-sol |
| `experiments/copy_gold.xlsx` | Reference answers, written before the model run |
| `experiments/copy_results_v2.xlsx` | Results of `experiments/copy_experiment_v2.ipynb` (gpt-4.1-mini) |
| `experiments/copy_results_v3.xlsx` | Results of `experiments/copy_experiment_v3.ipynb` (gpt-6.1-sol) |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

v5. In `experiments/copy_experiment_v3.ipynb` the model also decided the risks; here the model answers closed questions only, with a quote and the clause for each answer, and `code/risks.py` decides the risks with the legal review's conditions. The questions: six questions of the notebook (number, distribution, form and language of the copies, electronic signature, signature) and six «نعم / لا» questions for the risks: two or more authoritative languages / a prevailing language; copies that may differ / copies that must match; a copy that may be changed after signature / the consent of all parties. The request runs through `../common/notebook_category.py`.

The reference answers in `code/gold/copy_gold.json` include the expected risks. `tests/test_categories.py` checks that the rules reproduce them and that the request works end to end. Its results are below.

## Evaluation

### v5 (application)

`code/gold/results_gpt-6.1-sol_copy-v5.json`: gpt-6.1-sol, the same 14 units and reference answers as the notebook evaluation below; `python -m extraction.copy.code.eval --no-run` reproduces these numbers from the saved answers. Every quote was found verbatim in its clause (46 of 46).

| Field | Accuracy |
|---|---|
| `copy_count` | 100% (14 of 14) |
| `copy_distribution` | 100% (14 of 14) |
| `copy_format` | 100% (14 of 14) |
| `copy_language` | 100% (14 of 14) |
| `electronic_signature` | 100% (14 of 14) |
| `signature_requirement` | 93% (13 of 14) |
| `approved_multiple_languages` | 100% (14 of 14) |
| `language_priority_specified` | 100% (14 of 14) |
| `different_copies_allowed` | 100% (14 of 14) |
| `copies_must_match` | 100% (14 of 14) |
| `post_signature_change_allowed` | 100% (14 of 14) |
| `all_parties_approval_required` | 100% (14 of 14) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| COPY-R01 | Two or more authoritative languages with no prevailing language | 1 of 1 | 0 | 0 | 0 |
| COPY-R02 | Copies with different content or obligations explicitly allowed | 1 of 1 | 0 | 0 | 0 |
| COPY-R03 | Contract copy may be amended or replaced after signing without all parties' consent | 1 of 1 | 0 | 0 | 0 |

The one field error does not affect a risk: in D01 the model read «بيد كل طرف نسخة أصلية موقعة» as a requirement that both parties sign («نعم»), where the reference answer is «غير مذكور».

### Experiment notebook v3 (the model decided the risks)

`experiments/copy_results_v3.xlsx`: gpt-6.1-sol, 14 units: 11 from the Saudi training subset and 3 written by the team (C-T01, C-T02, C-T03; authored text, not from the Saudi test subset). Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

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
