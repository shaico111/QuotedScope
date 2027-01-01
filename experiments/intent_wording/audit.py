"""Reproduce the text and saved-prediction audit from a checkout of QuotedScope. No network or training."""
import csv
import re
from collections import Counter
from statistics import mean

from base import INTENTS, cf, gen, groups, human, idr, lab, main, msg, outs, preds, root
from validate import PATTERNS

patterns = {k: re.compile(v, re.I) for k, v in PATTERNS.items()}


def cue(r, k):
    return int(bool(patterns[k].search(msg(r))))


def items(rows, labs=patterns):
    return [(r, k) for r in rows for k in lab(r) if k in labs]


def hits(cases, a='A', how='det'):
    scores = []
    for r, k in cases:
        pp = preds(r, a, how == 'state')
        scores.append(sum((k in p if how == 'det' else p.get(k) == lab(r)[k] for p in pp)))
    return (sum(scores), 5 * len(scores), sum((t >= 3 for t in scores)), len(scores))


def metrics(rr, a):
    stats = []
    for i in range(5):
        matched_t = matched_s = got = issue = whole = miss = extras = ok = wrong_act = non_act = 0
        for r in rr:
            t = lab(r)
            p = preds(r, a)[i]
            g = preds(r, a, True)[i]
            assert set(g) == set(t)
            whole += int(p == t)
            matched_t += len(set(t) & set(p))
            matched_s += len(set(t.items()) & set(p.items()))
            got += len(p)
            issue += len(t)
            miss += len(t.keys() - p.keys())
            extras += len(p.keys() - t.keys())
            ok += len(set(t.items()) & set(g.items()))
            wrong_act += sum((g[k] == 'ACTIVE' and t[k] != 'ACTIVE' for k in t))
            non_act += sum((t[k] != 'ACTIVE' for k in t))
        stats.append([2 * matched_t / (got + issue), 2 * matched_s / (got + issue), whole / len(rr), ok / issue, miss, extras, wrong_act, non_act])
    return [round(mean(x), 4) if i < 4 else sum(x) for i, x in enumerate(zip(*stats))]


def main_audit():
    print('Hits: mentions detected across 5 runs / opportunities, then mentions with majority / all mentions.')
    print('Metrics: intent F1, tuple F1, exact match, state accuracy given topics, pooled misses, extras, non-active as ACTIVE, non-active total.')
    for g, rr in groups.items():
        print('\n', g, len(rr))
        for k in patterns:
            cs = items(rr, [k])
            print(k, 'phrase', sum((cue(r, k) for r, _ in cs)), 'of', len(cs), 'extra hits', sum((cue(r, k) for r in rr if k not in lab(r))))
        if g == 'train':
            continue
        for arm in 'ABC' if 'writer' in rr[0] else 'A':
            print(arm, metrics(rr, arm))
            for kind, ks in list(INTENTS.items()) + [(k, [k]) for k in patterns]:
                cases = items(rr, ks)
                print(arm, kind, 'detect', hits(cases, arm), 'state', hits(cases, arm, 'state'))
            for c in [1, 0]:
                print(arm, 'anchor', c, hits([(r, k) for r, k in items(rr) if cue(r, k) == c], arm))
    print('twice (base,CF train, standard, own, participants) -> double charge')
    for rr in [main, cf, gen, human, outs]:
        pp = [r for r in rr if re.search('\\btwice\\b', msg(r), re.I)]
        print(len(pp), sum(('transaction_charged_twice' in lab(r) for r in pp)))
    print('closed status, one in-scope matter (all / excluding rows with other)')
    for rr in [cf, gen, human, outs]:
        for q in [rr, [r for r in rr if not r.get('other')]]:
            solo = [r for r in q if len(lab(r)) == 1]
            print(sum((any((s in ['FULFILLED', 'REFUSED_CLOSED'] for s in lab(r).values())) for r in solo)), len(solo))
    print('Message containing a mixed refusal in bases', sum(({'CONTESTED', 'REFUSED_CLOSED'} <= set(lab(r).values()) for r in main)))
    print("Refusal hint 'made my peace', families with a closed refusal")
    for rr in [main, gen, human, outs]:
        cc = [r for r in rr if 'REFUSED_CLOSED' in lab(r).values()]
        print(sum(('made my peace' in msg(r).lower() for r in cc)), len(cc))
    print('No cue, both AI readers agree, removing shared prompt across folds')
    o = [r for r in outs if r['label_source'] == 'both_agree' and idr(r) not in ('outside-079', 'outside-124')]
    for a in 'ABC':
        print(a, hits([(r, k) for r, k in items(o) if not cue(r, k)], a))
    d = root / 'data/collection/outside/round1'
    if d.exists():

        def csvread(n):
            return list(csv.DictReader((d / n).open(encoding='utf-8-sig')))
        prompts = {r['scenario_id']: r['EN'] for r in csvread('scenarios.csv')}
        ids = {r['record_id']: r['scenario_id'] for r in csvread('outside1_index.csv')}
        print('EN questionnaire wording vs reply anchor', Counter(((bool(patterns[k].search(prompts[ids[idr(r)]])), bool(cue(r, k))) for r, k in items(groups['EN']))))
    print('Case predictions by run')
    for n in ['own-liza-09', 'own-liza-04', 'own-liza-05', 'own-shai-03', 'own-shai-01', 'own-liza-06', 'own-liza-10', 'outside-079', 'outside-085', 'outside-109', 'outside-028', 'outside-083', 'outside-057', 'outside-128']:
        r = next((x for x in human + outs if idr(x) == n))
        print(n, lab(r), Counter([tuple(sorted(i.items())) for i in preds(r)]))


if __name__ == '__main__':
    main_audit()
