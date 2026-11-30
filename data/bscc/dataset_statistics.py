"""
Bayyinah — dataset statistics for report Section 4.4.3
=====================================================

Computes, from the final data files, every number used to describe the
classifier's datasets, and saves them in one workbook:

    class_distribution   label occurrences per dataset (a clause may have several labels)
    ledgar               LEDGAR size, splits and similarity groups
    saudi_contracts      clauses per Saudi contract, with its set and fold
    folds                the three validation folds
    files                the input files and their SHA-256 hashes

The Saudi test counts use the corrected test labels (see Section 5.1); the
original test labels are shown in one extra column for reference.

How to run (Command Prompt):
    python dataset_statistics.py --data "C:\\path\\to\\data"

--data is a folder with:
    bayyinah_train_v2_split.csv, saudi_val_text.csv, saudi_val_gold.csv, saudi_folds.csv,
    saudi_test_text.csv, saudi_test_gold.csv, saudi_test_gold_corrected.csv
Output: dataset_statistics.xlsx next to this script.
"""

import argparse
import hashlib
import os

import pandas as pd

CATEGORIES = ['SCOPE', 'PAY', 'TIME', 'CHG', 'END', 'CLIENT', 'REL',
              'CONF', 'IP', 'LIAB', 'DISP', 'LAW', 'COPY']
LABELS = CATEGORIES + ['OTHER']
NAMES = {'SCOPE': 'Scope of work', 'PAY': 'Payment', 'TIME': 'Duration and delivery',
         'CHG': 'Changes', 'END': 'Termination', 'CLIENT': 'Client obligations',
         'REL': 'Relationship of the parties', 'CONF': 'Confidentiality',
         'IP': 'Intellectual property', 'LIAB': 'Warranty and liability',
         'DISP': 'Dispute resolution', 'LAW': 'Governing law and jurisdiction',
         'COPY': 'Contract copies', 'OTHER': 'Other (none of the 13 categories)'}

# The files used in training and evaluation (hashes recorded in Notebooks 1 and 2,
# and in Section 11 for the corrected test labels).
EXPECTED_SHA256 = {
    'bayyinah_train_v2_split.csv':   '655d43532979b6af2dd3234ad2e74f9359ee608a9dab3824d57d24805c694dc0',
    'saudi_val_text.csv':            'd6b97dffb24c4ce46131ce28bdf27525dc24d4b4cb7d6f7c12b3d0d131eb9443',
    'saudi_val_gold.csv':            'a632010147182f7bab10b4f6e0d8e1eace9cc48352ff7503c740d08b4d2ef0f8',
    'saudi_folds.csv':               '829887b5aa69009d8c43010c359b2aca82e6d08fe5c11115453aceb551d65754',
    'saudi_test_text.csv':           'f6fd9c89663e614eec192e5192929e5960e1aa7b0699a436330489484e5c58b8',
    'saudi_test_gold.csv':           '5829e3361c1774f966bebc29001ab15a4681c3b328f93355169407ee13f192ba',
    'saudi_test_gold_corrected.csv': '7d5d7513b64965f05bfdf63ecc2204b24b0d78e42c88699d6d4c334d9053825d',
}

parser = argparse.ArgumentParser()
parser.add_argument('--data', required=True)
args = parser.parse_args()


def sha256_of(path: str) -> str:
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


# ---- 1. Check the files --------------------------------------------------------------
files = []
for name, expected in EXPECTED_SHA256.items():
    path = os.path.join(args.data, name)
    actual = sha256_of(path)
    if actual != expected:
        raise SystemExit(f'{name} is not the final version (hash differs).')
    files.append(dict(file=name, sha256=actual))
read = lambda name: pd.read_csv(os.path.join(args.data, name), encoding='utf-8-sig')


def label_sets(cells) -> list:
    """'PAY;END' -> {'PAY', 'END'}; checks every label is known."""
    out = []
    for cell in cells:
        labels = {x.strip() for x in str(cell).split(';') if x.strip()}
        if labels - set(LABELS) or ('OTHER' in labels and len(labels) > 1):
            raise SystemExit(f'Invalid labels: {cell!r}')
        out.append(labels)
    return out


def count(sets: list) -> dict:
    row = {label: sum(label in s for s in sets) for label in LABELS}
    row['Clauses'] = len(sets)
    row['Clauses with 2+ labels'] = sum(len(s) > 1 for s in sets)
    row['Mean labels per clause'] = f'{sum(len(s) for s in sets) / len(sets):.2f}'
    return row


# ---- 2. Load ------------------------------------------------------------------------
ledgar = read('bayyinah_train_v2_split.csv')
val = read('saudi_val_text.csv').merge(read('saudi_val_gold.csv'), on='id', validate='one_to_one')
folds = read('saudi_folds.csv')
test = read('saudi_test_text.csv')
test_original = dict(zip(*read('saudi_test_gold.csv')[['id', 'labels']].T.values))
test_corrected = dict(zip(*read('saudi_test_gold_corrected.csv')[['id', 'labels']].T.values))
if set(test['id']) != set(test_corrected) or set(test['id']) != set(test_original):
    raise SystemExit('Test text and label files cover different clauses.')

# ---- 3. Class distribution ------------------------------------------------------------
columns = {
    'LEDGAR, all': label_sets(ledgar['labels']),
    'LEDGAR, train+val (training)': label_sets(ledgar.loc[ledgar['split'].isin(['train', 'val']), 'labels']),
    'LEDGAR, test (held out)': label_sets(ledgar.loc[ledgar['split'] == 'test', 'labels']),
    'Saudi validation': label_sets(val['labels']),
    'Saudi test (corrected labels)': label_sets([test_corrected[i] for i in test['id']]),
    'Saudi test (original labels)': label_sets([test_original[i] for i in test['id']]),
}
distribution = pd.DataFrame({name: count(sets) for name, sets in columns.items()})
distribution.insert(0, 'Category', [NAMES.get(i, '') for i in distribution.index])

# ---- 4. LEDGAR: splits and similarity groups ------------------------------------------
group_size = ledgar['group'].value_counts()
multi = group_size[group_size > 1]
spans = ledgar.groupby('group')['split'].nunique()
ledgar_rows = [
    ('Provisions', len(ledgar)),
    *[(f'Split: {s}', int((ledgar['split'] == s).sum())) for s in ('train', 'val', 'test')],
    ('Similarity groups with 2+ provisions', len(multi)),
    ('Provisions in those groups', int(multi.sum())),
    ('Largest group', int(group_size.max())),
    ('Groups split across train/val/test (must be 0)', int((spans > 1).sum())),
]
ledgar_table = pd.DataFrame(ledgar_rows, columns=['Item', 'Value'])

# ---- 5. Saudi contracts and folds ----------------------------------------------------------
fold_of = dict(zip(folds['contract'], folds['fold']))
val_counts = val.groupby('contract').size()
test_counts = test.groupby('contract').size()
contracts = pd.DataFrame(
    [dict(contract=c, set='Validation', fold=int(fold_of[c]), clauses=int(n)) for c, n in val_counts.items()] +
    [dict(contract=c, set='Test', fold='', clauses=int(n)) for c, n in test_counts.items()])
if set(val_counts.index) != set(fold_of):
    raise SystemExit('Fold file and validation contracts differ.')
if set(val_counts.index) & set(test_counts.index):
    raise SystemExit('A contract appears in both validation and test.')
fold_table = (contracts[contracts['set'] == 'Validation'].groupby('fold')
              .agg(contracts=('contract', lambda s: ', '.join(sorted(s))), clauses=('clauses', 'sum'))
              .reset_index())

# ---- 6. Save --------------------------------------------------------------------------
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dataset_statistics.xlsx')
with pd.ExcelWriter(out) as writer:
    distribution.to_excel(writer, sheet_name='class_distribution')
    ledgar_table.to_excel(writer, sheet_name='ledgar', index=False)
    contracts.to_excel(writer, sheet_name='saudi_contracts', index=False)
    fold_table.to_excel(writer, sheet_name='folds', index=False)
    pd.DataFrame(files).to_excel(writer, sheet_name='files', index=False)

pd.set_option('display.width', 200)
print(distribution.to_string())
print('\n' + ledgar_table.to_string(index=False))
print('\n' + fold_table.to_string(index=False))
print(f"\nSaudi: {len(val_counts)} validation contracts ({len(val)} clauses), "
      f"{len(test_counts)} test contracts ({len(test)} clauses)")
print(f'Saved: {out}')
