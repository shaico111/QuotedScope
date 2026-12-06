import json,re,collections,sys
from pathlib import Path
sys.path.insert(0,'.')
from scripts.qs.generation import IMMEDIACY_RE
G=Path('data/generated')
files=[G/'task3_timing_batch_r2'/f for f in ['attempts_run6.jsonl','attempts_run7.jsonl','attempts_run8.jsonl','attempts.jsonl']]+[G/'task3_compare'/'attempts.jsonl',G/'task3_compare_70b'/'attempts.jsonl',G/'task3_compare_gpt41mini'/'attempts.jsonl']
c=collections.Counter(); words=collections.Counter(); n=0
for f in files:
    for l in open(f,encoding='utf-8'):
        a=json.loads(l)
        if a['rejection_reason']!='now_implicit': continue
        n+=1; o=json.loads(a['content']); msg=o['message']
        spans={i['state']:[] for i in o['intents']}
        for i in o['intents']: spans.setdefault(i['state'],[]).append(i['evidence_span'])
        for m in IMMEDIACY_RE.finditer(msg):
            w=m.group(0).lower(); words[w]+=1
            where='outside any evidence span'
            for st,ss in spans.items():
                for s in ss:
                    p=msg.find(s)
                    if p>=0 and p<=m.start()<p+len(s): where=f'inside a {st} span'
            c[where]+=1
print(f'now_implicit rejections analysed: {n}; matched words: {sum(c.values())}')
for k,v in c.most_common(): print(f'  {k}: {v}')
print('  words:',dict(words.most_common(10)))
