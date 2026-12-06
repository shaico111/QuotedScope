import sys,collections,itertools,yaml
sys.path.insert(0,'.')
import numpy as np
from scripts.qs import generation as g
from scripts.qs.verifier import FAMILIES
names,compat=g.load_label_types()
types=yaml.safe_load(open('configs/label_types.yaml',encoding='utf-8'))['labels']
GEN={'card','my','account','money','payment','transfer','cash'}
def flags(it):
    f=set(); L=[x['label'] for x in it]
    for a,b in itertools.combinations(L,2):
        if b in FAMILIES.get(a,()): f.add('same-family')
        elif (set(g.label_words(a))-GEN)&(set(g.label_words(b))-GEN): f.add('shared-topic-word')
    if any(types[x['label']]=='info' and x['state']=='DONE' for x in it): f.add('info-DONE')
    if sum(x['state']=='DECLINED' for x in it)>=2: f.add('multi-refusal')
    return f
rng=np.random.default_rng(1103); S=g.Sampler(g.load_sources('pilot_main'),compat,rng)
P=g.build_standard_specs('pilot_main',1000,S,rng)
def dist(specs,tag):
    st=collections.Counter(x['state'] for s in specs for x in s['intents'])
    k=collections.Counter(s['k'] for s in specs)
    info=collections.Counter(x['state'] for s in specs for x in s['intents'] if types[x['label']]=='info')
    act=collections.Counter(x['state'] for s in specs for x in s['intents'] if types[x['label']]=='action')
    n=sum(st.values()); ni=sum(info.values()); na=sum(act.values())
    per=collections.defaultdict(collections.Counter)
    for s in specs:
        for x in s['intents']: per[x['label']][x['state']]+=1
    mx=max(max(c.values())/sum(c.values()) for c in per.values() if sum(c.values())>=8)
    print(f"{tag}: specs {len(specs)}, k {dict(sorted(k.items()))}, states {{"+', '.join(f'{s} {st[s]/n:.0%}' for s in g.STATES)+"}}, info-label DONE share "+f"{info['DONE']/ni:.0%}, action DECLINED share {act['DECLINED']/na:.0%}, max per-label state share {mx:.0%}")
dist(P,'all specs')
for rule in ['info-DONE','shared-topic-word','same-family','multi-refusal',None]:
    keep=[s for s in P if not (flags(s['intents']) & ({rule} if rule else {'info-DONE','shared-topic-word','same-family','multi-refusal'}))]
    dist(keep,f'drop flagged [{rule or "all rules"}]')
