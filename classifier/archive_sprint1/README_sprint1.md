# Classification — Legal-BERT (Sprint 1)

> README of Sprint 1, kept with the archived files for the project history. The Saudi validation set it mentions is the Saudi training subset of the report. The final model is described in [`classifier/README.md`](../README.md).

`nlpaueb/legal-bert-base-uncased`, multi-label classification (a clause can take more than one category) over 13 categories; OTHER = no category.

## Final model

Plan B, Saudi clauses oversampled ×3, decision threshold 0.50 (decision 28).

| Evaluation | Micro-F1 | Macro-F1 | Exact match |
|---|---|---|---|
| Saudi validation, 3-fold contract-level cross-validation (265 clauses) | 78.5 | 79.5 | 64.5 |
| LEDGAR validation (211 clauses) | 93.3 | 92.7 | 85.3 |

Fold micro-F1: 81.1 / 76.9 / 77.2 (78.4 ± 2.3). The weight and threshold were selected on the Saudi validation set; the locked test set has not been used.

## Notebooks (`notebooks/`)

| Notebook | Approach | Saudi validation (micro / macro) |
|---|---|---|
| `planA_kaggle.ipynb` | Trained on LEDGAR only; learning rate selected on LEDGAR validation (2e-5 / 3e-5 / 5e-5), threshold selected on Saudi validation (0.65) | 71.4 / 69.9 |
| `planB_kaggle.ipynb` | LEDGAR + Saudi contracts oversampled ×1 / ×3 / ×5 / ×7 / ×10, evaluated out-of-fold with 3 contract-level folds; weight selected by a pre-registered rule | 78.5 / 79.5 |

Settings: BCE with pos_weight capped at 10, MAX_LEN 512, batch 16, fp16, learning rate 5e-5, 5 epochs. LEDGAR split 80/10/10 (seed 207). All results use the corrected Saudi labels (decision 26).

## Model files and verification

Model weights are not stored in this repository because of their size; they are saved in the Kaggle notebook output (`planB/model_planB`): `config.json` (includes the category order), `model.safetensors`, `tokenizer.json`, `tokenizer_config.json` and `run_info.json` (weight, threshold and results).

`verify_model.py` loads the saved model and re-scores the LEDGAR validation split to confirm that it reproduces the Kaggle results:

```
python classifier/verify_model.py --model <path to model_planB> --data data/training/bayyinah_train_v2_split.csv
```
