"""Small lexical diagnostic only. Use identical scope and frozen settings across conditions."""
import json
from pathlib import Path

from audit import cue
from base import INTENTS, cf, gen, groups, human, jl, lab, msg, outs
import numpy as np
from scripts.qs.words import Topics
from sklearn.metrics import average_precision_score, precision_recall_fscore_support
from sklearn import __version__
HERE = Path(__file__).resolve().parent


def read_items(f):
    return [json.loads(x) for x in (HERE / f).read_text(encoding='utf-8').splitlines()]


def evaluate():
    print('sklearn', __version__, '| TF-IDF + logistic regression | threshold 0.50 | pooled decisions over 3 topics')
    info = INTENTS['info']

    def y(rows):
        return np.array([[int(k in lab(r)) for k in info] for r in rows])
    pairs = read_items('wording.jsonl')
    assert len(pairs) == 72
    for i in range(0, 72, 2):
        l, r = pairs[i:i + 2]
        k = next(iter(lab(l)))
        assert lab(l) == lab(r) and l['group_id'] == r['group_id'] and cue(l, k) and (not cue(r, k))
    sets = {'outside1': outs, 'EN': groups['EN'], 'HE': groups['HE'], 'RU': groups['RU'], 'agreement': [r for r in outs if r['label_source'] == 'both_agree'], 'standard': gen, 'authors': human}
    for key, rows in [('CF', cf), ('CF+anchor', cf + pairs[::2]), ('CF+alternative', cf + pairs[1::2])]:
        print(key, len(rows))
        model = Topics().fit([msg(r) for r in rows], y(rows))
        for name, rr in sets.items():
            p = model.predict([msg(r) for r in rr])
            truth = y(rr)
            if name == 'outside1':
                dev = jl('dev_tune')
                dd = model.predict([msg(r) for r in dev])
                for t in [0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7]:
                    print('cut', t, 'outside_tp_fp', int(((p >= t) & (truth == 1)).sum()), int(((p >= t) & (truth == 0)).sum()), 'dev_tp_fp', int(((dd >= t) & (y(dev) == 1)).sum()), int(((dd >= t) & (y(dev) == 0)).sum()))
            for colidx in [None] + (list(range(3)) if name == 'outside1' else []):
                pt, gt = (p.ravel(), truth.ravel()) if colidx is None else (p[:, colidx], truth[:, colidx])
                pred = pt >= 0.5
                tp = int((pred & (gt > 0)).sum())
                fp = int((pred & (gt == 0)).sum())
                pr, recal, f1, _ = precision_recall_fscore_support(gt, pred, average='binary', zero_division=0)
                print(name, info[colidx] if colidx is not None else 'all', f'found={tp}/{gt.sum()} FP={fp}, P={pr:.3f} R={recal:.3f} F1={f1:.3f} AP={average_precision_score(gt, pt):.3f}')


if __name__ == '__main__':
    evaluate()
