#!/usr/bin/env python3
"""Pass 4c: domains, numeral-system profiles and per-sign roll-up."""
import os, sys, re, json, itertools, collections, random, math
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get('P4WORK', HERE + '/work'); sys.path.insert(0, WORK + '/pass3')
from common import *
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
C = collections.Counter
R = HERE + '/results'
ES = {(r['t'], r['i']): r for r in json.load(open('pass2/entry_systems.json'))}
def lexs(e): return [s for s in e['lex'] if s not in BAD]
def V(e): return values(e['num']) if (e['num'] and not e['broken']) else None
def ncls(e):
    v = V(e)
    if not v: return None
    if set(v) == {'C'}: return 'cap'
    return 'count'
HALF = lambda e: any('N08' in n for n in e['num'])
# ---------- anchor domains (signs glossed in open literature; see curated/signs_curated.json)
ANCH = {
 'herd': lambda s: base(s) in ('M346', 'M362', 'M367', 'M006') or base(s) in ('M106', 'M269'),
 'grain_ration': lambda s: base(s) == 'M288',
 'personnel': lambda s: base(s) in ('M388', 'M054', 'M124', 'M072') or s.startswith('|M370'),
 'bread_product': lambda s: base(s) == 'M297',
 'halves_M376': lambda s: base(s) == 'M376',
 'container_M036': lambda s: base(s) == 'M036' or s.startswith('|M036'),
}
tabdom = {}; docs = []; ids = []
for t in tabs:
    E = [e for e in t['entries'] if e['num'] and not e['header']]
    if len(E) < 3: continue
    fin = [last_sign(e) for e in E if last_sign(e)]
    allsg = [s for e in t['entries'] for s in lexs(e)]
    d = set()
    for k, f in ANCH.items():
        if sum(1 for s in allsg if f(s)) >= 1: d.add(k)
    if any(HALF(e) for e in E): d.add('halves_N08')
    capfrac = sum(ncls(e) == 'cap' for e in E) / len(E)
    tabdom[t['id']] = dict(domains=sorted(d), cap_frac=round(capfrac, 3), n_num_entries=len(E))
    feats = [re.sub(r'[|+()~@]', '_', s) for s in fin] + ['NC_' + (ncls(e) or 'x') for e in E] + (['HALF'] * sum(HALF(e) for e in E))
    docs.append(' '.join(feats)); ids.append(t['id'])
vec = TfidfVectorizer(token_pattern=r'\S+', min_df=3, sublinear_tf=True); X = vec.fit_transform(docs)
km = KMeans(n_clusters=12, n_init=20, random_state=0).fit(X)
voc = np.array(vec.get_feature_names_out())
clusters = []
for k in range(12):
    mem = [ids[i] for i in range(len(ids)) if km.labels_[i] == k]
    top = list(voc[np.argsort(-km.cluster_centers_[k])[:10]])
    dc = C(d for t in mem for d in tabdom[t]['domains'])
    clusters.append(dict(cluster=k, n=len(mem), top_features=top, anchor_domain_counts=dict(dc.most_common()),
        frac_no_anchor=round(sum(1 for t in mem if not tabdom[t]['domains']) / len(mem), 3), example_tablets=mem[:8]))
for t, l in zip(ids, km.labels_): tabdom[t]['cluster'] = int(l)
json.dump(clusters, open(R + '/domain_clusters.json', 'w'), indent=1)
json.dump(tabdom, open(R + '/tablet_domains.json', 'w'))
print('tablets with >=3 numeric entries', len(ids), 'no anchor domain', sum(1 for t in tabdom.values() if not t['domains']))
for c in clusters: print(c['cluster'], c['n'], 'noanchor', c['frac_no_anchor'], c['top_features'][:8], list(c['anchor_domain_counts'].items())[:4])

# ---------- numeral profile per final sign
prof = collections.defaultdict(lambda: dict(n=0, cap=0, count=0, half=0, sys=C(), vals=[], tablets=set(), dom=C(), rev=0))
for t in tabs:
    for i, e in enumerate(t['entries']):
        s = last_sign(e)
        if not s or not e['num'] or e['header']: continue
        p = prof[s]; p['n'] += 1; p['tablets'].add(t['id'])
        c = ncls(e); 
        if c: p[c] += 1
        if HALF(e): p['half'] += 1
        es = ES.get((t['id'], i)); 
        if es: p['sys'][es['sys']] += 1
        v = V(e)
        if v: p['vals'].append(min(v.values()))
        if e['surface'] in ('reverse', 'bottom', 'edge'): p['rev'] += 1
        for d in tabdom.get(t['id'], {}).get('domains', []): p['dom'][d] += 1
json.dump({s: dict(n=p['n'], n_tablets=len(p['tablets']), cap=p['cap'], count=p['count'], half=p['half'], sys=dict(p['sys']),
    median_value=float(np.median(p['vals'])) if p['vals'] else None, on_reverse=p['rev'], domains=dict(p['dom'].most_common(4)))
    for s, p in prof.items() if p['n'] >= 5}, open(R + '/numeral_profiles.json', 'w'), indent=0)
print('profiles', sum(1 for p in prof.values() if p['n'] >= 5))
