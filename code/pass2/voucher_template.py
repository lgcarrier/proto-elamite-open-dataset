import json,re,collections,csv
tabs=json.load(open('corpus_clean.json')); cat=json.load(open('raw/pe_catalogue.json'))
atf=open('raw/proto_elamite.atf').read()
seals={}
for blk in re.split(r'\n(?=&P)',atf):
    m=re.match(r'&(P\d+)',blk)
    if m: seals[m.group(1)]=sorted(set(re.findall(r'PES\w+\??',blk)))
base=lambda s:re.sub(r'~\w+','',s)
def B(nt):
    T={'N01':1,'N14':10}; v=0
    for t in nt:
        m=re.match(r'(\d+)\((N\w+)\)',t)
        if not m or m.group(2) not in T: return None
        v+=int(m.group(1))*T[m.group(2)]
    return v
def Cv(nt):
    T={'N01':1,'N14':6,'N39B':.2,'N24':.1,'N30C':1/30,'N30D':1/60,'N39C':1/120}; v=0
    for t in nt:
        m=re.match(r'(\d+)\((N\w+)\)',t)
        if not m or m.group(2) not in T: return None
        v+=int(m.group(1))*T[m.group(2)]
    return v
rows=[]
for t in tabs:
    E=[e for e in t['entries'] if e['surface']=='obverse']
    for i in range(len(E)-1):
        a,b=E[i],E[i+1]
        L=[s for s in a['lex']]
        if len(L)>=2 and base(L[-1]) in('M388','M054') and b['lex'] and base(b['lex'][-1])=='M288' and len(b['lex'])==1:
            hdr=next((' '.join(e['lex']) for e in t['entries'] if e['header']),'')
            w=B(a['num']) if not a['broken'] else None; g=Cv(b['num']) if not b['broken'] else None
            top=[' '.join(e['num']) for e in t['entries'] if e['surface']=='top']
            sub=' '.join(E[i+2]['lex']) if i+2<len(E) else ''
            rows.append(dict(tab=t['id'],desig=t['designation'],header=hdr,slot=' '.join(L[:-1]),person=L[-1],workers=w,grain_C=g,ratio=round(g/w,3) if w and g is not None else None,next_line=sub,top=' '.join(top),seals=' '.join(seals.get(t['id'],[])),entry_index=i))
with open('pass2/voucher_template_rows.tsv','w') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0].keys()),delimiter='\t'); w.writeheader(); w.writerows(rows)
print(len(rows),'rows')
slot=collections.Counter(r['slot'] for r in rows); print(slot.most_common(25))
rat=collections.Counter(r['ratio'] for r in rows if r['ratio'] is not None); print('ratios',rat.most_common(10))
for s in ['M340','M387~c M387~c','M387~i M387~i']:
    print('==',s)
    for r in rows:
        if r['slot']==s: print(' ',r['desig'],'|hdr',r['header'],'|',r['person'],r['workers'],'->',r['grain_C'],'ratio',r['ratio'],'| next:',r['next_line'],'| top',r['top'],'|',r['seals'],'| idx',r['entry_index'])
