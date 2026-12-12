import json,re,collections
tabs={t['id']:t for t in json.load(open('corpus_clean.json'))}
def val(nt,sysn):
    T={'B':{'N01':1,'N14':10},'C':{'N01':1,'N14':6,'N39B':1/5,'N24':1/10,'N30C':1/30,'N30D':1/60,'N08A':.5}}[sysn]
    v=0
    for t in nt:
        m=re.match(r'(\d+)\((N\w+)\)',t)
        if not m or m.group(2) not in T: return None
        v+=int(m.group(1))*T[m.group(2)]
    return v
out=[]
for pid in ['P008283','P008295']:
    rows=collections.defaultdict(dict)
    for e in tabs[pid]['entries']:
        if e['surface']!='obverse': continue
        m=re.match(r'(\d+)\.([a-z])(\d?)',e['line'])
        if not m: continue
        r,slot,sub=m.groups(); rows[int(r)].setdefault(slot,[]).append(e)
    print('==',pid,tabs[pid]['designation'])
    print('row | animals(a: sum of all a-lines, B) | M106~a (C units, x30) | M106 (B) | flags')
    for r in sorted(rows):
        a=rows[r].get('a',[]); c=rows[r].get('c',[])
        an=[val(e['num'],'B') if not e['broken'] and e['num'] else None for e in a]
        animals=sum(an) if an and None not in an else None
        main=val(a[0]['num'],'B') if a and a[0]['num'] and not a[0]['broken'] else None
        ca=[(e['lex'],e['num'],e['broken'],e['damaged']) for e in c]
        s=''
        for lex,num,br,dm in ca:
            if br or not num: s+=f" {lex} broken"; continue
            if lex and lex[-1]=='M106~a': s+=f" M106~a={val(num,'C')*30:.2f}/30"
            elif lex and lex[-1]=='M106': s+=f" M106={val(num,'B')}"
        dmg=any(e['damaged'] for e in a)
        print(r,'| a-lines',[(e['lex'],e['num']) for e in a],'| animals',animals,'| first a-line',main,'|',s,'| a-damaged' if dmg else '')
