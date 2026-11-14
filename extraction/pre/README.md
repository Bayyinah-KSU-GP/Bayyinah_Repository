# PRE — Preamble: contract parties and basic information

Extracts the contract title, the date and city where it was concluded, the name and role of each party, which party is the service provider, and whether the contract makes the type of service clear (risk PRE-1).

## Files

| File | Contents |
|---|---|
| `Bayyinah_Preamble_Universal_v4_2.ipynb` | Preamble extraction notebook (v4.2), kept unchanged |
| `pre_gold.xlsx` | Reference answers for nine contract templates (unfilled versions of validation contracts): title, date, city, and each party's name and role |
| `pre_gold_validation14.xlsx` | Reference answers for the 14 filled validation contracts used by the classifier (D01–D13, T09): all fields, the provider party and the service question, with evidence and filling rules |
| `code/spec.py` | The notebook's instructions (`SYSTEM_PROMPT`, unchanged), the team's provider and service questions, and risk PRE-1 |
| `code/checks.py` | The notebook's text checks, generated from the notebook by source segment (not retyped) |
| `code/extract.py` | Runs the extraction in the application |
| `run_validation14.py` | Runs the application's extraction once on the 14 validation contracts, saves the predictions, then compares them with `pre_gold_validation14.xlsx` |
| `T09_preamble.txt` | Preamble text of contract T09 (its clauses come from `data/saudi/saudi_validation.xlsx`) |

## Version used in the application

The application uses the notebook's text path, with one model request per contract:

1. The model receives the contract text in reading order (preamble, then each clause with its title; the first 22,000 characters, as in the notebook). The whole text is sent, not the preamble alone, because a party's role is often explained only in the obligations later in the contract. For text taken from a PDF, the notebook's Arabic repair (`repair_arabic_text`) is applied first, as in the notebook.
2. `verify_model_fields` (notebook): a value is kept only if its quoted evidence is found in the text; otherwise it is marked `needs_review`. The blank conclusion-date rule turns an unfilled date (for example `.../.../1446`) into `خانة غير معبأة`.
3. `finalize_fields` (notebook): values and evidence are cleaned for display, with quality flags.

Not taken from the notebook: reading the file (the application already reads and splits the contract), the checks on page images (`vision_verify_fields`, `vision_verify_roles`, `vision_check_broken_party_name`) and the whole-document name audit (`audit_party_names`, up to 30 requests per contract). They add requests and time for every contract; they can be added later if the text path proves insufficient. With the image check off, a party name with damaged characters is left for review, as the notebook does.

Two changes to the request: the reply is requested as a JSON object (`response_format`), as in the other categories, so `json-repair` is not needed; and the team's provider and service questions are appended after the notebook's instructions.

### Provider question (added by the team, not from the notebook)

The notebook's roles are free text («العميل»، «مقدم الخدمة»، «مركز تدريب»), which is suitable for display but cannot be used by a rule. The same request therefore also asks `provider_party`: «الطرف الأول» / «الطرف الثاني» / «غير واضح», with a quote. «الطرف الأول» is the party mentioned first in the preamble, even when the contract does not number the parties (for example a contract that calls them «صاحب المشروع» and «المنفّذ»); this is also the order of the first and second party in the notebook's fields. The example in the question is generic, not taken from a development contract, so the question is not fitted to the contracts it is evaluated on. The answer is kept only if it is one of the two parties and its quote is found in the text; otherwise it is «غير واضح» for review. It is shown in the interface and is not yet used by other categories.


### Service question and PRE-1 (added by the team, not from the notebook)

The taxonomy's risk PRE-1 («لا يوضح موضوع العقد نوع الخدمة أصلًا», reviewed by the lawyer as an alert) had no question behind it. The same request now also asks `service_stated`: «نعم» / «لا», a short label of the service type, and a quote. Because the model receives the whole contract text, the answer considers the title, preamble, clauses and any annex included in the text, as the lawyer noted that the whole contract must be considered before calling the service unclear. A generic phrase such as «تقديم خدمات» alone does not count.

- «نعم» is kept only if its quote is found in the text.
- «لا» raises PRE-1 (`PRE-R01`, alert). If the contract is longer than the 22,000 characters sent to the model, «لا» is left for review instead, since the service may be stated in the part that was not read.
- Anything else is left for review and does not raise PRE-1.

PRE-1 is returned in `risks` with the standard risk format. When SCOPE-1 (scope not defined) is also found, the interface should show PRE-1 with it rather than as a separate alert.

## Evaluation

`pre_gold.xlsx` holds reference answers for nine contract templates (the unfilled versions); the provider and service questions are not part of it. `pre_gold_validation14.xlsx` holds reference answers for the 14 filled validation contracts, including the provider and service questions, written from the contract text before the system was run on them. `run_validation14.py --units <units file>` runs the evaluation once: it refuses to run again if `results_validation14/predictions.json` exists, compares title, date, city and names automatically, and leaves the free-text roles for a manual check. A full evaluation of the application's extraction against these answers has not yet been run. The locked test set is not used.

`tests/test_preamble.py` checks that the instructions and every copied function are identical to the notebook's, runs the notebook's own unit checks, and checks the provider and service answer handling, including PRE-1.
