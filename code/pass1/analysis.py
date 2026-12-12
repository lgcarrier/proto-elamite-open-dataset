import json,re,math,random,collections
import numpy as np
C=collections.Counter
tabs=json.load(open('corpus_clean.json'))
base=lambda s:re.sub(r'~\w+','',s) if not s.startswith('|') else s
BAD={'[...]','x','X'}
CAPN=re.compile(r'\((N(39|30|24|28|29|26|27)\w*)\)')
def numsys(nt):
    if not nt: return 'NONE'
    j=' '.join(nt)
    if CAPN.search(j): return 'C'
    return 'SDB'   # sexagesimal/decimal/bisexagesimal ambiguous count
# entries: clean (no broken) lexical sequences
E_=[]
for t in tabs:
    for i,e in enumerate(t['entries']):
        lex=[s for s in e['lex']]
        E_.append(dict(t=t['id'],prov=t['provenience'] or '',surf=e['surface'],hdr=e['header'],lex=lex,num=e['num'],ns=numsys(e['num']),ok=not any(s in BAD for s in lex) and not e['broken'],idx=i))
out=lambda name:open('stats/'+name,'w')
# 1 freq
allv=C(s for e in E_ for s in e['lex'] if s not in BAD); allb=C(base(s) for e in E_ for s in e['lex'] if s not in BAD)
with out('sign_freq.tsv') as f:
    f.write('sign\tcount_base_collapsed\n')
    for s,c in allb.most_common(): f.write(f'{s}\t{c}\n')
with out('sign_freq_variants.tsv') as f:
    for s,c in allv.most_common(): f.write(f'{s}\t{c}\n')
R={}
def H(c):
    n=sum(c.values()); return -sum(v/n*math.log2(v/n) for v in c.values())
R['unigram_entropy_variants']=H(allv); R['unigram_entropy_base']=H(allb)
R['tokens']=sum(allv.values()); R['types_variants']=len(allv); R['types_base']=len(allb)
R['hapax_variants']=sum(1 for v in allv.values() if v==1)
R['top10_coverage_base']=sum(c for _,c in allb.most_common(10))/sum(allb.values())
# 2 conditional entropy within entries + shuffle test
seqs=[[base(s) for s in e['lex']] for e in E_ if e['ok'] and len(e['lex'])>=2]
def condH(seqs,rev=False):
    big=C();uni=C()
    for s in seqs:
        s=['<s>']+(s[::-1] if rev else s)+['</s>']
        for a,b in zip(s,s[1:]): big[(a,b)]+=1; uni[a]+=1
    n=sum(big.values()); return -sum(v/n*math.log2(v/uni[a]) for (a,b),v in big.items())
R['condH_LR']=condH(seqs); R['condH_RL']=condH(seqs,True)
sh=[]
for k in range(10):
    random.seed(k); ss=[random.sample(s,len(s)) for s in seqs]; sh.append(condH(ss))
R['condH_shuffled_within_entry_mean']=float(np.mean(sh)); R['condH_shuffled_sd']=float(np.std(sh))
R['multi_sign_entries']=len(seqs)
# 3 positional
pos=collections.defaultdict(C)
for e in E_:
    L=[base(s) for s in e['lex'] if s not in BAD]
    if not L: continue
    for j,s in enumerate(L):
        p=pos[s]; p['n']+=1
        if e['hdr']: p['header']+=1
        if len(L)==1: p['solo']+=1
        else:
            if j==0: p['initial']+=1
            if j==len(L)-1: p['final']+=1
            if 0<j<len(L)-1: p['medial']+=1
        if j==len(L)-1 and e['num']: p['before_num']+=1
        p['sys_'+e['ns']]+=1
        if e['surf']=='reverse': p['reverse']+=1
with out('positional.tsv') as f:
    cols=['n','header','solo','initial','medial','final','before_num','sys_C','sys_SDB','sys_NONE','reverse']
    f.write('sign\t'+'\t'.join(cols)+'\tpct_initial_of_multi\tpct_final_of_multi\tpct_C\n')
    for s,p in sorted(pos.items(),key=lambda x:-x[1]['n']):
        if p['n']<15: continue
        m=p['initial']+p['medial']+p['final']-0
        multi=p['n']-p['solo']-p['header']*0
        mi=max(1,p['n']-p['solo'])
        f.write(s+'\t'+'\t'.join(str(p[c]) for c in cols)+f"\t{p['initial']/mi:.2f}\t{p['final']/mi:.2f}\t{p['sys_C']/max(1,p['sys_C']+p['sys_SDB']):.2f}\n")
# header inventory
hdr=C(' '.join(base(s) for s in e['lex']) for e in E_ if e['hdr'])
R['header_lines']=sum(hdr.values()); R['top_headers']=hdr.most_common(15)
# numeral systems
R['entry_numsys']=C(e['ns'] for e in E_)
# 4 ngrams (variants kept, within ok entries)
ng=collections.defaultdict(C); ngtabs=collections.defaultdict(set)
for e in E_:
    segs=[[]]
    for s in e['lex']:
        if s in BAD: segs.append([])
        else: segs[-1].append(s)
    for L in segs:
      for n in range(2,7):
        for j in range(len(L)-n+1):
            g=' '.join(L[j:j+n]); ng[n][g]+=1; ngtabs[g].add(e['t'])
with out('ngrams_repeated.tsv') as f:
    f.write('n\tngram\tcount\tn_tablets\n')
    for n in range(2,7):
        for g,c in ng[n].most_common():
            if c<3: break
            f.write(f'{n}\t{g}\t{c}\t{len(ngtabs[g])}\n')
R['repeated_ngrams_ge3']={n:sum(1 for c in ng[n].values() if c>=3) for n in range(2,7)}
R['top_bigrams']=ng[2].most_common(12); R['top_trigrams']=ng[3].most_common(10)
json.dump(R,open('stats/baseline_summary.json','w'),indent=1,default=str)
for k,v in R.items(): print(k,':',v)
