# Assign counting systems using Born's value table (cdli-accounting-viz/code/convert/convert_susa.py)
import sys,json,re,collections
sys.path.insert(0,'accviz/code/convert')
import convert_susa as cs
from scipy.stats import fisher_exact
C=collections.Counter
tabs=json.load(open('corpus_clean.json'))
base=lambda s:re.sub(r'~\w+','',s) if not s.startswith('|') else s
def norm(tok):
    m=re.match(r'^(n|\d+)\((N)0?(\d+)([A-Za-z]?)(@[a-z])?\)$',tok)
    if not m: return None
    cnt,_,num,suf,at=m.groups()
    name='N%02d'%int(num)+suf.lower()+(at or '')
    return cnt,name
def candidates(nt):
    toks=[norm(t) for t in nt]
    if not toks or any(t is None for t in toks): return None,None
    cands={}
    for sysn,tab in cs.num_systems.items():
        if all(n in tab for c,n in toks) and all(c=='n' or int(c)<MAXREP[sysn].get(n,99) for c,n in toks):
            if all(c!='n' for c,_ in toks): cands[sysn]=sum(int(c)*tab[n] for c,n in toks)
            else: cands[sysn]=None
    return cands,toks
# max repetitions: a unit is written at most (next_unit/unit - 1) times (additive system)
MAXREP={}
for sysn,tab in cs.num_systems.items():
    vals=sorted(set(tab.values())); MAXREP[sysn]={}
    for n,v in tab.items():
        hi=[w for w in vals if w>v]
        MAXREP[sysn][n]=round(hi[0]/v) if hi else 99
fam=lambda s:{'B#':'B',"C''":'C','C#':'C'}.get(s,s)
rows=[]
for t in tabs:
    for i,e in enumerate(t['entries']):
        if not e['num']: continue
        cands,toks=candidates(e['num'])
        if cands is None: continue
        fams=sorted({fam(s) for s in cands})
        last=next((s for s in reversed(e['lex']) if s not in('x','[...]','X')),None)
        rows.append(dict(t=t['id'],i=i,last=last,cands=fams,vals=cands,num=' '.join(e['num']),surf=e['surface'],hdr=e['header']))
# stage 1: unambiguous
for r in rows: r['sys']=r['cands'][0] if len(r['cands'])==1 else None; r['how']='unique' if r['sys'] else None
# stage 2: same tablet + same final sign unambiguous elsewhere (one-system-per-object-per-tablet)
tl=collections.defaultdict(C)
for r in rows:
    if r['sys'] and r['last']: tl[(r['t'],r['last'])][r['sys']]+=1
for r in rows:
    if r['sys'] or not r['last']: continue
    c=tl.get((r['t'],r['last']))
    if c:
        s,n=c.most_common(1)[0]
        if s in r['cands'] and n==sum(c.values()): r['sys']=s; r['how']='tablet-object'
# stage 3: corpus-wide final-sign majority among stage-1 labels (>=3 and >=80%)
gl=collections.defaultdict(C)
for r in rows:
    if r['how']=='unique' and r['last']: gl[r['last']][r['sys']]+=1
for r in rows:
    if r['sys'] or not r['last']: continue
    c=gl.get(r['last'])
    if c and sum(c.values())>=3:
        s,n=c.most_common(1)[0]
        if n/sum(c.values())>=0.8 and s in r['cands']: r['sys']=s; r['how']='corpus-object'
for r in rows:
    if not r['sys']: r['sys']='AMB'; r['how']='ambiguous'
json.dump(rows,open('pass2/entry_systems.json','w'))
S={'entries_with_parsable_numerals':len(rows),'how':C(r['how'] for r in rows),'systems':C(r['sys'] for r in rows),
   'systems_unique_only':C(r['sys'] for r in rows if r['how']=='unique')}
# variant-vs-system scan: use ONLY 'unique' labels (no circularity), and also unique+tablet
def scan(ok):
    by=collections.defaultdict(lambda: collections.defaultdict(C))
    for r in rows:
        if r['how'] in ok and r['last'] and not r['hdr']: by[base(r['last'])][r['last']][r['sys']]+=1
    res=[]
    for b,vs in by.items():
        vs={v:c for v,c in vs.items() if sum(c.values())>=4}
        if len(vs)<2: continue
        for a in vs:
            for bb in vs:
                if a>=bb: continue
                ca,cb=vs[a],vs[bb]
                # test dominant system of a vs b
                top=(ca+cb).most_common(1)[0][0]
                p=fisher_exact([[ca[top],sum(ca.values())-ca[top]],[cb[top],sum(cb.values())-cb[top]]])[1]
                res.append([p,b,a,dict(ca),bb,dict(cb)])
    res.sort(key=lambda x:x[0]); m=len(res)
    for k,x in enumerate(res): x.append(min(1,x[0]*m/(k+1)))  # BH q (approx, not monotone-adjusted)
    return res
S['scan_unique_only']=scan({'unique'})[:12]
S['scan_unique_plus_tablet']=scan({'unique','tablet-object'})[:12]
json.dump(S,open('pass2/numsys_summary.json','w'),indent=1,default=str)
for k,v in S.items(): print(k,':',v if not isinstance(v,list) else '');
for k in ['scan_unique_only','scan_unique_plus_tablet']:
    print('==',k)
    for x in S[k]: print([round(x[0],6)]+x[1:6]+[round(x[6],4)])
