import json,re,collections,math
import numpy as np
from scipy.stats import chi2_contingency, fisher_exact
C=collections.Counter
tabs=json.load(open('corpus_clean.json'))
base=lambda s:re.sub(r'~\w+','',s) if not s.startswith('|') else s
BAD={'[...]','x','X'}
CAPN=re.compile(r'\((N(39|30|24|28|29|26|27)\w*)\)')
ns=lambda nt:'NONE' if not nt else ('C' if CAPN.search(' '.join(nt)) else 'SDB')
R={}
# reduplication
dbl=C(); tot=C(); dblctx=collections.defaultdict(C)
for t in tabs:
    for e in t['entries']:
        L=e['lex']
        for j,s in enumerate(L):
            if s in BAD: continue
            tot[s]+=1
            if j+1<len(L) and L[j+1]==s:
                dbl[s]+=1; dblctx[s]['initial' if j==0 else ('final' if j+2==len(L) else 'medial')]+=1
R['reduplicated_signs']=[(s,c,tot[s],dict(dblctx[s])) for s,c in dbl.most_common(20)]
# M387 variant profiles
prof={}
for t in tabs:
    for e in t['entries']:
        L=[s for s in e['lex']]
        for j,s in enumerate(L):
            if base(s)!='M387': continue
            p=prof.setdefault(s,C()); p['n']+=1
            if e['header']: p['header']+=1
            if len(L)==1: p['solo']+=1
            elif j==0: p['initial']+=1
            elif j==len(L)-1: p['final']+=1
            else: p['medial']+=1
            if (j+1<len(L) and L[j+1]==s) or (j>0 and L[j-1]==s): p['doubled']+=1
            if j+1<len(L) and base(L[j+1]) in('M054','M388','M124'): p['before_person_sign']+=1
            if j+1<len(L) and L[j+1] in('M218','M297','M263~b1'): p['before_'+L[j+1]]+=1
            p['sys_'+ns(e['num'])]+=1
R['M387_variant_profiles']={k:dict(v) for k,v in sorted(prof.items(),key=lambda x:-x[1]['n']) if v['n']>=8}
# variant-level numeral-system divergence within a base sign
byb=collections.defaultdict(lambda: collections.defaultdict(C))
for t in tabs:
    for e in t['entries']:
        if not e['lex'] or e['header']: continue
        s=e['lex'][-1]
        if s in BAD: continue
        sy=ns(e['num'])
        if sy=='NONE': continue
        byb[base(s)][s][sy]+=1
div=[]
for b,vs in byb.items():
    vs={v:c for v,c in vs.items() if sum(c.values())>=5}
    if len(vs)<2: continue
    tab=np.array([[c['C'],c['SDB']] for c in vs.values()])
    if (tab.sum(0)==0).any(): continue
    chi,p,_,_=chi2_contingency(tab)
    div.append((b,round(p,6),{v:dict(c) for v,c in vs.items()}))
div.sort(key=lambda x:x[1])
R['variant_numsys_divergence_(entry-final sign)']=div[:12]
# Susa vs plateau sites
site=lambda p:'Susa' if p and p.startswith('Susa') else ('other' if p else '?')
sc=collections.defaultdict(C)
for t in tabs:
    for e in t['entries']:
        for s in e['lex']:
            if s not in BAD: sc[site(t['provenience'])][base(s)]+=1
R['tokens_by_site']={k:sum(v.values()) for k,v in sc.items()}
o=sc['other'];S=sc['Susa'];no=sum(o.values());nS=sum(S.values())
over=[(s,o[s],S[s],round((o[s]/no)/((S[s]+.5)/nS),1)) for s in o if o[s]>=4]
over.sort(key=lambda x:-x[3]); R['plateau_overrepresented']=over[:12]
R['plateau_signs_absent_at_Susa']=[s for s,c in o.items() if S[s]==0 and c>=2]
json.dump(R,open('stats/variants_sites_summary.json','w'),indent=1,default=str)
for k,v in R.items(): print(k,':',v,'\n')
