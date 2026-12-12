import json,re,collections
from fractions import Fraction
from common import *
C=collections.Counter
AN={'M362','M367','M346','M006'}
def is_animal(e):
    for s in e['lex']:
        if s in BAD: continue
        if base(s) in AN: return s
    return None
def headval(e):
    v=values(e['num']) if e['num'] and not e['broken'] else None
    if not v: return None
    for f in ('B','S','D'):
        if f in v: return v[f]
    return None
blocks=[]
for t in tabs:
    E=[e for e in t['entries'] if e['surface']=='obverse' and not e['header']]
    rowkey=lambda e: re.match(r"(\d+)",e['line']).group(1) if re.match(r"\d+\.[a-z]",e['line']) else None
    lettered=any(rowkey(e) for e in E)
    cur=None
    for e in E:
        a=is_animal(e)
        newblock = (rowkey(e)!=(cur['row'] if cur else None)) if lettered else (a is not None and not (cur and cur['products']==[] and a))
        if lettered and rowkey(e) is None: newblock=a is not None
        if newblock or cur is None:
            if cur: blocks.append(cur)
            cur=dict(t=t['id'],desig=t['designation'],row=rowkey(e) if lettered else None,animals=[],products=[])
        if a: cur['animals'].append((a,headval(e),e['line']))
        else:
            ls=last_sign(e)
            if ls and e['num']: cur['products'].append((ls,e['num'],e['broken'],e['line']))
    if cur: blocks.append(cur)
blocks=[b for b in blocks if b['animals'] and b['products']]
recs=[]
for b in blocks:
    adults_f=sum(v for s,v,_ in b['animals'] if base(s)=='M362' and '~a' not in s and v is not None)
    known=all(v is not None for s,v,_ in b['animals'])
    total=sum(v for s,v,_ in b['animals'] if v is not None) if known else None
    adults=sum(v for s,v,_ in b['animals'] if v is not None and not re.search(r'~a|@g',s)) if known else None
    first=b['animals'][0][1]
    for p,num,br,line in b['products']:
        if br: continue
        v=values(num)
        if not v: continue
        val=v['C'] if ('C' in v and len(v)==1) else (v.get('B') if 'B' in v else v.get('C'))
        sysn='C' if ('C' in v and len(v)==1) else ('int' if 'B' in v else 'C?')
        if val is None: continue
        recs.append(dict(desig=b['desig'],row=b['row'],product=p,value=val,sys=sysn,first_head=first,total_head=total,adults=adults,adult_females=adults_f or None,animals=[s for s,_,_ in b['animals']],line=line))
json.dump(recs,open('pass3/yield_records.json','w'),indent=0)
summ={}
for p in sorted({r['product'] for r in recs}):
    R=[r for r in recs if r['product']==p]
    if len(R)<3: continue
    out={}
    for denom in ['first_head','total_head','adult_females']:
        rat=C()
        n=0
        for r in R:
            d=r[denom]
            if not d: continue
            n+=1; rat[str(Fraction(r['value']/d).limit_denominator(240))]+=1
        if n: out[denom]=dict(n=n,top=rat.most_common(3),share_top=round(rat.most_common(1)[0][1]/n,2))
    vals=C(str(Fraction(r['value']).limit_denominator(240)) for r in R)
    out['value_mode']=dict(n=len(R),top=vals.most_common(3),share=round(vals.most_common(1)[0][1]/len(R),2))
    out['tablets']=len({r['desig'] for r in R})
    summ[p]=out
json.dump(summ,open('pass3/yield_summary.json','w'),indent=1)
for p,o in sorted(summ.items(),key=lambda x:-x[1]['value_mode']['n']):
    print(p,o['tablets'],'tabs |',{k:(v['n'],v['top'][:2],v.get('share_top',v.get('share'))) for k,v in o.items() if isinstance(v,dict)})
