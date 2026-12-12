import json,re,math,random,collections,itertools,csv
import numpy as np
C=collections.Counter
tabs=json.load(open('corpus_clean.json')); cat=json.load(open('raw/pe_catalogue.json'))
base=lambda s:re.sub(r'~\w+','',s) if not s.startswith('|') else s
BAD={'[...]','x','X'}
pos={}
for r in csv.DictReader(open('stats/positional.tsv'),delimiter='\t'): pos[r['sign']]={k:float(v) for k,v in r.items() if k!='sign'}
# object (commodity) signs: high entry-final rate or high solo rate (base-collapsed)
OBJ={s for s,p in pos.items() if p['n']>=20 and ((p['final']/max(1,p['n']-p['solo'])>=0.6 and p['initial']/max(1,p['n']-p['solo'])<0.2) or p['solo']/p['n']>=0.5)}
QUAL={'M305','M388','M124'}
R={'object_signs_inferred':sorted(OBJ)}
tid_hdr={}
cores=[]
for t in tabs:
    hdr=next((' '.join(base(s) for s in e['lex']) for e in t['entries'] if e['header']),'')
    tid_hdr[t['id']]=hdr
    for e in t['entries']:
        if e['header']: continue
        segs=[[]]
        for s in e['lex']:
            if s in BAD: segs.append([])
            else: segs[-1].append(s)
        for L in segs:
            L=list(L)
            while L and base(L[-1]) in OBJ: L.pop()
            q=[]
            while L and base(L[0]) in QUAL: q.append(base(L.pop(0)))
            if len(L)>=2: cores.append(dict(t=t['id'],core=' '.join(L),q=' '.join(q),obj=e['lex'][-1] if e['lex'] else '',num=' '.join(e['num'])))
cc=C(c['core'] for c in cores); ctabs=collections.defaultdict(set)
for c in cores: ctabs[c['core']].add(c['t'])
R['n_core_strings']=len(cores); R['distinct']=len(cc)
R['core_hapax_rate']=sum(1 for v in cc.values() if v==1)/len(cc)
# does M388 precede more 'name-like' (unique) strings?
def hap(group):
    g=[c for c in cores if c['q']==group] if group is not None else cores
    return len(g), (sum(1 for c in g if cc[c['core']]==1)/max(1,len(g))), float(np.mean([len(c['core'].split()) for c in g])) if g else 0
R['by_qualifier(n, hapax_rate, mean_len)']={q:hap(q) for q in ['','M388','M305 M388','M124','M305']}
# recurring candidate names across tablets
rec=[(k,v,len(ctabs[k])) for k,v in cc.items() if len(ctabs[k])>=2]
rec.sort(key=lambda x:(-x[2],-x[1]))
R['recurring_cores_multi_tablet']=len(rec); R['top_recurring']=rec[:25]
with open('stats/candidate_name_strings.tsv','w') as f:
    f.write('core\tcount\tn_tablets\ttablets\tqualifiers\n')
    for k,v,n in rec:
        qs=C(c['q'] for c in cores if c['core']==k)
        f.write(f"{k}\t{v}\t{n}\t{' '.join(sorted(ctabs[k]))}\t{dict(qs)}\n")
# prosopographic graph: link tablets sharing a core of len>=3 (or len 2 with each sign rare)
edges=set()
for k,v,n in rec:
    if len(k.split())>=3 and n<=8:
        for a,b in itertools.combinations(sorted(ctabs[k]),2): edges.add((a,b,k))
pairs={(a,b) for a,b,_ in edges}
def pub(t): 
    d=(cat.get(t,{}).get('designation') or '').split(',')[0].strip(); return d
def same(f,P): return sum(1 for a,b in P if f(a)==f(b) and f(a))/max(1,len(P))
ids=[t['id'] for t in tabs if t['entries']]
random.seed(0); rnd=set()
while len(rnd)<5000:
    a,b=random.sample(ids,2); rnd.add(tuple(sorted((a,b))))
fh=lambda t:tid_hdr.get(t,''); fp=lambda t:cat.get(t,{}).get('provenience','')
R['graph_edges(tablet pairs)']=len(pairs)
R['same_header_linked_vs_random']=(round(same(fh,pairs),3),round(same(fh,rnd),3))
R['same_publication_volume_linked_vs_random']=(round(same(pub,pairs),3),round(same(pub,rnd),3))
R['same_provenience_linked_vs_random']=(round(same(fp,pairs),3),round(same(fp,rnd),3))
# connected components
par={}
def f_(x):
    par.setdefault(x,x)
    while par[x]!=x: par[x]=par[par[x]];x=par[x]
    return x
for a,b in pairs: par[f_(a)]=f_(b)
comp=collections.defaultdict(set)
for a,b in pairs: comp[f_(a)]|={a,b}
cs=sorted(comp.values(),key=len,reverse=True)
R['components_sizes']=[len(c) for c in cs][:15]
with open('stats/prosopography_edges.tsv','w') as f:
    f.write('tabA\tdesigA\ttabB\tdesigB\tshared_core\theaderA\theaderB\n')
    for a,b,k in sorted(edges): f.write(f"{a}\t{cat[a]['designation']}\t{b}\t{cat[b]['designation']}\t{k}\t{tid_hdr[a]}\t{tid_hdr[b]}\n")
# ---- Kober-like alternation: same core prefix, different last sign (inside cores)
pref=collections.defaultdict(C)
for k in cc:
    s=k.split()
    if len(s)>=3: pref[' '.join(s[:-1])][s[-1]]+=cc[k]
alt=[(p,dict(v)) for p,v in pref.items() if len(v)>=2]
alt.sort(key=lambda x:-sum(x[1].values()))
R['shared_stem_alternating_final']=alt[:15]
suf=C(); 
for p,v in alt:
    for s in v: suf[s]+=1
R['most_frequent_alternating_finals']=suf.most_common(12)
json.dump(R,open('stats/names_prosopography_summary.json','w'),indent=1,default=str)
for k,v in R.items(): print(k,':',v)
