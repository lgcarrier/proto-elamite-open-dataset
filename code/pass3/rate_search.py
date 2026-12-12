# search the whole corpus for capacity values equal to k/30 (k = a nearby integer count), i.e. the M106~a formula on other signs
import json,collections,random
from common import *
C=collections.Counter
def intval(e):
    v=values(e['num']) if e['num'] and not e['broken'] else None
    if not v or 'C' in v and len(v)==1: return None
    return v.get('B') or v.get('S') or v.get('D')
def capval(e):
    v=values(e['num']) if e['num'] and not e['broken'] else None
    if v and list(v)==['C'] and v['C']<6: return v['C']
    return None
hits=C(); tests=C(); ex=collections.defaultdict(list)
pairs=[]
for t in tabs:
    E=[e for e in t['entries'] if not e['header']]
    for j,e in enumerate(E):
        cv=capval(e)
        if cv is None: continue
        p=last_sign(e) or '?'
        # nearest preceding integer count within 3 lines
        for k in range(j-1,max(-1,j-4),-1):
            n=intval(E[k])
            if n:
                pairs.append((t['id'],p,cv,n,last_sign(E[k])));break
for tid,p,cv,n,cnt in pairs:
    tests[p]+=1
    if n>1 and abs(cv*30-n)<1e-6: hits[p]+=1; ex[p].append((cat[tid]['designation'],cnt,n,round(cv,4)))
# null: shuffle counts among pairs
random.seed(1); ns=[n for _,_,_,n,_ in pairs]; nullhit=0;T=50
for _ in range(T):
    random.shuffle(ns); nullhit+=sum(1 for (a,p,cv,_,_),n in zip(pairs,ns) if n>1 and abs(cv*30-n)<1e-6)
res=dict(pairs=len(pairs),observed_hits=sum(hits.values()),null_mean_hits=nullhit/T,
  by_product=[(p,hits[p],tests[p],ex[p][:6]) for p,_ in hits.most_common(15)])
json.dump(res,open('pass3/rate_1_30_search.json','w'),indent=1)
print(res['pairs'],res['observed_hits'],res['null_mean_hits'])
for r in res['by_product']: print(r)
