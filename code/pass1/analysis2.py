import json,re,math,random,collections,itertools
import numpy as np
from sklearn.cluster import AgglomerativeClustering
C=collections.Counter
tabs=json.load(open('corpus_clean.json')); cat=json.load(open('raw/pe_catalogue.json'))
base=lambda s:re.sub(r'~\w+','',s) if not s.startswith('|') else s
BAD={'[...]','x','X'}
CAPN=re.compile(r'\((N(39|30|24|28|29|26|27)\w*)\)')
ns=lambda nt:'NONE' if not nt else ('C' if CAPN.search(' '.join(nt)) else 'SDB')
E_=[]
for t in tabs:
    hdr=' '.join(next((e['lex'] for e in t['entries'] if e['header']),[]))
    for e in t['entries']:
        E_.append(dict(t=t['id'],hdr=hdr,ish=e['header'],surf=e['surface'],lex=e['lex'],num=e['num'],ns=ns(e['num']),ok=not any(s in BAD for s in e['lex']) and not e['broken']))
R={}
# ---------- F: what predicts numeral system: final vs initial sign
def MI(pairs):
    n=len(pairs);a=C(x for x,_ in pairs);b=C(y for _,y in pairs);ab=C(pairs)
    return sum(v/n*math.log2(v*n/(a[x]*b[y])) for (x,y),v in ab.items())
def Hc(c):
    n=sum(c.values());return -sum(v/n*math.log2(v/n) for v in c.values())
multi=[e for e in E_ if e['ok'] and len(e['lex'])>=2 and e['ns']!='NONE' and not e['ish']]
fin=[(base(e['lex'][-1]),e['ns']) for e in multi]; ini=[(base(e['lex'][0]),e['ns']) for e in multi]
# control for vocabulary-size bias: permutation baseline
def permMI(pairs,k=20):
    xs=[x for x,_ in pairs];ys=[y for _,y in pairs];o=[]
    for i in range(k): random.seed(i);random.shuffle(ys);o.append(MI(list(zip(xs,ys))))
    return float(np.mean(o))
R['numsys_entropy_bits']=Hc(C(e['ns'] for e in multi)); R['n_multi_entries_with_num']=len(multi)
R['MI_final_sign_vs_numsys']=MI(fin); R['MI_final_perm']=permMI(fin)
R['MI_initial_sign_vs_numsys']=MI(ini); R['MI_initial_perm']=permMI(ini)
# ---------- A: PPMI context embeddings
seqs=[]
for e in E_:
    if not e['lex']: continue
    L=[s for s in e['lex']]
    seqs.append((['<H>' if e['ish'] else '<s>']+L+['<N_'+e['ns']+'>'],e['t']))
freq=C(s for L,_ in seqs for s in L[1:-1] if s not in BAD)
V=[s for s,c in freq.items() if c>=12]; vi={s:i for i,s in enumerate(V)}
feats={};rows=collections.defaultdict(C)
for L,_ in seqs:
    for j in range(1,len(L)-1):
        s=L[j]
        if s not in vi: continue
        for d,lab in((-1,'L'),(1,'R')):
            c=L[j+d]; c='X' if c in BAD else (c if freq.get(c,0)>=5 or c.startswith('<') else 'RARE')
            rows[s][lab+':'+c]+=1
        rows[s]['POS:'+('first' if j==1 else '')+('last' if j==len(L)-2 else '')]+=1
F=sorted({f for r in rows.values() for f in r}); fi={f:i for i,f in enumerate(F)}
M=np.zeros((len(V),len(F)))
for s,r in rows.items():
    for f,c in r.items(): M[vi[s],fi[f]]=c
tot=M.sum(); pr=M.sum(1,keepdims=True)/tot; pc=(M.sum(0,keepdims=True)/tot)**0.75; pc/=pc.sum()
with np.errstate(divide='ignore'): P=np.maximum(np.log((M/tot)/(pr*pc)),0)
P[~np.isfinite(P)]=0
U,S,Vt=np.linalg.svd(P,full_matrices=False); k=30
Emb=U[:,:k]*S[:k]; Emb/=np.linalg.norm(Emb,axis=1,keepdims=True)+1e-9
np.save('stats/emb.npy',Emb); json.dump(V,open('stats/emb_vocab.json','w'))
sim=Emb@Emb.T
nn={}
for s in ['M388','M124','M288','M297','M346','M218','M371','M157','M305','M054','M387','M066','M009','M004','M347','M376','M056~f','M003~b']:
    if s in vi:
        i=vi[s]; o=np.argsort(-sim[i])[1:9]; nn[s]=[(V[j],round(float(sim[i,j]),2)) for j in o]
R['nearest_neighbors']=nn
cl=AgglomerativeClustering(n_clusters=25,metric='cosine',linkage='average').fit(Emb).labels_
clus=collections.defaultdict(list)
for s,c in zip(V,cl): clus[int(c)].append((freq[s],s))
with open('stats/clusters_ppmi_svd.tsv','w') as f:
    for c,m in sorted(clus.items(),key=lambda x:-sum(a for a,_ in x[1])):
        f.write(f'{c}\t{len(m)}\t'+' '.join(s for _,s in sorted(m,reverse=True))+'\n')
# ---------- B: substitution frames (variants kept)
frames=collections.defaultdict(set); frame_tabs=collections.defaultdict(set)
for e in E_:
    L=e['lex']
    if not e['ok'] or len(L)<3: continue
    for j in range(len(L)):
        fr=tuple(L[:j])+('_',)+tuple(L[j+1:]); frames[fr].add(L[j]); frame_tabs[fr].add(e['t'])
pairf=collections.defaultdict(list)
for fr,fill in frames.items():
    if len(fill)<2: continue
    for a,b in itertools.combinations(sorted(fill),2): pairf[(a,b)].append(' '.join(fr))
subs=[]
for (a,b),frs in pairf.items():
    subs.append(dict(a=a,b=b,n_frames=len(frs),same_base=base(a)==base(b),
        cos=round(float(sim[vi[a],vi[b]]),2) if a in vi and b in vi else None,frames=frs[:4]))
subs.sort(key=lambda d:-d['n_frames'])
json.dump(subs,open('stats/substitution_pairs.json','w'),indent=0)
R['subst_pairs_total']=len(subs); R['subst_pairs_same_base']=sum(d['same_base'] for d in subs)
R['subst_top']=[(d['a'],d['b'],d['n_frames'],d['same_base'],d['frames'][:2]) for d in subs[:25]]
# variant-pair contextual similarity vs random same-frequency pairs
vp=[(a,b) for a in V for b in V if a<b and base(a)==base(b)]
rp=[]; random.seed(1)
for _ in range(2000):
    a,b=random.sample(V,2); 
    if base(a)!=base(b): rp.append(sim[vi[a],vi[b]])
R['variant_pair_cos_mean']=float(np.mean([sim[vi[a],vi[b]] for a,b in vp])) if vp else None
R['n_variant_pairs']=len(vp); R['random_pair_cos_mean']=float(np.mean(rp))
R['variant_pairs_low_cos']=sorted([(a,b,round(float(sim[vi[a],vi[b]]),2),freq[a],freq[b]) for a,b in vp],key=lambda x:x[2])[:12]
R['variant_pairs_high_cos']=sorted([(a,b,round(float(sim[vi[a],vi[b]]),2),freq[a],freq[b]) for a,b in vp],key=lambda x:-x[2])[:12]
json.dump(R,open('stats/patterns_summary.json','w'),indent=1,default=str)
for k_,v in R.items(): print(k_,':',v)
