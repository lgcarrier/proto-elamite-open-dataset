import json,re
from common import *
atf=open('raw/proto_elamite.atf').read()
gapfree={}
for blk in re.split(r'\n(?=&P)',atf):
    m=re.match(r'&(P\d+)',blk)
    if m: gapfree[m.group(1)]=not re.search(r'^\$ .*(broken|missing)',blk.split('@reverse')[0],re.M)
R=json.load(open('pass3/restorations_raw.json'))
out=[]
seen=set()
for r in R:
    k=(r['t'],r['entry'])
    if not gapfree.get(r['t']): continue
    # written partial value must not exceed restored value in that system
    wv=(values(r['written'].split()) or {}).get(r['system']) if r['written']!='[...]' else 0
    if wv is not None and wv>r['restored_value']+1e-9: continue
    out.append(dict(r,status='tentative (category total, obverse has no recorded gaps)',written_partial_value=wv))
# herd-rule restorations (pass 2 rules: M106 = headcount; M106~a = headcount/30 C; reverse totals)
herd=[
 dict(desig='MDP 17, 097',entry='6.a2 M362~a',written='[...]',restored='13 (1(N14) 3(N01))',basis='reverse 1.a2 M362~a = 13 and 6.a2 is the only M362~a line; also 3+13 = M106 16',status='confirmed by two independent checks'),
 dict(desig='MDP 17, 097',entry='7.c (M106 slot)',written='[...]',restored='M106 11',basis='headcount 11 (7.a); obverse M106 sum 28 + 11 + 3 = reverse total 42',status='tentative (rule + total agree)'),
 dict(desig='MDP 17, 097',entry='12.c (M106 slot)',written='[...]',restored='M106 3',basis='headcount 3 (12.a); same total check',status='tentative (rule + total agree)'),
 dict(desig='MDP 17, 097',entry='14.c',written='[...]',restored='not M106 (M106~a or empty)',basis='M106 total 42 already exhausted by rows 6-12',status='tentative'),
 dict(desig='MDP 17, 097',entry='9.a (headcount)',written='[...]',restored='2 animals',basis='M106 = 2 (9.c) under M106 = headcount rule',status='speculative (rule only)'),
 dict(desig='MDP 17, 085',entry='8.a (headcount)',written='[...]',restored='3 animals',basis='M106 = 3 (8.c) under M106 = headcount rule',status='speculative (rule only)'),
 dict(desig='MDP 17, 085',entry='3.c (M106~a)',written='[...]',restored='1(N39B) = 6/30',basis='headcount 6 (3.a) x 1 N30C',status='speculative (rule only)'),
 dict(desig='MDP 17, 085',entry='13.c (M106)',written='[...]',restored='M106 5',basis='headcount 4 M362 + 1 M367~a (13.a1-a2)',status='speculative (rule only)'),
 dict(desig='MDP 17, 085',entry='2.a (headcount)',written='n(N01)',restored='12 (if 12.b value belongs to the M106~a column) or 17 (if not)',basis='reverse M106~a total 1(N01) 1(N39B) 1(N24) = 39/30; known M106~a rows 3-6 = 6+5+8+3 = 22 heads',status='speculative (two alternatives)'),
]
json.dump(dict(category_total=out,herd_rule=herd),open('pass3/restorations.json','w'),indent=1,default=str)
print(len(out),'category-total restorations on gap-free obverses')
for r in out: print(r['desig'],r['sign'],r['entry'],'written',r['written'],'->',r['restored_value'],r['system'],'| total',r['total'])
