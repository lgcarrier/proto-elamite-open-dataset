# Step 2+3+restoration: obverse->reverse checksums
import itertools,math,json,collections,re,random
from common import *
C=collections.Counter
EPS=1e-6
def eq(a,b): return abs(a-b)<1e-6*max(1,abs(b))
res_cat=[]   # per-category reverse totals (type B)
res_grand=[] # grand totals (type A)
restor=[]
for t in tabs:
    ob=[(i,e) for i,e in enumerate(t['entries']) if e['surface']=='obverse' and not e['header'] and e['num']]
    rv=[(i,e) for i,e in enumerate(t['entries']) if e['surface'] in('reverse','bottom','edge') and e['num']]
    if not ob or not rv: continue
    # ---- type B: reverse line with a sign X vs obverse entries ending with X
    for ri,r in rv:
        X=last_sign(r)
        if not X: continue
        if len([s for s in r['lex'] if s not in BAD])!=1: continue
        members=[(i,e) for i,e in ob if last_sign(e)==X]
        if len(members)<2: continue
        tv=values(r['num']) if not r['broken'] else None
        intact=[(i,e) for i,e in members if not e['broken'] and values(e['num'])]
        broken=[(i,e) for i,e in members if (i,e) not in intact]
        rec=dict(t=t['id'],desig=t['designation'],sign=X,n_members=len(members),n_broken=len(broken),total=' '.join(r['num']),systems=[],members=[i for i,_ in members],rev_index=ri)
        if tv:
            for f,T in tv.items():
                vals=[values(e['num']).get(f) for i,e in intact]
                if None in vals: continue
                s=sum(vals)
                if not broken and eq(s,T): rec['systems'].append(f)
                if len(broken)==1 and T-s>EPS:
                    restor.append(dict(t=t['id'],desig=t['designation'],kind='category total',sign=X,system=f,entry=broken[0][1]['line'],written=' '.join(broken[0][1]['num']) or '[...]',restored_value=round(T-s,4),total=' '.join(r['num'])))
            rec['balanced']=bool(rec['systems'])
        else: rec['balanced']=None
        res_cat.append(rec)
    # ---- type A: single numeric reverse line without (or with) sign = grand total of a subset of obverse categories
    rvn=[(i,e) for i,e in rv if not (e['num']==['1(N34)'])]
    if len(rvn)!=1: continue
    ri,r=rvn[0]
    if r['broken']: continue
    tv=values(r['num'])
    if not tv: continue
    if any(e['broken'] or not values(e['num']) for i,e in ob): continue
    groups=collections.defaultdict(list)
    for i,e in ob: groups[last_sign(e) or '?'].append(i)
    cats=sorted(groups)
    if len(cats)>14 or len(ob)<2: continue
    sols=collections.defaultdict(list)
    for f,T in tv.items():
        if T<=0: continue
        catval={}
        ok=True
        for c in cats:
            vs=[values(t['entries'][i]['num']).get(f) for i in groups[c]]
            if None in vs: catval[c]=None
            else: catval[c]=sum(vs)
        valid=[c for c in cats if catval[c] is not None]
        for k in range(1,len(valid)+1):
            for sub in itertools.combinations(valid,k):
                if eq(sum(catval[c] for c in sub),T): sols[f].append(sub)
    allsol={(f,sub) for f,v in sols.items() for sub in v}
    res_grand.append(dict(t=t['id'],rev_index=ri,desig=t['designation'],total=' '.join(r['num']),rev_sign=last_sign(r),cats=cats,
        groups={c:groups[c] for c in cats},solutions=[(f,list(s)) for f,s in sorted(allsol)],n_solutions=len(allsol),
        full=[f for f,s in allsol if len(s)==len([c for c in cats])]))
json.dump(res_cat,open(ROOT+'/pass3/category_totals.json','w'),indent=0)
json.dump(res_grand,open(ROOT+'/pass3/grand_totals.json','w'),indent=0)
json.dump(restor,open(ROOT+'/pass3/restorations_raw.json','w'),indent=0)
bal=[r for r in res_cat if r['balanced']]
print('type B category totals checked:',sum(1 for r in res_cat if r['balanced'] is not None),'balanced:',len(bal))
print('type A grand-total tablets tested:',len(res_grand),' with >=1 balancing subset:',sum(1 for r in res_grand if r['n_solutions']),' unique-solution:',sum(1 for r in res_grand if r['n_solutions']==1),' full-sum balance:',sum(1 for r in res_grand if r['full']))
print('restoration candidates:',len(restor))
