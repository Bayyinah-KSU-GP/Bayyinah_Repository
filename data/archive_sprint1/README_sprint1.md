# Data (Sprint 1)

This is the data README of Sprint 1, kept with the archived files for the project history. It describes the repository at that time: the folders `taxonomy/` and `docs/` it mentions are not part of this archive, and the set called the validation set here is the Saudi training subset of the report. The current data are described in [`data/README.md`](../README.md).

## `saudi/` — Saudi contracts (validation set)

| File | Contents |
|---|---|
| `saudi_validation.xlsx` | 265 clauses from 14 contracts: clause ID, contract, Arabic text, English text, labels |
| `saudi_val_text.csv` / `saudi_val_gold.csv` | The same clauses for the classifier notebooks; text and labels are stored separately for blind evaluation |
| `saudi_folds.csv` | Contract-to-fold assignment (3 folds) for Plan B cross-validation |
| `validation_label_review.xlsx` | Label review of the validation set against the unified labeling rules |

## `training/` — LEDGAR training data

| File | Contents |
|---|---|
| `bayyinah_train_v2_split.csv` | LEDGAR-derived clauses with a group-aware 80/10/10 split (train / validation / test) |
| `bayyinah_train_v2.csv` | Version 2 without the split column |
| `bayyinah_train_v1_split.csv` | Version used to train Plan A and Plan B |
| `unified_training_data.xlsx` | Unified labeled table and the unified labeling rules |
| `ledgar_split.xlsx` | LEDGAR split details (seed 207) and checks |
| `ledgar_similarity_check.xlsx` | Similarity check between LEDGAR and the Saudi validation set |

## `taxonomy/` — legal knowledge

| File | Contents |
|---|---|
| Risk taxonomy template (v2) | Risk taxonomy prepared with a legal reviewer (LLB): clause categories, essential information, wording examples, risks, cross-clause risks and legal sources |
| `legal_knowledge_review.xlsx` | Final taxonomy used by the system, prepared for review by a lawyer: categories, information fields, 52 risks and a preamble risk, 5 cross-clause risks, legal assessment cases, evaluation data and sources |
| `unclear_wording_review.xlsx` | Team review of the unclear-wording expression list (PBI-06): expressions found in the validation contracts, the reviewed list, and proposed additions; the resulting list is `app/backend/review/vague_expressions.json` |

Bank account numbers in contract texts are masked with a placeholder.
