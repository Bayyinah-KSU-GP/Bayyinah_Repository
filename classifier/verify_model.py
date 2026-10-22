"""Bayyinah - local verification of the final classifier (Plan B).

Loads the saved model on this machine and re-scores the LEDGAR validation split
(211 clauses, not used in training). The scores must match the ones the model
obtained on Kaggle, stored in run_info.json -> ledgar_val_at_threshold.

Usage:
    python verify_model.py --model <path to model_planB> --data <path to bayyinah_train_v2_split.csv>

Requirements: torch, transformers, pandas, numpy
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import transformers
from transformers import AutoModelForSequenceClassification, AutoTokenizer

EXPECTED_CATS = ['SCOPE', 'PAY', 'TIME', 'CHG', 'END', 'CLIENT', 'REL',
                 'CONF', 'IP', 'LIAB', 'DISP', 'LAW', 'COPY']
TOLERANCE = 0.01   # Kaggle used fp16 on GPU; small rounding differences are expected


def load(model_dir: Path):
    tok = AutoTokenizer.from_pretrained(model_dir)
    model = AutoModelForSequenceClassification.from_pretrained(model_dir)
    model.eval()
    info = json.loads((model_dir / 'run_info.json').read_text(encoding='utf-8'))
    cats = [model.config.id2label[i] for i in range(model.config.num_labels)]
    return tok, model, info, cats


@torch.no_grad()
def predict_proba(tok, model, texts, max_len=512, bs=16, device='cpu'):
    out = []
    for i in range(0, len(texts), bs):
        enc = tok(list(texts[i:i + bs]), truncation=True, max_length=max_len,
                  padding=True, return_tensors='pt').to(device)
        out.append(torch.sigmoid(model(**enc).logits.float()).cpu().numpy())
        print(f'\r  {min(i + bs, len(texts))}/{len(texts)} clauses', end='', flush=True)
    print()
    return np.vstack(out)


def scores(Yt, P, thr):
    Yp = (P >= thr).astype(int)
    tp, fp, fn = (Yt & Yp).sum(0), ((1 - Yt) & Yp).sum(0), (Yt & (1 - Yp)).sum(0)
    f1 = np.divide(2 * tp, 2 * tp + fp + fn, out=np.zeros(len(tp)), where=(2 * tp + fp + fn) > 0)
    micro = 2 * tp.sum() / max(2 * tp.sum() + fp.sum() + fn.sum(), 1)
    return {'micro_f1': float(micro), 'macro_f1': float(f1.mean()),
            'exact_match': float((Yt == Yp).all(1).mean())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True, type=Path)
    ap.add_argument('--data', required=True, type=Path)
    a = ap.parse_args()

    print(f'torch {torch.__version__} | transformers {transformers.__version__}')
    device = 'cuda' if torch.cuda.is_available() else 'cpu'

    # 1. Load
    tok, model, info, cats = load(a.model)
    model.to(device)
    thr = float(info['threshold'])
    print(f'[1] Model loaded | plan {info["plan"]} | weight x{info["weight"]} | threshold {thr} | device {device}')

    # 2. Category order
    assert cats == EXPECTED_CATS, f'Unexpected category order: {cats}'
    print('[2] Category order OK (13 categories, read from config.json)')

    # 3. LEDGAR validation split
    df = pd.read_csv(a.data, encoding='utf-8-sig')
    val = df[df.split == 'val'].reset_index(drop=True)
    labels = val['labels'].map(lambda s: {x.strip() for x in str(s).split(';') if x.strip()})
    Yt = np.array([[int(c in L) for c in cats] for L in labels])
    print(f'[3] Scoring {len(val)} LEDGAR validation clauses')
    P = predict_proba(tok, model, val.text.tolist(), device=device)

    # 4. Compare with Kaggle
    local, kaggle = scores(Yt, P, thr), info['ledgar_val_at_threshold']
    print('\n[4] Comparison with Kaggle')
    print(f'    {"metric":<12}{"Kaggle":>9}{"local":>9}{"diff":>9}')
    ok = True
    for k in ['micro_f1', 'macro_f1', 'exact_match']:
        d = abs(local[k] - float(kaggle[k]))
        ok &= d <= TOLERANCE
        print(f'    {k:<12}{float(kaggle[k]):>9.4f}{local[k]:>9.4f}{d:>9.4f}')

    # 5. Example output (format the interface will receive)
    print('\n[5] Example output (first 3 clauses)')
    for i in range(3):
        pred = [c for c, p in zip(cats, P[i]) if p >= thr] or ['OTHER']
        top = sorted(zip(cats, P[i]), key=lambda x: -x[1])[:3]
        print(f'    {val.id[i]} | predicted: {";".join(pred):<15} | gold: {val.labels[i]:<15} | '
              + ', '.join(f'{c} {p:.2f}' for c, p in top))

    print('\nRESULT:', 'PASS - the model works on this machine as on Kaggle.' if ok
          else 'FAIL - scores differ from Kaggle; check the transformers version.')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
