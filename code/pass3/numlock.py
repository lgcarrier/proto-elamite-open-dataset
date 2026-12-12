import json,collections,re
from common import *
from scipy.stats import fisher_exact
C=collections.Counter
B=json.load(open('pass3/category_totals.json')); A=json.load(open('pass3/grand_totals.json'))
rows=json.load(open('pass2/entry_systems.json'))
key={(r['t'],r['i']):r for r in rows}
lock={}  # (t,i)-> set of allowed families
EV=collections.defaultdict(set)  # (t,i)-> checksum ids that locked it
def add(t,idxs,fams,cid=None):
    for i in idxs:
        if cid: EV[(t,i)].add(cid)
        lock[(t,i)]=lock.get((t,i),set(fams))&set(fams) if (t,i) in lock else set(fams)
for r in B:
    if r['balanced']: add(r['t'],r['members']+[r['rev_index']],r['systems'],'CS-B-%s-%d'%(r['t'],r['rev_index']))
for r in A:
    fams=sorted({f for f,_ in r['solutions']})
    if r['full'] and r['n_solutions']<=3:
        idx=[i for c in r['cats'] for i in r['groups'][c]]; add(r['t'],idx,r['full'],'CS-A-%s-%d'%(r['t'],r['rev_index']))
    elif r['n_solutions']==1:
        f,sol=r['solutions'][0]; idx=[i for c in sol for i in r['groups'][c]]; add(r['t'],idx,[f],'CS-A-%s-%d'%(r['t'],r['rev_index']))
# propagate within tablet: same final sign
tabs_by={t['id']:t for t in tabs}
prop={}
for (t,i),fams in list(lock.items()):
    ls=last_sign(tabs_by[t]['entries'][i])
    for j,e in enumerate(tabs_by[t]['entries']):
        if (t,j) in lock or not e['num'] or last_sign(e)!=ls: continue
        v=values(e['num'])
        if v and set(v)&fams: prop[(t,j)]=set(v)&fams; EV[(t,j)]|=EV[(t,i)]
lock2=dict(lock); lock2.update(prop)
amb=[r for r in rows if r['sys']=='AMB']
res=C()
for r in amb:
    L=lock2.get((r['t'],r['i']))
    if not L: continue
    cand=set(r['cands'])&L
    if len(cand)==1: res['fully_resolved']+=1
    elif 'C' in r['cands'] and 'C' not in cand and cand: res['C_excluded_only (N14=10 locked)']+=1
    elif cand: res['no_change']+=1
S={'entries_locked_by_totals':len(lock),'plus_within_tablet_propagation':len(prop),'pass2_ambiguous':len(amb),'gain_on_pass2_ambiguous':dict(res)}
# also: entries labelled by pass2 stage 3 (corpus majority) that totals contradict
contra=[(r['t'],r['i'],r['sys'],sorted(lock2[(r['t'],r['i'])])) for r in rows if r['how'] in('corpus-object','tablet-object') and (r['t'],r['i']) in lock2 and r['sys'] not in lock2[(r['t'],r['i'])]]
S['pass2_inferred_labels_contradicted_by_totals']=len(contra); S['contradicted_examples']=[(cat[t]['designation'],i,s,l) for t,i,s,l in contra[:10]]
S['pass2_inferred_labels_confirmed_by_totals']=sum(1 for r in rows if r['how'] in('corpus-object','tablet-object') and (r['t'],r['i']) in lock2 and r['sys'] in lock2[(r['t'],r['i'])])
# variant scan with new labels (unique + total-locked single family)
def lab(r):
    if r['how']=='unique': return r['sys']
    L=lock2.get((r['t'],r['i']))
    if L:
        cand=set(r['cands'])&L
        if len(cand)==1: return next(iter(cand))
        if cand and 'C' not in cand: return 'nonC'
    return None
by=collections.defaultdict(lambda: collections.defaultdict(C))
for r in rows:
    l=lab(r)
    if l and r['last'] and not r['hdr']: by[base(r['last'])][r['last']]['C' if l=='C' else 'nonC']+=1
out=[]
for b,vs in by.items():
    vs={v:c for v,c in vs.items() if sum(c.values())>=4}
    vv=list(vs)
    for x in range(len(vv)):
        for y in range(x+1,len(vv)):
            a,c=vs[vv[x]],vs[vv[y]]
            p=fisher_exact([[a['C'],a['nonC']],[c['C'],c['nonC']]])[1]; out.append((p,vv[x],dict(a),vv[y],dict(c)))
out.sort(key=lambda z:z[0]); m=len(out)
S['variant_scan_C_vs_nonC_top']=[(round(p,5),min(1,round(p*m/(k+1),4)),a,ca,b,cb) for k,(p,a,ca,b,cb) in enumerate(out[:10])]
S['n_label_newly_available_for_scan']=sum(1 for r in rows if r['how']!='unique' and lab(r))
json.dump(S,open('pass3/numeral_lock_summary.json','w'),indent=1,default=str)
json.dump([dict(t=t,i=i,families=sorted(f),source='checksum' if (t,i) in lock else 'propagation',checksum_ids=sorted(EV[(t,i)])) for (t,i),f in lock2.items()],open('pass3/numeral_lock_entries.json','w'),indent=0)
for k,v in S.items(): print(k,':',v)
