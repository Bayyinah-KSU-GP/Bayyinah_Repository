"""
Bayyinah — evaluation of the final classifier on the LEDGAR test split
======================================================================

The LEDGAR test split (211 provisions, split == 'test' in
bayyinah_train_v2_split.csv) was never used in training, selection or any
decision. This script evaluates it ONCE, with the same models, metric and
significance test as the Saudi test (Notebook 2), and saves everything:

    Bayyinah classifier  the final model of the application (seed 1), loaded from disk
    TF-IDF + linear SVM  re-trained here with its best setting (LEDGAR train+val + Saudi x 2),
                         exactly as in Notebook 2 (deterministic)
    Majority class       the most frequent category among the 265 Saudi development clauses

Order: (1) checks, (2) predictions from the provision TEXT only, saved,
(3) only then the LEDGAR test labels are read and the predictions scored.
It also measures the classifier's inference time on this computer.

Requirements (in the backend .venv):  pip install scikit-learn nltk pandas numpy

How to run (Command Prompt, from the folder of this script, with the .venv active):
    python ledgar_test_evaluation.py --model "C:\\path\\to\\bayyinah_classifier" --data "C:\\path\\to\\data"

--data is the folder with: bayyinah_train_v2_split.csv, saudi_val_text.csv, saudi_val_gold.csv
Output: the folder ledgar_test_results next to this script.
"""

import argparse
import datetime
import hashlib
import json
import os
import platform
import time
import warnings

import numpy as np
import pandas as pd
import sklearn
import torch
import transformers
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import CountVectorizer, TfidfTransformer
from sklearn.metrics import f1_score, precision_recall_fscore_support
from sklearn.multiclass import OneVsRestClassifier
from sklearn.svm import LinearSVC
from transformers import AutoModelForSequenceClassification, AutoTokenizer

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'ledgar_test_results')
BATCH_SIZE = 8
# Same settings as Notebook 2 (Section 2).
SVM = dict(saudi_weight=2, ngram_range=(1, 1), min_df=2, max_features=20000, C=0.1,
           loss='squared_hinge', class_weight='balanced', max_iter=50000, random_state=1,
           n_stop_words=198)
SIGNIFICANCE = dict(permutations=10000, alpha=0.05, random_seed=0)

parser = argparse.ArgumentParser()
parser.add_argument('--model', required=True, help='folder of the downloaded bayyinah_classifier')
parser.add_argument('--data', required=True, help='folder with the three data files')
args = parser.parse_args()


def sha256_of(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


# ============================================================
# 1. Checks
# ============================================================
if os.path.exists(os.path.join(OUT, 'run.json')):
    raise SystemExit(f'{OUT} already holds the results: the LEDGAR test split has been '
                     'evaluated. Do not run again.')
os.makedirs(OUT, exist_ok=True)

with open(os.path.join(args.model, 'model_card.json'), encoding='utf-8') as f:
    card = json.load(f)
CATEGORIES = card['categories']
LABELS = CATEGORIES + ['OTHER']
THRESHOLD = float(card['threshold'])
MAX_LENGTH = int(card['max_length'])

# The data files must be the ones the model was trained on (hashes in model_card.json).
DATA = {name: os.path.join(args.data, name)
        for name in ('bayyinah_train_v2_split.csv', 'saudi_val_text.csv', 'saudi_val_gold.csv')}
for name, path in DATA.items():
    if sha256_of(path) != card['data_sha256'][name]:
        raise SystemExit(f'{name} is not the file the model was trained on (hash differs).')
model_sha256 = {n: sha256_of(os.path.join(args.model, n))
                for n in os.listdir(args.model) if n.endswith(('.safetensors', '.bin'))}

import nltk
try:
    from nltk.corpus import stopwords
    STOP_WORDS = stopwords.words('english')
except LookupError:
    nltk.download('stopwords', quiet=True)
    from nltk.corpus import stopwords
    STOP_WORDS = stopwords.words('english')
if len(STOP_WORDS) != SVM['n_stop_words']:
    raise SystemExit(f'NLTK stop-word list has {len(STOP_WORDS)} words, expected 198 as in Notebook 2.')


def parse_labels(cell: str) -> list:
    labels = [x.strip() for x in str(cell).split(';') if x.strip()]
    if set(labels) - set(LABELS):
        raise ValueError(f'Unknown labels in {cell!r}')
    return [] if labels == ['OTHER'] else labels


def to_multi_hot(label_lists) -> np.ndarray:
    Y = np.zeros((len(label_lists), len(CATEGORIES)), dtype=int)
    for i, labels in enumerate(label_lists):
        for c in labels:
            Y[i, CATEGORIES.index(c)] = 1
    return Y


# ============================================================
# 2. Predictions (no test labels are used in this step)
# ============================================================
ledgar = pd.read_csv(DATA['bayyinah_train_v2_split.csv'], encoding='utf-8-sig')
if ledgar.groupby('group')['split'].nunique().max() != 1:
    raise SystemExit('A similarity group spans more than one LEDGAR split.')
test = ledgar[ledgar['split'] == 'test'].reset_index(drop=True)
TEST_IDS, TEST_TEXTS = test['id'].tolist(), test['text'].tolist()
if len(TEST_IDS) != 211:
    raise SystemExit(f'Expected 211 LEDGAR test provisions, found {len(TEST_IDS)}.')
print(f'LEDGAR test provisions: {len(TEST_IDS)}')

# ---- 2a. Bayyinah classifier ----------------------------------------------------------
device = 'cuda' if torch.cuda.is_available() else 'cpu'
tokenizer = AutoTokenizer.from_pretrained(args.model)
model = AutoModelForSequenceClassification.from_pretrained(args.model).to(device).eval()
if model.config.num_labels != len(CATEGORIES):
    raise SystemExit('The model head does not match the categories in model_card.json.')

P_BAYYINAH, start = [], time.perf_counter()
with torch.no_grad():
    for i in range(0, len(TEST_TEXTS), BATCH_SIZE):
        batch = tokenizer(TEST_TEXTS[i:i + BATCH_SIZE], truncation=True, max_length=MAX_LENGTH,
                          padding=True, return_tensors='pt').to(device)
        P_BAYYINAH += torch.sigmoid(model(**batch).logits).cpu().tolist()
        print(f'  classifier {min(i + BATCH_SIZE, len(TEST_TEXTS))}/{len(TEST_TEXTS)}', end='\r')
batched_seconds = time.perf_counter() - start
P_BAYYINAH = np.array(P_BAYYINAH)

single = []                         # one clause at a time, as in the application
with torch.no_grad():
    for text in TEST_TEXTS[:20]:
        t = time.perf_counter()
        model(**tokenizer(text, truncation=True, max_length=MAX_LENGTH, return_tensors='pt').to(device))
        single.append(time.perf_counter() - t)
print()

# ---- 2b. TF-IDF + linear SVM, trained as in Notebook 2 ----------------------------------
train_ledgar = ledgar[ledgar['split'].isin(['train', 'val'])].reset_index(drop=True)
saudi_text = pd.read_csv(DATA['saudi_val_text.csv'], encoding='utf-8-sig')
saudi_gold = pd.read_csv(DATA['saudi_val_gold.csv'], encoding='utf-8-sig')
saudi = saudi_text.merge(saudi_gold, on='id', how='left', validate='one_to_one')
repeat = np.repeat(np.arange(len(saudi)), SVM['saudi_weight'])        # each Saudi clause x 2
train_texts = train_ledgar['text'].tolist() + saudi['text_en'].iloc[repeat].tolist()
train_Y = np.vstack([to_multi_hot(train_ledgar['labels'].map(parse_labels)),
                     to_multi_hot(saudi['labels'].map(parse_labels))[repeat]])

vectorizer = CountVectorizer(stop_words=STOP_WORDS, ngram_range=SVM['ngram_range'],
                             min_df=SVM['min_df'], max_features=SVM['max_features'])
tfidf = TfidfTransformer()
X_train = tfidf.fit_transform(vectorizer.fit_transform(train_texts))
svm = OneVsRestClassifier(LinearSVC(C=SVM['C'], loss=SVM['loss'], class_weight=SVM['class_weight'],
                                    dual=True, random_state=SVM['random_state'], max_iter=SVM['max_iter']))
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter('always', ConvergenceWarning)
    svm.fit(X_train, train_Y)
if any(issubclass(w.category, ConvergenceWarning) for w in caught):
    raise SystemExit('The SVM did not converge.')
decision = svm.decision_function(tfidf.transform(vectorizer.transform(TEST_TEXTS)))
P_SVM = 1.0 / (1.0 + np.exp(-decision))                              # > 0.5 means decision > 0

# ---- 2c. Majority class ---------------------------------------------------------------
majority = int(to_multi_hot(saudi['labels'].map(parse_labels)).sum(axis=0).argmax())
P_MAJORITY = np.zeros((len(TEST_IDS), len(CATEGORIES)))
P_MAJORITY[:, majority] = 1.0
print(f'Majority class (Saudi development): {CATEGORIES[majority]}')

MODELS = {'bayyinah': P_BAYYINAH, 'svm': P_SVM, 'majority_class': P_MAJORITY}
for name, P in MODELS.items():
    pd.DataFrame(P, columns=CATEGORIES).assign(id=TEST_IDS)[['id'] + CATEGORIES] \
      .to_csv(os.path.join(OUT, f'probabilities_{name}.csv'), index=False, float_format='%.6f')
pd.DataFrame({'id': TEST_IDS, **{name: [';'.join(CATEGORIES[k] for k in np.flatnonzero(r > THRESHOLD))
                                        or 'OTHER' for r in P] for name, P in MODELS.items()}}) \
  .to_csv(os.path.join(OUT, 'predictions.csv'), index=False)
print('Predictions saved.')

# ============================================================
# 3. Scoring (the LEDGAR test labels are read here)
# ============================================================
Y_TEST = to_multi_hot(test['labels'].map(parse_labels))


def add_other(Y: np.ndarray) -> np.ndarray:
    return np.hstack([Y, (Y.sum(axis=1) == 0)[:, None]]).astype(int)


def score(P: np.ndarray) -> dict:
    pred = (P > THRESHOLD).astype(int)
    g, p = add_other(Y_TEST), add_other(pred)
    micro_p, micro_r, _, _ = precision_recall_fscore_support(g, p, average='micro', zero_division=0)
    return dict(micro_f1=f1_score(g, p, average='micro', zero_division=0),
                macro_f1=f1_score(g, p, average='macro', zero_division=0),
                micro_f1_13=f1_score(Y_TEST, pred, average='micro', zero_division=0),
                micro_precision=micro_p, micro_recall=micro_r,
                exact_match=float((g == p).all(axis=1).mean()))


summary = pd.DataFrame({name: score(P) for name, P in MODELS.items()}).T
per_label = pd.DataFrame({name: f1_score(add_other(Y_TEST), add_other((P > THRESHOLD).astype(int)),
                                         average=None, zero_division=0)
                          for name, P in MODELS.items()}, index=LABELS)
per_label['support'] = add_other(Y_TEST).sum(axis=0)


# Paired approximate randomisation test on micro-F1, as in Notebook 2 (Section 8).
def clause_counts(P: np.ndarray) -> np.ndarray:
    g, p = add_other(Y_TEST), add_other((P > THRESHOLD).astype(int))
    return np.stack([(g & p).sum(1), ((1 - g) & p).sum(1), (g & (1 - p)).sum(1)], axis=1)


def micro_from_counts(c: np.ndarray) -> np.ndarray:
    return 2 * c[..., 0] / np.maximum(2 * c[..., 0] + c[..., 1] + c[..., 2], 1)


rng = np.random.default_rng(SIGNIFICANCE['random_seed'])
a, b = clause_counts(P_BAYYINAH), clause_counts(P_SVM)
observed = micro_from_counts(a.sum(0)) - micro_from_counts(b.sum(0))
swap = rng.random((SIGNIFICANCE['permutations'], len(a))) < 0.5
diffs = micro_from_counts(np.where(swap[..., None], b, a).sum(1)) - \
        micro_from_counts(np.where(swap[..., None], a, b).sum(1))
p_value = (np.sum(np.abs(diffs) >= abs(observed) - 1e-12) + 1) / (SIGNIFICANCE['permutations'] + 1)
significance = pd.DataFrame([dict(comparison='bayyinah vs svm', difference=float(observed),
                                  p_value=float(p_value),
                                  significant=bool(p_value < SIGNIFICANCE['alpha']))])

summary.to_csv(os.path.join(OUT, 'summary.csv'))
per_label.to_csv(os.path.join(OUT, 'per_label_f1.csv'))
significance.to_csv(os.path.join(OUT, 'significance.csv'), index=False)
with open(os.path.join(OUT, 'run.json'), 'w', encoding='utf-8') as f:
    json.dump(dict(
        what=('One-time evaluation on the LEDGAR test split (never used before). Classifier: final '
              'application model (seed 1). SVM and majority class as in Notebook 2.'),
        provisions=len(TEST_IDS), threshold=THRESHOLD, max_length=MAX_LENGTH,
        data_sha256={n: card['data_sha256'][n] for n in DATA}, model_files_sha256=model_sha256,
        model_training=card['training'], svm=dict(SVM, ngram_range=list(SVM['ngram_range'])),
        majority_class=CATEGORIES[majority], significance=SIGNIFICANCE,
        summary=summary.reset_index(names='model').to_dict(orient='records'),
        bayyinah_vs_svm=significance.iloc[0].to_dict(),
        inference=dict(device=device, cpu=platform.processor() or platform.machine(),
                       system=platform.platform(), batch_size=BATCH_SIZE,
                       total_seconds_batched=round(batched_seconds, 2),
                       seconds_per_provision_batched=round(batched_seconds / len(TEST_IDS), 4),
                       seconds_per_provision_one_at_a_time=round(float(np.mean(single)), 4)),
        environment=dict(python=platform.python_version(), torch=torch.__version__,
                         transformers=transformers.__version__, sklearn=sklearn.__version__,
                         numpy=np.__version__, pandas=pd.__version__),
        run_at=datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S'),
    ), f, indent=1, default=float)

# ============================================================
# 4. Display
# ============================================================
pd.set_option('display.width', 160)
print('\nLEDGAR test split (211 provisions), micro-F1 over 13 categories + OTHER:')
print(summary.round(4).to_string())
print('\nPer-label F1:')
print(per_label.round(3).to_string())
print(f'\nBayyinah vs SVM: difference {observed:+.4f}, p = {p_value:.4f} '
      f'({"significant" if p_value < SIGNIFICANCE["alpha"] else "not significant"} at 0.05)')
print(f'Inference on {device}: {np.mean(single):.3f} s per provision one at a time; '
      f'{batched_seconds:.1f} s for all 211 in batches of {BATCH_SIZE}.')
print(f'Saved in {OUT}')
