import json,collections,random,re
from common import *
C=collections.Counter
atf=open('raw/proto_elamite.atf').read()
obv_gap={}
for blk in re.split(r'\n(?=&P)',atf):
    m=re.match(r'&(P\d+)',blk)
    if not m: continue
    ob=blk.split('@reverse')[0]
    obv_gap[m.group(1)]=bool(re.search(r'^\$ .*(broken|missing)',ob,re.M)) or '[...] ,' in ob
B=json.load(open('pass3/category_totals.json')); A=json.load(open('pass3/grand_totals.json'))
for r in B: r['obv_complete']=not obv_gap.get(r['t'],True)
chk=[r for r in B if r['balanced'] is not None and r['n_broken']==0]
comp=[r for r in chk if r['obv_complete']]
S={'typeB_checked_no_broken_members':len(chk),'typeB_balanced':sum(r['balanced'] for r in chk),
   'typeB_obverse_complete':len(comp),'typeB_complete_balanced':sum(r['balanced'] for r in comp)}
# null: random total from another record
def sums(r):
    out={}
    for f in ['S','D','B','C']:
        vs=[values(tabs_by[r['t']]['entries'][i]['num']) for i in r['members']]
        if all(v and f in v for v in vs): out[f]=sum(v[f] for v in vs)
    return out
tabs_by={t['id']:t for t in tabs}
tv=[values(r['total'].split()) or {} for r in comp]
random.seed(0); hits=0; trials=0
for k in range(200):
    for j,r in enumerate(comp):
        o=random.choice(tv); s=sums(r)
        trials+=1; hits+=any(abs(s[f]-o[f])<1e-6*max(1,o[f]) for f in s if f in o)
S['null_balance_rate_random_total']=round(hits/trials,4)
S['observed_balance_rate_complete']=round(S['typeB_complete_balanced']/max(1,len(comp)),4)
# ---- sign classification
sup=collections.defaultdict(C)
for r in B:
    if r['balanced']: sup[r['sign']]['category_total_balanced']+=1
    elif r['balanced'] is False and r['n_broken']==0 and r['obv_complete']: sup[r['sign']]['category_total_failed']+=1
for r in A:
    if r['full'] and r['n_solutions']<=3:   # full-sum balance under one system family (S/D/B ambiguity counts as one)
        fams={f for f in r['full']}
        if r['rev_sign']: sup[r['rev_sign']]['total_sign_of_full_balance']+=1
    elif r['n_solutions']==1:
        f,sol=r['solutions'][0]
        for c in r['cats']:
            if c=='?': continue
            sup[c]['included_unique_partial' if c in sol else 'excluded_unique_partial']+=1
# herd rows (pass 2 arithmetic, MDP 17 085/097): categories entering the M106 headcount
for s,n in [('M362',9),('M367~a',1),('M362~a',1)]: sup[s]['enters_M106_headcount']+=n
for s in ['M009','M206~g','M102~e','M309~a']: sup[s]['outside_M106_headcount(flat due/product)']+=9
rows=[]
for s,c in sup.items():
    summed=c['category_total_balanced']+c['total_sign_of_full_balance']+c['included_unique_partial']+c['enters_M106_headcount']
    outside=c['excluded_unique_partial']+c['outside_M106_headcount(flat due/product)']
    rows.append(dict(sign=s,summed_support=summed,outside_support=outside,failed_checks=c['category_total_failed'],detail=dict(c),gloss=gloss(s)))
rows.sort(key=lambda r:-(r['summed_support']+r['outside_support']))
json.dump(rows,open('pass3/sign_roles.json','w'),indent=1)
with open('pass3/sign_roles.tsv','w') as f:
    f.write('sign\tsummed_support\toutside_support\tfailed_category_checks\tgloss(published)\tdetail\n')
    for r in rows: f.write(f"{r['sign']}\t{r['summed_support']}\t{r['outside_support']}\t{r['failed_checks']}\t{r['gloss']}\t{r['detail']}\n")
json.dump(S,open('pass3/totals_summary.json','w'),indent=1)
print(S)
for r in rows[:30]: print(r['sign'],r['summed_support'],r['outside_support'],r['failed_checks'],'|',r['gloss'],'|',r['detail'])
