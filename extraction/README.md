# Extraction and risk detection

For each clause category, the system extracts the key information from the contract's clauses with generative AI and checks the category's risks. Each category was first developed and evaluated in an experiment notebook, then moved into a Python module that the application runs. After the categories, the contract-level rules check the risks that come from the relation between clauses of different categories.

## Method

1. All clauses of a category in a contract are sent together in one generative AI request, each prefixed by its clause ID.
2. The model answers **closed-option questions**; every answer includes a **verbatim evidence quote** and the source clause ID.
3. **Risk rules are applied in code** to the answers; the model never decides whether a risk exists. A risk whose quoted evidence is not found verbatim in the contract text is marked *needs review*.
4. Each notebook is evaluated against **reference answers written before the model run**, on contracts of the Saudi training subset. The Saudi test subset is not used.
5. The notebook's questions and rules are moved into the application without changes, so the application runs the prompt that was evaluated; the tests check that the two are identical. A note revised after the evaluation is listed in `tests/test_categories.py` (`PROMPT_REVISIONS`) and raises the prompt version.
6. In the COPY, LIAB and DISP notebooks the model also decided the risks. Their questions were kept, closed questions were added for what each risk needs, and the rules moved into `code/risks.py` like every other category; these versions are evaluated with `code/eval.py` on the same reference answers.

## Categories

| Code | Category | Folder | Version used in the application |
|---|---|---|---|
| PAY | Payment | [`pay/`](pay/) | v2.3 |
| SCOPE | Scope of Work | [`scope/`](scope/) | v3.1 |
| TIME | Duration and Delivery | [`time/`](time/) | v2.2 |
| CHG | Changes | [`chg/`](chg/) | v1 |
| END | Termination | [`end/`](end/) | v1 |
| CLIENT | Client Obligations | [`client/`](client/) | v3 |
| REL | Relationship of the Parties | [`rel/`](rel/) | v2 |
| CONF | Confidentiality | [`conf/`](conf/) | v2 |
| IP | Intellectual Property | [`ip/`](ip/) | v2 |
| LIAB | Warranty and Liability | [`liab/`](liab/) | v4.1 |
| DISP | Dispute Resolution | [`disp/`](disp/) | v2 |
| LAW | Governing Law and Jurisdiction | [`law/`](law/) | v1 |
| COPY | Contract Copies | [`copy/`](copy/) | v5 |

Every category folder has the same layout:

```
<category>/
├── README.md                                 files, version used, evaluation results
├── experiments/
│   ├── <category>_experiment_v<N>.ipynb      experiment notebooks
│   ├── <category>_gold.xlsx                  reference answers, written before the model run
│   └── <category>_results_v<N>.xlsx          results of each evaluated version
└── code/
    ├── spec.py                               questions and request
    ├── risks.py                              risk rules
    ├── extract.py                            the unified extract(contract) interface
    ├── eval.py                               evaluation
    └── gold/                                 reference answers and inputs in JSON, saved model answers
```

PAY also has `schema.py`, `postprocess.py` and the generated `prompt.md` in `code/`. Each results workbook reports, for every field, its accuracy, and for every risk, the correct detections, false alarms, misses and needs-review cases.

Every reference-answer workbook (`<category>_gold.xlsx`) has the same sheets: «الإجابات» (one row per unit: source, the answer to each question, expected risks, notes), «طريقة التعبئة» (the questions, their type, options and notes) and «النصوص» (the clause texts of each unit). PAY also has «القوائم», one row per installment, because its installments are scored. The JSON files in `code/gold/` hold the same answers for the evaluation scripts.

## Cross-clause risks

[`cross_clause/`](cross_clause/) runs once per contract on the answers the categories already extracted (no extra request):

- `roles.py` — answers that name a party by its position («الطرف الأول», «الطرف الثاني») are read with the roles from the preamble: when the IP clause gives ownership to the party that is not the service provider, the owner is the client, and the IP risks are applied again.
- `risks.py` — the five cross-clause risks approved in the legal review (X-1 to X-5). Each found risk is shown on the card of its category with the quotes of the answers that made it fire.
- `resolve.py` — absence risks that another category answers: a category sees only its own clauses, so when another category's answer states the missing information (with a quote found in the contract), the risk is withdrawn and the answer that settles it is recorded.

See [`cross_clause/README.md`](cross_clause/README.md) for the conditions.

## Contract parties (preamble)

[`pre/`](pre/) extracts the contract title, the date and city of conclusion, each party's name and role, which party is the service provider, and whether the contract makes the type of service clear (PRE-1). It runs once per contract on the contract text, alongside the category extraction. The service provider it identifies is used by the IP owner (`cross_clause/roles.py`) and by X-2.

## Shared code and structure

| Path | Contents |
|---|---|
| `registry.py` | Connects the classifier output to the category modules; categories run in parallel, one request each |
| `common/llm.py` | Generative AI client: strict JSON responses, retries, model from `BAYYINAH_LLM_MODEL` |
| `common/notebook_category.py` | Runs a category from its `code/spec.py` and `code/risks.py` |
| `common/notebook_eval.py` | Evaluation of these categories against their reference answers |
| `common/evidence.py`, `risk_types.py`, `units.py`, `schema_utils.py` | Evidence check, risk format, input format and schema utilities |
| `common/display.py` | Display-ready fields and risks for the interface, the same layout for every category |
| `cross_clause/` | Party roles from the preamble, cross-clause risks, and absence risks settled by another category  |
| `eval_all.py` | Runs the evaluation of every registered category |
| `_template/` | Experiment notebook template from which the category notebooks were prepared |

## Evaluation commands

The API key is read from `app/backend/.env` (or the `OPENAI_API_KEY` environment variable).

```bash
python -m extraction.<category>.code.eval            # run the model on the reference units and evaluate
python -m extraction.<category>.code.eval --no-run   # re-evaluate the saved answers
python -m extraction.eval_all                        # every registered category
```
