"""Load the published data and saved predictions for the wording audit."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from scripts.qs.labels_v2 import INTENTS
from scripts.outside_writers import load, SEEDS

data = root / 'data' / 'processed'


def read(f):
    return json.loads((data / f).read_text(encoding="utf-8"))


def jl(f):
    file = data / 'run2' / f'{f}.jsonl'
    return [json.loads(k) for k in file.read_text(encoding="utf-8").splitlines()]


outs, opreds, _ = load()
other = read('outside1/training_predictions.json')
opreds.update(other['runs'])
test = read('test1/messages_and_answers.json')
tp = read('test1/predictions.json')
main = jl('train_main')
cf = main + [x for x in jl('arm_CF') if x['record_id'].endswith(':CF')]
s = [x for x in jl('arm_S') if x['record_id'].endswith(':S')]
assert len(cf) == 459 and len(s) == 173
assert len(outs) == 127
gen = test['standard']
human = test['human']


def lab(r):
    return {i['label']: i['state'] for i in r['intents']}


def msg(r):
    return r.get('message', r.get('english'))


def idr(r):
    return r['record_id']


# Only the standard and author rows enter the audit. Paired rows have two roles per ID.
idx = {}
for mode in ['topics_given', 'end_to_end']:
    for seed, run in zip(SEEDS, tp[mode]['att | CF']):
        for r in run:
            if r.get('role') is None:
                idx[mode, seed, idr(r)] = lab(r)


def preds(r, arm='A', given=False):
    mode = 'topics_given' if given else 'end_to_end'
    if 'writer' in r:
        system = 'att_CF' if arm == 'A' else arm
        return [opreds[f"{system}_{seed}"][mode][idr(r)] for seed in SEEDS]
    return [idx[mode, seed, idr(r)] for seed in SEEDS]


groups = {'train': cf, 'gen': gen, 'own': human, 'outside': outs}
for language in ('EN', 'HE', 'RU'):
    groups[language] = [r for r in outs if r['language'] == language]
