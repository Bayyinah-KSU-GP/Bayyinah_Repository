# Extraction and risk detection

For each clause category, the system extracts the key information from the contract's clauses with generative AI and checks the category's risks. Each category was first developed and evaluated in an experiment notebook, then moved into a Python module that the application runs.

## Method

1. All clauses of a category in a contract are sent together in one generative AI request, each prefixed by its clause ID.
2. The model answers **closed-option questions**; every answer includes a **verbatim evidence quote** and the source clause ID.
3. **Risk rules are applied in code** to the answers. A risk whose quoted evidence is not found verbatim in the contract text is marked *needs review*.
4. Each notebook is evaluated against **reference answers written before the model run**, on validation-set contracts. The locked test set is not used.
5. The notebook's questions and rules are moved into the application without changes, so the application runs the prompt that was evaluated; the tests check that the two are identical.

## Categories

| Code | Category | Folder | Version used in the application |
|---|---|---|---|
| PAY | Payment | [`pay/`](pay/) | v2.2 |
| SCOPE | Scope of Work | [`scope/`](scope/) | v3 |
| TIME | Term and Delivery | [`time/`](time/) | v2.1 |
| CHG | Changes | [`chg/`](chg/) | v1 |
| END | Termination | [`end/`](end/) | v1 |
| CLIENT | Client Obligations | [`client/`](client/) | v3 |
| REL | Relationship of the Parties | [`rel/`](rel/) | v2 |
| CONF | Confidentiality | [`conf/`](conf/) | v2 |
| IP | Intellectual Property | [`ip/`](ip/) | v2 |
| LIAB | Warranties and Liability | [`liab/`](liab/) | v2, gpt-6.1-sol (the model decides the risks) |
| DISP | Dispute Resolution | [`disp/`](disp/) | v2, gpt-6.1-sol (risks moved to rules in code) |
| LAW | Governing Law and Jurisdiction | [`law/`](law/) | v1 |
| COPY | Contract Copies and Language | [`copy/`](copy/) | v3, gpt-6.1-sol (the model decides the risks) |

Each category folder contains its experiment notebooks, reference answers (`<category>_gold*.xlsx`), results (`<category>_results_<version>.xlsx`) and the module in `code/`. Each results workbook reports, for every field, its accuracy, and for every risk, the correct detections, false alarms, misses and needs-review cases. The category README lists the files and the results of the version used.

In two categories (COPY, LIAB) the notebook lets the model decide the risks; the application runs these notebooks as they were evaluated. In DISP the risks were moved to rules in code before integration. All other categories apply the risk rules in code.

## Contract parties (preamble)

[`pre/`](pre/) extracts the contract title, the date and city of conclusion, each party's name and role, and which party is the service provider. It runs once per contract on the contract text, alongside the category extraction.

## Shared code and structure

| Path | Contents |
|---|---|
| `registry.py` | Connects the classifier output to the category modules; categories run in parallel, one request each |
| `common/llm.py` | Generative AI client: strict JSON responses, retries, model from `BAYYINAH_LLM_MODEL` |
| `common/notebook_category.py` | Runs a category converted from its notebook (`code/spec.py`, `code/risks.py`) |
| `common/model_risks.py` | Runs a category whose notebook lets the model decide the risks (COPY, LIAB) |
| `common/notebook_eval.py` | Evaluation of a converted category against its reference answers |
| `common/evidence.py`, `risk_types.py`, `units.py`, `schema_utils.py` | Evidence check, risk format, input format and schema utilities |
| `common/display.py` | Display-ready fields and risks for the interface, the same layout for every category |
| `eval_all.py` | Runs the evaluation of every registered category |
| `_template/` | Experiment notebook template from which the category notebooks were prepared |
| `_python_template/` | Module structure used for integrated categories; `pay/` is the reference implementation |

## Evaluation commands

The API key is read from `app/backend/.env` (or the `OPENAI_API_KEY` environment variable).

```bash
python -m extraction.<category>.code.eval            # run the model on the reference units and evaluate
python -m extraction.<category>.code.eval --no-run   # re-evaluate the saved answers
python -m extraction.eval_all                        # every registered category
```
