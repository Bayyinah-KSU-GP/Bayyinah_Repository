# PRE — Preamble: contract parties and basic information

Extracts the contract title, the date and city where it was concluded, the name and role of each party, and which party is the service provider.

## Files

| File | Contents |
|---|---|
| `experiments/pre_experiment_v4.2.ipynb` | Preamble extraction notebook (v4.2), kept unchanged |
| `experiments/pre_gold.xlsx` | Reference answers for nine contracts of the Saudi training subset: title, date, city, and each party's name and role (sheets «الإجابات» and «طريقة التعبئة»; the preamble is read from the whole contract text, so there is no clause-text sheet) |
| `code/spec.py` | The notebook's instructions (`SYSTEM_PROMPT`, unchanged) and the team's provider question |
| `code/checks.py` | The notebook's text checks, generated from the notebook by source segment (not retyped) |
| `code/extract.py` | Runs the extraction in the application |

## Version used in the application

The application uses the notebook's text path, with one model request per contract:

1. The model receives the contract text in reading order (preamble, then each clause with its title; the first 22,000 characters, as in the notebook). The whole text is sent, not the preamble alone, because a party's role is often explained only in the obligations later in the contract. For text taken from a PDF, the notebook's Arabic repair (`repair_arabic_text`) is applied first, as in the notebook.
2. `verify_model_fields` (notebook): a value is kept only if its quoted evidence is found in the text; otherwise it is marked `needs_review`. The blank conclusion-date rule turns an unfilled date (for example `.../.../1446`) into `خانة غير معبأة`.
3. `finalize_fields` (notebook): values and evidence are cleaned for display, with quality flags.

Not taken from the notebook: reading the file (the application already reads and splits the contract), the checks on page images (`vision_verify_fields`, `vision_verify_roles`, `vision_check_broken_party_name`) and the whole-document name audit (`audit_party_names`, up to 30 requests per contract). They were left out because they add requests and time for every contract. With the image check off, a party name with damaged characters is left for review, as the notebook does.

Two changes to the request: the reply is requested as a JSON object (`response_format`), as in the other categories, so `json-repair` is not needed; and the team's provider question is appended after the notebook's instructions.

### Provider question (added by the team, not from the notebook)

The notebook's roles are free text («العميل»، «مقدم الخدمة»، «مركز تدريب»), which is suitable for display but cannot be used by a rule. The same request therefore also asks `provider_party`: «الطرف الأول» / «الطرف الثاني» / «غير واضح», with a quote. «الطرف الأول» is the party mentioned first in the preamble, even when the contract does not number the parties (for example a contract that calls them «صاحب المشروع» and «المنفّذ»); this is also the order of the first and second party in the notebook's fields. The example in the question is generic, not taken from a development contract, so the question is not fitted to the contracts it is evaluated on. The answer is kept only if it is one of the two parties and its quote is found in the text; otherwise it is «غير واضح» for review. It is shown in the interface and used by the contract-level rules: `cross_clause/roles.py` reads an IP answer that names a party by its position, and X-2 needs to know which party is the client.

## Evaluation

`experiments/pre_gold.xlsx` holds reference answers for nine contracts of the Saudi training subset; the provider question is not part of it. The Saudi test subset is not used.

`tests/test_preamble.py` checks that the instructions and every copied function are identical to the notebook's, runs the notebook's own unit checks, and checks the provider answer handling.
