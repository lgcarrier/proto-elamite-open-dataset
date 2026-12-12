import re,json,collections
cat=json.load(open('raw/pe_catalogue.json'))
txt=open('raw/proto_elamite.atf',encoding='utf-8').read()
tabs=[]
NUM=re.compile(r'^(n|\d+)\((N\d+[A-Z]?)\)$')
def clean(t):
    t=t.replace('#','').replace('?','').replace('!','').replace('*','')
    t=t.replace('[','').replace(']','').replace('<','').replace('>','')
    return t
for blk in re.split(r'\n(?=&P)',txt):
    m=re.match(r'&(P\d{6})',blk)
    if not m: continue
    pid=m.group(1); surf='obverse'; col=None; entries=[]
    lines=blk.split('\n')
    for i,l in enumerate(lines):
        l=l.strip()
        if l.startswith('@'):
            k=l[1:].split()[0] if l[1:] else ''
            if k in('obverse','reverse','top','bottom','left','right','edge','seal','envelope'): surf=k
            if k=='column': col=l.split()[1] if len(l.split())>1 else None
            continue
        if l.startswith('# header') and entries: entries[-1]['header']=True; continue
        mm=re.match(r"^([0-9]+'?(?:\.[A-Za-z0-9]+'?)*)\.\s*(.*)$",l)
        if not mm: continue
        body=mm.group(2)
        body=re.sub(r'\[\.\.\.\]',' [...] ',body)
        if ',' in body: lex,num=body.split(',',1)
        else: lex,num=body,''
        lt=[];nt=[];broken=False
        for t in lex.split():
            if '...' in t: broken=True; lt.append('[...]'); continue
            c=clean(t)
            if not c: continue
            if NUM.match(c): nt.append(c); continue   # numerals written before any comma (e.g. lines '1. 1(N34)') belong to THIS entry
            lt.append(c)
        num_broken=False
        for t in num.split():
            if '...' in t: broken=True; num_broken=True; continue
            c=clean(t)
            if c: nt.append(c)
        damaged=('#' in body) or ('[' in body)
        entries.append(dict(line=mm.group(1),surface=surf,column=col,lex=lt,num=nt,broken=broken,num_broken=num_broken,damaged=damaged,header=False))
    c=cat.get(pid,{})
    tabs.append(dict(id=pid,designation=c.get('designation'),provenience=c.get('provenience'),entries=entries))
json.dump(tabs,open('corpus_clean.json','w'))
with open('corpus_entries.tsv','w') as f:
    f.write('tablet\tdesignation\tprovenience\tsurface\tline\theader\tbroken\tlex_signs\tnumerals\n')
    for t in tabs:
        for e in t['entries']:
            f.write('\t'.join([t['id'],t['designation'] or '',t['provenience'] or '',e['surface'],e['line'],str(int(e['header'])),str(int(e['broken'])),' '.join(e['lex']),' '.join(e['num'])])+'\n')
ntab=sum(1 for t in tabs if t['entries'])
lex=[s for t in tabs for e in t['entries'] for s in e['lex'] if s not in('[...]','x','X')]
num=[s for t in tabs for e in t['entries'] for s in e['num']]
base=lambda s:re.sub(r'~\w+','',s)
inv=collections.Counter(lex); invb=collections.Counter(base(s) for s in lex)
numsys=collections.Counter(NUM.match(s).group(2) for s in num if NUM.match(s))
st=dict(tablets_with_text=ntab,tablets_total=len(tabs),entries=sum(len(t['entries']) for t in tabs),
 lex_tokens=len(lex),numeral_tokens=len(num),sign_inventory_with_variants=len(inv),sign_inventory_base=len(invb),
 hapax_base=sum(1 for v in invb.values() if v==1),numeral_sign_types=len(numsys),
 headers=sum(e['header'] for t in tabs for e in t['entries']))
json.dump(st,open('corpus_stats.json','w'),indent=1);print(st)
print(numsys.most_common(40))
print(invb.most_common(40))
