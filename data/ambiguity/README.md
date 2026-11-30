# Ambiguity data

Data used to train and evaluate the ambiguity model (`ambiguity/`). The Saudi units come from the
same 20 Saudi service contracts as BSCC (`../bscc/`), split at contract level into 14 training and
6 test contracts. The data are described in report Section 4.4.3.

| File | Rows | Columns | Contents |
|---|---|---|---|
| `dev_clauses.csv` | 265 | clause_id, contract_id, text_ar, text_en, category, split | Saudi training subset (14 contracts): Arabic text and its English translation |
| `human_labels_validation.csv` | 265 | clause_id, gold_label, gold_types, gold_spans | Saudi training subset: AMBIGUOUS or CLEAR, the types of each ambiguous unit, and the ambiguous spans in the Arabic text |
| `lexicon_baseline.csv` | 265 | clause_id, contract_id, text_ar, text_en, category, split, lex_spans, lex_pred, lex_types | Lexicon predictions for the Saudi training subset |
| `extra_training.csv` | 989 | text, label, contract | Ambiguity-Detection-CUAD (Singhal et al.) after removing duplicate sentences (1,000 before) |
| `LOCKED_TEST_v2.csv` | 101 | clause_id, contract_id, text_ar, text_en, category, text_en_old | Saudi test subset (6 contracts): Arabic text, corrected English translation (`text_en`) and the original Azure AI Translator output (`text_en_old`) |
| `gold_locked_test.csv` | 101 | clause_id, gold_label, gold_types | Saudi test subset (6 contracts): adjudicated labels |

Notes:

- Types are separated by `|` (for example `INC|TEMP`). A clause identifier joins the contract and
  the clause position: `D10-012` is clause 12 of contract D10.
- The training subset was labelled by a contract lawyer using a written guideline; no unit was
  labelled REF. The test subset was labelled independently by two lawyers and disagreements were
  resolved by adjudication (Cohen's kappa before adjudication 0.54).
- The English text is the Azure AI Translator translation of the Arabic text; in the test subset, `text_en` is the reviewed translation and `text_en_old` the original Azure output. Personal details were
  replaced with fictional ones before any processing. The data are for research within this project only.
- The lexicon used by `lexicon_baseline.csv` is `app/backend/lexicon_original.txt`.
- The Ambiguity-Detection-CUAD sentences were released by Singhal et al. without a stated license;
  they are drawn from CUAD (Hendrycks et al., 2021), available under the CC BY 4.0 license.
- The data files are stored byte-for-byte (`.gitattributes`).

SHA-256:

| File | SHA-256 |
|---|---|
| `dev_clauses.csv` | `82940b377ea47eba45acb27aa8ff625018b626d2a681ab7dccc987273e5e9021` |
| `human_labels_validation.csv` | `7d6305d36215202f8ee1d7ba9b2639683e6d0b09a1bde83fdacbfdba41e8a261` |
| `lexicon_baseline.csv` | `85fd267fbdf37c02e80b65c8f6626b55c6f9260447bd311e427e86b0f5b6404f` |
| `extra_training.csv` | `49b069907710a77ff51234c2123453f89ee0915f87c184e79032dce5a0a85af8` |
| `gold_locked_test.csv` | `1abd182d58a2d913d6722a3cf0518b28967db2b6487abd2965a4ca9ae4a533b6` |
| `LOCKED_TEST_v2.csv` | `94488092c7543d0ad1f97b1a1cfbab1bac8714cf68fee0e923c3a267331b01fc` |
