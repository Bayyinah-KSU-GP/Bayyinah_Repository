# Ambiguity model (Legal-BERT)

The ambiguity model decides whether a contract clause is ambiguous, meaning it can reasonably be
interpreted in more than one way (Black's Law Dictionary), and, if it is, which type of ambiguity it
contains. It consists of fine-tuned `nlpaueb/legal-bert-base-uncased` models that read the English
translation of each clause (Azure AI Translator). In the application (`app/backend/ambiguity.py`) its decision is combined
with the Arabic lexicon (`app/backend/lexicon_original.txt`): a clause is flagged when the model or
the lexicon flags it (Hybrid).

## Ambiguity types

| Type | Meaning |
|---|---|
| TEMP | Unspecified time |
| DISC | Left to one party's discretion |
| STD | Undefined standard |
| INC | Missing necessary detail (open scope, deferred agreement, unspecified amount or party) |
| REF | Unclear reference |

## Data

| Data set | Size | Ambiguous / clear | Use |
|---|---|---|---|
| Saudi training subset (14 contracts) | 265 units | 37 / 228 (14%) | Training; hyperparameter tuning and threshold selection by five-fold contract-grouped cross-validation |
| Saudi test subset (6 contracts) | 101 units | 16 / 85 (16%) | Final evaluation only, used once |
| Ambiguity-Detection-CUAD (Singhal et al.) | 989 sentences (1,000 before deduplication) | 519 / 470 (52%) | Initial training of the detection model |

The Saudi training subset was labelled by a contract lawyer using a written guideline; no unit was
labelled REF. The test subset was labelled independently by two lawyers and disagreements were
resolved by adjudication (Cohen's kappa before adjudication 0.54). The data are described in report
Section 4.4.3 and the method in Section 4.6.1.

## Final model

| Setting | Value |
|---|---|
| Backbone | `nlpaueb/legal-bert-base-uncased` |
| Stage 1: initial training | 989 CUAD sentences; 2 epochs; standard cross-entropy |
| Stage 2: Saudi fine-tuning | Saudi training units together with the CUAD data; 5 epochs; class-weighted cross-entropy |
| Detection ensemble | Seeds 2026, 7 and 42; probabilities averaged |
| Detection threshold | 0.45, the value with the highest F1 on the averaged out-of-fold probabilities in cross-validation |
| Type model | Ambiguous training units that have a type, excluding a 20% contract-level holdout; up to 8 epochs, keeping the epoch with the best holdout micro-F1; BCEWithLogitsLoss with per-type pos_weight; seed 2026 |
| Learning rate / batch size / max length | 1e-5 / 8 / 256 tokens |
| Optimizer | AdamW; weight decay 0.01; linear schedule with 10% warm-up; gradient clipping 1.0; fp16 |
| Decision rule (Hybrid) | AMBIGUOUS if the ensemble probability is at least 0.45 or the Arabic lexicon matches an ambiguous expression |
| Type rule | The type of the matched lexicon expression; otherwise the most probable of TEMP, DISC, STD and INC (REF is not predicted) |

The test contracts were not used for training, hyperparameter tuning or threshold selection.

### Type rule

The type rule was chosen on the out-of-fold type predictions of the 37 ambiguous training units
(`results/type_cv_predictions.csv`):

| Rule | Micro-F1 | Macro-F1 | Exact match |
|---|---|---|---|
| Always STD (most frequent type) | 0.600 | 0.197 | 20/37 |
| Every type with probability ≥ 0.5 | 0.686 | 0.667 | 16/37 |
| Most probable type (top-1) | 0.700 | 0.710 | 22/37 |
| **Lexicon type, otherwise top-1 (final)** | 0.765 | 0.788 | 25/37 |

### Hyperparameter search

The learning rate, number of epochs and batch size of Stage 2 were searched one at a time with
five-fold contract-level cross-validation on the Saudi training contracts (Stage 1 on the CUAD
sentences, seed 2026), keeping the best F1 of each step (`results/hyperparameter_search.csv`):

| Step | Values tried (fixed settings) | Cross-validation F1 | Selected |
|---|---|---|---|
| Learning rate | 1e-5, 2e-5, 3e-5, 5e-5 (5 epochs, batch 16) | 0.824, 0.778, 0.778, 0.800 | 1e-5 |
| Epochs | 3, 5, 8 (learning rate 1e-5, batch 16) | 0.596, 0.824, 0.765 | 5 |
| Batch size | 8, 16, 32 (learning rate 1e-5, 5 epochs) | 0.882, 0.824, 0.718 | 8 |

## Results

Saudi test subset (6 contracts, 101 units, 16 AMBIGUOUS), AMBIGUOUS class:

| Method | Precision | Recall | F1 [95% CI] | F2 | Macro-F1 | Accuracy | PR-AUC |
|---|---|---|---|---|---|---|---|
| Majority (all CLEAR) | 0.00 | 0.00 | 0.00 | 0.00 | 0.46 | 0.84 | — |
| Lexicon only | 0.57 | 0.25 | 0.35 [0.12–0.52] | 0.28 | 0.63 | 0.85 | — |
| Legal-BERT only | 0.78 | 0.44 | 0.56 [0.41–0.74] | 0.48 | 0.75 | 0.89 | 0.68 |
| **Hybrid (final)** | 0.62 | 0.50 | 0.55 [0.40–0.71] | 0.52 | 0.74 | 0.87 | — |

With the original Azure AI Translator output instead of the corrected translation, the detection
results are identical (`results/locked_test/detection_results.csv`). Legal-BERT alone reached a ROC-AUC of 0.91 on the test subset (0.88 in cross-validation). The Hybrid
rule was selected before the test because it had the highest recall and F1 in cross-validation:

| Method (cross-validation, 265 units) | Precision | Recall | F1 |
|---|---|---|---|
| Lexicon only | 0.92 | 0.32 | 0.48 |
| Legal-BERT only | 0.60 | 0.73 | 0.66 |
| Hybrid | 0.62 | 0.78 | 0.69 |

Confusion matrices of the Hybrid model:

| Evaluation | TP | FP | FN | TN | F1 |
|---|---|---|---|---|---|
| Test subset (101 units) | 8 | 5 | 8 | 80 | 0.55 |
| Cross-validation (265 units) | 29 | 18 | 8 | 210 | 0.69 |

Ambiguity types were evaluated on the 16 ambiguous test units (4 typed by the lexicon, 12 by the type
model): micro-F1 0.65, macro-F1 0.50 and an exact match on 9 of 16 units, compared with 0.52, 0.20
and 6 of 16 for always predicting STD, the most frequent type.

## Folder contents

| Path | Contents |
|---|---|
| `notebooks/1_training_and_cross_validation.ipynb` | Notebook 1 (Colab, GPU): data, Stage 1 and Stage 2 training, contract-level cross-validation and threshold selection, final detection models, type model, cross-validation comparison with the lexicon, and the application folder |
| `notebooks/2_locked_test_evaluation.ipynb` | Notebook 2 (Colab, CPU): one-time evaluation on the locked Saudi test subset, with the corrected and the original Azure translations |
| `scripts/verify_ambiguity_model.py` | Checks that the application loads the model folder and reproduces the probabilities of Notebook 1 |
| `results/hyperparameter_search.csv` | Every configuration of the hyperparameter search and its cross-validation F1 |
| `results/oof_predictions.csv` | Out-of-fold predictions of the 265 Saudi training units: ensemble probability (`p_amb`), segment-level probability (`p_seg`), lexicon prediction (`lex_pred`), gold label (`y`), and the labels of each method: Legal-BERT (`m`), lexicon (`l`), Hybrid (`h`), segment-level (`s`) and segment-level Hybrid (`hs`) |
| `results/type_cv_predictions.csv` | Out-of-fold type predictions of the 37 ambiguous training units: gold types, model types at 0.5, lexicon types and the probability of each type |
| `results/detection_thresholds.json` | Threshold selected for each seed (2026: 0.55, 7: 0.10, 42: 0.75), the ensemble threshold used by the application (0.45) and the segment-level threshold (0.75) |
| `results/locked_test/detection_results.csv` | Test detection results of every method, with the corrected and the original Azure translations |
| `results/locked_test/locked_test_predictions.csv` | Test predictions of every unit: probabilities and labels of Legal-BERT and the Hybrid with both translations, and the lexicon match |

## How to run

1. **Notebook 1, then Notebook 2** in Google Colab. Put the input files (in `data/ambiguity/`,
   except where noted) in `MyDrive/Bayyinah/data/ambiguity/`:

   | File | Notebook | Contents |
   |---|---|---|
   | `dev_clauses.csv` | 1 | Saudi training units (`clause_id`, `contract_id`, `text_en`, `split`) |
   | `human_labels_validation.csv` | 1 | Their labels (`clause_id`, `gold_label`, `gold_types`, `gold_spans`) |
   | `extra_training.csv` | 1 | Ambiguity-Detection-CUAD sentences (`text`, `label`) |
   | `lexicon_baseline.csv` | 1 (optional) | Lexicon predictions of the training units (`clause_id`, `lex_pred`) |
   | `LOCKED_TEST_v2.csv` | 2 | Test units (`clause_id`, `contract_id`, `text_ar`, `text_en`, `text_en_old`) |
   | `gold_locked_test.csv` | 2 | Adjudicated test labels (`clause_id`, `gold_label`, `gold_types`) |
   | `lexicon_original.txt` | 2 | Copy of `app/backend/lexicon_original.txt` (not in `data/ambiguity/`) |

   Notebook 1 records the SHA-256 of its input files in `model_card.json`. Each finished seed is
   saved on Google Drive, and an interrupted session resumes where it stopped. The application
   folder is written to `MyDrive/Bayyinah/ambiguity_model/` and the evaluation files to
   `MyDrive/Bayyinah/runs/ambiguity/`, which is copied to `results/`. Notebook 2 is run once, after
   all settings are fixed.
2. **Verification** (Command Prompt, in the backend environment of `app/backend`):

   ```
   python ambiguity/scripts/verify_ambiguity_model.py "C:\path\to\ambiguity_model"
   ```

## Model weights

The weights (four Legal-BERT models, about 1.7 GB) are larger than GitHub's file limit, so they are
not in the repository. The team keeps the model folder (`ambiguity_model`) and can provide it on request.

The application reads the folder given in `BAYYINAH_AMBIGUITY_DIR` (see `app/backend/README.md`).
It contains `detection_seed2026/`, `detection_seed7/`, `detection_seed42/` (the first also holds the
tokenizer), `type_model/`, `detection_thresholds.json`, `model_card.json` (training settings and the
SHA-256 of the training data) and `final_probabilities.csv` (used by the verification script).
