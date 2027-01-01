"""Check corpus structure and optionally score new outputs. Requires only Python 3.10+."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACTIONS = "activate_my_card change_pin cancel_transfer request_refund terminate_account edit_personal_details".split()
PROBLEMS = "declined_card_payment transaction_charged_twice wrong_amount_of_cash_received".split()
QUESTIONS = "exchange_rate top_up_limits country_support".split()
STATES = "ACTIVE DEFERRED FULFILLED CONTESTED REFUSED_CLOSED UNWANTED REVERSAL".split()
ALLOWED = {k: STATES[:size] for group, size in [(ACTIONS,7),(PROBLEMS,5),(QUESTIONS,3)] for k in group}
PATTERNS = dict(zip(QUESTIONS, (r'\bexchange\s+rates?\b', r'\btop(?:ped|ping)?[ -]up\b', r'\bcountries\b')))


def load_rows(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def normalize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def key(row):
    labels = {x["label"]:x["state"] for x in row["intents"]}
    if len(labels) != len(row["intents"]) or not all(v in ALLOWED[k] for k,v in labels.items()):
        raise ValueError("Invalid or repeated label for " + row['record_id'])
    return labels


def grams(text, n=5):
    s = " ".join(normalize(text))
    return {s[i:i+n] for i in range(len(s)-n+1)}


def check_reference(root, rows):
    data = root / "data" / "processed"
    old = load_rows(data / 'run2' / 'train_main.jsonl')
    for arm in ("CF", "S"):
        old += [r for r in load_rows(data / 'run2' / f'arm_{arm}.jsonl') if r['record_id'].endswith(':'+arm)]
    for name in ('dev_tune', 'dev_eval'):
        old += load_rows(data / 'run2' / f'{name}.jsonl')
    test = json.loads((data / 'test1' / 'messages_and_answers.json').read_text(encoding='utf-8'))
    for part in ('standard', 'pairs', 'human'):
        old += test[part]
    old += json.loads((data / 'outside1' / 'messages_and_ai_labels.json').read_text(encoding='utf-8'))
    assert len(old) == 1086
    archive = [(grams(r.get('message',r.get('english'))), r['record_id']) for r in old]
    largest = max((len(v&w)/len(v|w),z['record_id'],i) for z in rows for v in [grams(z['message'])] for w,i in archive)
    assert largest[0] < 1
    print('Max normalized char-5 Jaccard vs 1,086 earlier texts:',largest)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--repo',type=Path)
    p.add_argument('--predictions',type=Path)
    args = p.parse_args()
    lex = load_rows(HERE/'wording.jsonl')
    scope = load_rows(HERE/'scope.jsonl')
    rows = lex + scope
    assert (len(lex),len(scope)) == (72,24)
    assert len(set(r['record_id'] for r in rows)) == len(rows) == len(set(tuple(normalize(r['message'])) for r in rows))
    assert {k for r in rows for k in key(r)} == set(ALLOWED)
    assert {v for r in rows for v in key(r).values()} == set(STATES)
    assert len({r['group_id'] for r in rows}) == 48
    for a,b in zip(rows[::2],rows[1::2]):
        assert a['group_id'] == b['group_id']
        if a['variant']=='anchor':
            assert key(a)==key(b) and len(key(a))==1
            pattern = PATTERNS[next(iter(key(a)))]
            assert re.search(pattern,a['message'],re.I) and not re.search(pattern,b['message'],re.I)
        else:
            assert key(a)!=key(b)
            if a['group_id'] in ('role-10','role-11'):
                assert Counter(normalize(a['message'])) == Counter(normalize(b['message']))
    masked = load_rows(HERE/'blind.jsonl')
    ids = json.loads((HERE/'key.json').read_text(encoding='utf-8'))
    assert len(masked)==len(ids)==96
    assert len({r['record_id'] for r in masked})==96
    assert all(set(r)=={'record_id','message'} for r in masked)
    assert {ids[r['record_id']]:r['message'] for r in masked} == {r['record_id']:r['message'] for r in rows}
    print('Checks passed. 36 wording pairs + 12 meaning pairs. 12 topics and 7 states. Labels await human review.')
    if args.repo:
        check_reference(args.repo,rows)
    if args.predictions:
        found=load_rows(args.predictions)
        assert len(found)==96 and {r['record_id'] for r in found}==set(ids)
        pred = {ids[r['record_id']]: key(r) for r in found}
        for name,part in [('wording',lex),('scope',scope)]:
            actual = [pred[r['record_id']] for r in part]
            matched = [x==key(r) for x,r in zip(actual,part)]
            both = sum(a and b for a,b in zip(matched[::2],matched[1::2]))
            extra = sum(len(x.keys()-key(r).keys()) for x,r in zip(actual,part))
            missed = sum(len(key(r).keys()-x.keys()) for x,r in zip(actual,part))
            false_now = sum(x.get(k)=='ACTIVE' and v!='ACTIVE' for x,r in zip(actual,part) for k,v in key(r).items())
            print(f'{name} | messages {sum(matched)}/{len(part)} | pairs {both}/{len(part)//2} | missed {missed} | extras {extra} | matched non-ACTIVE read as ACTIVE {false_now}')

if __name__=='__main__':
    main()
