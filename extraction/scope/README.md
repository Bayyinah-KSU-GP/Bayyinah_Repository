# SCOPE — Scope of Work

Information extraction and risk detection for scope of work clauses. Method: [`extraction/README.md`](../README.md).

## Files

| File | Contents |
|---|---|
| `experiments/scope_experiment_v1.ipynb` | Experiment notebook, version v3 (gpt-6.1-sol) |
| `experiments/scope_gold.xlsx` | Reference answers, written before the model run |
| `experiments/scope_results_v1.xlsx` | Results of prompt version v3 (as recorded in its settings sheet) |
| `code/` | Module used by the application, evaluation script (`eval.py`) and reference answers in JSON (`gold/`) |

## Version used in the application

v3.1: `experiments/scope_experiment_v1.ipynb` (v3) with one revised note. The module in `code/` keeps the notebook's question cell (`spec.py`) and risk-rule cell (`risks.py`) and runs them through `../common/notebook_category.py`. After reviewing the outputs on three contracts, the note on `quality` was revised so that regulatory duties (disclosure rules, safety instructions, attendance) are not read as a quality standard. `tests/test_categories.py` checks that the schema is identical to the notebook's, that the system prompt differs only in that note, and that the rules applied to the reference answers reproduce the expected risks. The results of v3.1 are below, followed by those of v3.

## Evaluation

### v3.1 (application)

`code/gold/results_gpt-6.1-sol_scope-v3.1.json`: gpt-6.1-sol, the same 13 units and reference answers as v3; `python -m extraction.scope.code.eval --no-run` reproduces these numbers from the saved answers. Every quote was found verbatim in its clause (45 of 45).

| Field | Accuracy |
|---|---|
| `named_items` | 92% (12 of 13) |
| `has_count` | 100% (13 of 13) |
| `exclusions` | 100% (13 of 13) |
| `location` | 100% (13 of 13) |
| `acceptance` | 100% (13 of 13) |
| `annex_ref` | 100% (13 of 13) |
| `open_ended` | 100% (13 of 13) |
| `quality` | 85% (11 of 13) |

| Risk | Description | Detected | False alarms | Missed | Needs review |
|---|---|---|---|---|---|
| SCOPE-R01 | Open-ended, undefined scope of work | 6 of 6 | 0 | 0 | 0 |
| SCOPE-R02 | No definition of completion or acceptance | 10 of 10 | 0 | 0 | 0 |
| SCOPE-R03 | No exclusions clause | 6 of 6 | 0 | 0 | 0 |
| SCOPE-R04 | Scope refers to an annex (check that it is attached and detailed) | 4 of 4 | 0 | 0 | 0 |
| SCOPE-R05 | Open wording that allows the scope to expand | 2 of 2 | 0 | 0 | 0 |
| SCOPE-R06 | Acceptance left to the client's satisfaction or discretion | no example | 0 | 0 | 0 |

Every risk is as in v3. `quality`, the answer whose note was revised, feeds no risk; its two errors are borderline wording: in D11 «بصيغ مناسبة للنشر الرقمي» was read as a general quality statement (reference: «غير مذكور»), and in D13 «حسب المعايير التي تحددها الهيئة» as a specific standard (reference: «بعبارة عامة»). `named_items` in D04 counted one service where the reference answer counts two, as in v3.

### Experiment notebook v3

`experiments/scope_results_v1.xlsx`: gpt-6.1-sol, 13 units from the Saudi training subset. Reference answers were written before the model run. The questions and rules were developed on the same contracts, so the results show feasibility rather than performance on unseen contracts.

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
