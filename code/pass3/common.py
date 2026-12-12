import sys,json,re,collections
import os; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,ROOT+'/accviz/code/convert'); os.chdir(ROOT)
import convert_susa as cs
tabs=json.load(open('corpus_clean.json')); cat=json.load(open('raw/pe_catalogue.json'))
FAM={'S':'S','D':'D','B':'B','B#':'B','C':'C','C#':'C',"C''":'C'}
MAXREP={}
for sysn,tab in cs.num_systems.items():
    vals=sorted(set(tab.values())); MAXREP[sysn]={}
    for n,v in tab.items():
        hi=[w for w in vals if w>v]; MAXREP[sysn][n]=round(hi[0]/v) if hi else 99
def norm(tok):
    m=re.match(r'^(n|\d+)\((N)0?(\d+)([A-Za-z]?)(@[a-z])?\)$',tok)
    if not m: return None
    cnt,_,num,suf,at=m.groups(); return cnt,'N%02d'%int(num)+suf.lower()+(at or '')
def values(nt):
    """dict family-> value for all systems where notation is valid (max-rep enforced); None if unparsable or n()"""
    toks=[norm(t) for t in nt]
    if not toks or any(t is None or t[0]=='n' for t in toks): return None
    out={}
    for sysn,tab in cs.num_systems.items():
        if all(n in tab and int(c)<MAXREP[sysn].get(n,99) for c,n in toks):
            v=sum(int(c)*tab[n] for c,n in toks); f=FAM[sysn]
            out.setdefault(f,v)
    return out
def outer(s):
    if s.startswith('|'): s=s.strip('|').split('+')[0]
    return s
def base(s): return re.sub(r'~\w+|@\w+','',outer(s))
BAD={'x','X','[...]'}
def last_sign(e):
    L=[s for s in e['lex'] if s not in BAD]
    return L[-1] if L else None
GLOSS={}  # glosses are curated in curated/signs_curated.json (open sources only); not used by the pipeline
def gloss(s): return GLOSS.get(s) or GLOSS.get(re.sub(r'~\w+$','',s) if s not in GLOSS else s,'')
