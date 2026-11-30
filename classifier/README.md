# Clause classifier (Legal-BERT)

The clause classifier assigns each contract clause to one or more of 13 categories
(SCOPE, PAY, TIME, CHG, END, CLIENT, REL, CONF, IP, LIAB, DISP, LAW, COPY); a clause with
no category above the threshold is labelled OTHER. It is a fine-tuned
`nlpaueb/legal-bert-base-uncased` model that reads the English translation of each clause.
The data are described in [`data/README.md`](../data/README.md) and the method in the
report (Sections 4.4.3, 4.6.1 and 5.1).

## Final model

| Setting | Value |
|---|---|
| Training data | LEDGAR train + val (1,901 clauses) + 265 Saudi training clauses, Saudi weight × 3 |
| Loss / learning rate / batch size | BCE / 5e-5 / 8 |
| Epochs | 20-epoch linear schedule, stopped after epoch 11 (selected by cross-validation) |
| Threshold | 0.5 (a tuned threshold was not adopted: it did not gain the pre-set 0.01) |
| Application model | seed 1 |

All choices were made by 3-fold contract-level cross-validation on the Saudi training subset,
before the test subsets were read (`results/final_selection.json`).

## Results

Saudi test subset (6 contracts, 101 clauses), mean of three seeds:

| Model | Micro-F1 (original labels) | Micro-F1 (corrected labels) |
|---|---|---|
| Bayyinah classifier | 0.680 | 0.713 |
| Legal-BERT trained on LEDGAR only | 0.606 | 0.646 |
| TF-IDF + linear SVM | 0.514 | 0.528 |
| Majority class | 0.227 | 0.209 |

The corrected labels fix 29 test labels that broke the unified labelling rules
(`data/bscc/test_label_corrections_log.csv`); the models were not changed.

LEDGAR test split (211 provisions, used once): micro-F1 0.937 for the classifier and 0.840 for
TF-IDF + SVM (p = 0.0001, approximate randomisation test).

## Folder contents

| Path | Contents |
|---|---|
| `notebooks/1_hyperparameter_search.ipynb` | Notebook 1 (Colab, A100): pilot, grid of 100 configurations × 3 folds, confirmation with seeds 2 and 3, LEDGAR-only baseline, and the final selection |
| `notebooks/2_final_training_and_test.ipynb` | Notebook 2 (Colab, A100): trains the final models, evaluates them once on the Saudi test subset, significance tests, and (Section 11) scoring with the corrected test labels |
| `notebooks/baselines_majority_tfidf_svm.ipynb` | Majority class and TF-IDF + linear SVM baselines on the same folds (Kaggle, CPU) |
| `scripts/ledgar_test_evaluation.py` | One-time evaluation on the LEDGAR test split, with inference time |
| `scripts/verify_model_final.py` | Checks that the application loads the final model and reproduces the saved LEDGAR test probabilities |
| `results/pilot`, `results/grid`, `results/confirm`, `results/ledgar_only` | Every cross-validation run: `spec.json` (settings), `log.json` (per-epoch log), `probabilities.npz` (held-out probabilities after each epoch), plus each stage's `analysis/` |
| `results/final_selection.json`, `results/ledgar_only_selection.json` | The configurations, epochs and thresholds fixed before the test |
| `results/final` | Test protocol, predictions, per-label and per-contract scores, significance tests, the test probabilities of every model, and `label_review/` (scores with the corrected labels) |
| `results/ledgar_test` | LEDGAR test predictions, probabilities, scores and significance |
| `results/baselines` | Baseline grid, per-label scores and probabilities |
| `archive_sprint1/` | Plan A and Plan B from Sprint 1, kept for the project history; superseded by the files above |

## How to run

1. **Notebook 1, then Notebook 2** in Google Colab with an A100 runtime. Put the four files of
   `data/bscc` used for training (`bayyinah_train_v2_split.csv`, `saudi_val_text.csv`,
   `saudi_val_gold.csv`, `saudi_folds.csv`) in `MyDrive/Bayyinah/data/`, and the Saudi test files in
   `MyDrive/Bayyinah/data/test/`. Each notebook checks the SHA-256 of its input files. Runs are saved
   on Google Drive and an interrupted session resumes where it stopped.
2. **Baselines:** upload the same four files as a Kaggle dataset and run all (no GPU).
3. **Scripts** (Command Prompt, in the backend environment of `app/backend`):

   ```
   pip install scikit-learn nltk pandas numpy
   python classifier/scripts/ledgar_test_evaluation.py --model "C:\path\to\model_final" --data data\bscc
   python classifier/scripts/verify_model_final.py "C:\path\to\model_final"
   ```

## Model weights

The weights (about 440 MB) are larger than GitHub's file limit, so they are not in the repository.
The team keeps the final model folder (`model_final`) and can provide it on request.

The application reads the folder given in `BAYYINAH_MODEL_DIR` (see `app/backend/README.md`).
It contains `config.json` (with the category order), `model.safetensors`, the tokenizer files,
`run_info.json` and `model_card.json` (training settings and the SHA-256 of the training data).

## Use of generative AI

As stated in the report's Generative AI Use Disclosure, Claude (Claude Opus 5.5) wrote the code of
`notebooks/1_hyperparameter_search.ipynb`, `notebooks/2_final_training_and_test.ipynb`,
`notebooks/baselines_majority_tfidf_svm.ipynb`, `scripts/ledgar_test_evaluation.py`,
`scripts/verify_model_final.py` and `data/bscc/dataset_statistics.py`. Claude only wrote the code:
the team specified everything it implements, including the structure of each notebook and script,
the settings and every design decision, and the team reviewed, ran and checked the code.
