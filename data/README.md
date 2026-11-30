# Data

| Folder | Contents |
|---|---|
| `bscc/` | **Bayyinah Service Contract Clauses (BSCC)**, the dataset used to train and evaluate the clause classifier |
| `ambiguity/` | Data of the ambiguity model: Saudi units labelled for ambiguity and the Ambiguity-Detection-CUAD sentences (see `ambiguity/README.md`) |
| `saudi/` | `saudi_validation.xlsx`: the clauses of the Saudi training subset (Arabic text, English text, labels), used by the extraction experiments in `extraction/` |
| `archive_sprint1/` | Data files of Sprint 1, kept for the project history; superseded by `bscc/` |

The final legal knowledge reviewed by the lawyer is described in report Appendix C; the reviewed file is not stored here because it contains the reviewer's name.

## BSCC

BSCC combines English contract clauses from LEDGAR with clauses from 20 Saudi service contracts,
all labelled with the same 13 categories (or OTHER). It is described in report Section 4.4.3;
the category definitions and the 36 labelling rules are in
`Bayyinah_Category_Definitions_and_Labelling_Rules.xlsx` (report Appendix E).

| File | Rows | Columns | Contents |
|---|---|---|---|
| `bayyinah_train_v2_split.csv` | 2,112 | id, text, labels, group, split | LEDGAR part: train 1,690, val 211, test 211, split by similarity group |
| `saudi_val_text.csv` | 265 | id, contract, text_en | Saudi training subset (14 contracts): clause text |
| `saudi_val_gold.csv` | 265 | id, labels | Saudi training subset: labels |
| `saudi_folds.csv` | 14 | contract, fold, clauses | Contract-level assignment of the Saudi training subset to the three cross-validation folds |
| `saudi_test_text.csv` | 101 | id, contract, text_en | Saudi test subset (6 contracts): clause text |
| `saudi_test_gold.csv` | 101 | id, labels | Saudi test subset: original labels |
| `saudi_test_gold_corrected.csv` | 101 | id, labels | Saudi test subset: labels after the review against the labelling rules |
| `test_label_corrections_log.csv` | 29 | id, before, after, reason | Each corrected test label and the rule behind it |
| `dataset_statistics.py` / `.xlsx` | | | Computes every dataset figure in the report, with the SHA-256 of each file |

Notes:

- Several labels are separated by semicolons (for example `PAY;END`). A clause identifier joins the
  contract and the clause position: `D06-018` is clause 18 of contract D06.
- The file names keep `val` from an earlier naming; in the report this set is the **Saudi training subset**.
- The text and label files are separate so that the models read only the clause text.
- The Saudi clauses are the Azure AI Translator English text of the Arabic clauses. Personal details
  were replaced with fictional ones before any processing. The original contract documents are not in
  this repository; the Arabic clause text, with the same replacements, is in `saudi/saudi_validation.xlsx`
  and `ambiguity/`. The data are for research within this project only.
- The data files are stored byte-for-byte (`bscc/.gitattributes`), so their SHA-256 matches the
  hashes recorded by the notebooks and in the model card.
- The LEDGAR clauses come from LEDGAR (Tuggener et al., 2020), available under the MIT License.
