import json,re,collections,sys
from pathlib import Path
Q=re.compile(r"^\s*(how|what|where|when|why|which|who|is|are|can|could|do|does|did|will|would|should|am|have|has|may)\b|\?\s*$",re.I)
REQ=re.compile(r"\b(i want|i'd like|i would like|i need|please|can you|could you|help me|i wish)\b",re.I)
PROB=re.compile(r"\b(not|n't|never|still|wrong|declined|failed|missing|stolen|lost|charged|twice|blocked|stuck|swallowed|unable|problem|issue)\b",re.I)
def act(t):
    if Q.search(t): return 'question'
    if REQ.search(t): return 'request'
    if PROB.search(t): return 'problem_report'
    return 'statement'
STOP=set("the a an i my me to of and in on for is it was this that with have has be can you your do did not at from what how why when where will would could should are am get got".split())
def cw(t): return {w for w in re.findall(r"[a-z']{4,}",t.lower()) if w not in STOP}
G=Path('data/generated')
rows=[]
for f in [G/'task3_timing_batch_r2/specs.jsonl',G/'task3_compare/specs.jsonl']:
    for l in open(f,encoding='utf-8'):
        s=json.loads(l)
        for x in s['intents']: rows.append((x['state'],act(x['source_text'])))
tab=collections.Counter((a,s) for s,a in rows)
S4=['DONE','DECLINED','NOW','LATER']
print('Source speech act (heuristic) x assigned state, rounds 2-3 specs, n=%d intents' % len(rows))
for a in ['question','request','problem_report','statement']:
    print('  %-15s' % a, '  '.join('%s %d' % (s, tab[(a,s)]) for s in S4))
rev={}
for f in G.glob('*/claude_review.json'):
    r=json.load(open(f,encoding='utf-8')); d=f.parent.name
    for k in r['kept']: rev[(d,k)]='kept'
    rj=r['rejected']; rj=rj.keys() if isinstance(rj,dict) else rj
    for k in rj: rev[(d,k)]='rejected'
cop=collections.defaultdict(list)
for d in ['task3_timing_batch_r2','task3_compare','task3_compare_70b','task3_compare_gpt41mini']:
    for l in open(G/d/'accepted.jsonl',encoding='utf-8'):
        a=json.loads(l); v=rev.get((d,a['record_id']))
        if not v: continue
        m=cw(a['message'])
        for x in a['spec']['intents']:
            s=cw(x['source_text'])
            if s: cop[(v,x['state'])].append(len(s&m)/len(s))
print('Mean share of source content words copied into the message, by Claude verdict and state:')
for v in ['kept','rejected']:
    print('  ',v,{s:('%.2f (n=%d)' % (sum(cop[(v,s)])/len(cop[(v,s)]),len(cop[(v,s)])) if cop[(v,s)] else '-') for s in S4})
