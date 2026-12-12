#!/usr/bin/env python3
"""Pass 4b: which obverse categories (grouped by final sign) does each reverse total sum?
Exhaustive subset-sum over category sums, per numeral family, on gap-free tablets whose numeric obverse entries are all intact.
Null: the same search with the total replaced by every total from other tablets (shuffled-total null)."""
import os, sys, re, json, itertools, collections, random, math
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get('P4WORK', HERE + '/work'); sys.path.insert(0, WORK + '/pass3')
from common import *
exec(open(HERE + '/totals4.py').read().split('# ---------- 1. build tests')[0].split('from common import *')[1])  # GAPFREE, V, lexs, eq
C = collections.Counter
MAXCAT = 14
recs = []
for t in tabs:
    ents = t['entries']
    ob = [(i, e) for i, e in enumerate(ents) if e['surface'] == 'obverse' and not e['header'] and e['num']]
    rv = [(i, e) for i, e in enumerate(ents) if e['surface'] in REV and e['num'] and e['num'] != ['1(N34)']]
    if len(ob) < 2 or not rv or not GAPFREE.get(t['id'], True): continue
    if any(V(e) is None for i, e in ob): continue
    groups = collections.defaultdict(list)
    for i, e in ob: groups[last_sign(e) or '?'].append(i)
    cats = sorted(groups)
    if len(cats) < 2 or len(cats) > MAXCAT: continue
    catval = {f: {} for f in 'SDBC'}
    for f in 'SDBC':
        for c in cats:
            vs = [V(ents[i]).get(f) for i in groups[c]]
            catval[f][c] = None if None in vs else sum(vs)
    for ri, r in rv:
        if re.match(r"^\d+'?\.[a-z]", r['line']): continue
        T = V(r)
        if not T: continue
        L = lexs(r); X = L[-1] if L else None
        recs.append(dict(t=t['id'], desig=t['designation'], rev_index=ri, tag=X, rev_signs=L, total=' '.join(r['num']), T=T,
                         cats=cats, groups={c: groups[c] for c in cats}, catval=catval, n_rev_totals=len(rv)))
def solve(catval, cats, T):
    sols = set()
    for f, tv in T.items():
        if tv <= 0: continue
        valid = [c for c in cats if catval[f][c] is not None]
        for k in range(1, len(valid) + 1):
            for sub in itertools.combinations(valid, k):
                if eq(sum(catval[f][c] for c in sub), tv): sols.add(tuple(sub))
    return sols
pool = [(r['t'], r['T']) for r in recs]
for r in recs:
    sols = solve(r['catval'], r['cats'], r['T'])
    r['solutions'] = sorted(map(list, sols)); r['n_solutions'] = len(sols)
    r['unique'] = len(sols) == 1
    r['solution'] = list(next(iter(sols))) if len(sols) == 1 else None
    any_hit = uniq_hit = n = 0
    for tid, T in pool:
        if tid == r['t']: continue
        n += 1; s = solve(r['catval'], r['cats'], T)
        any_hit += bool(s); uniq_hit += len(s) == 1
    r['p_null_any'] = any_hit / n; r['p_null_unique'] = uniq_hit / n
    if r['unique']:
        sol = set(r['solution'])
        r['tag_category_included'] = (r['tag'] in sol) if r['tag'] else None
        r['included'] = sorted(sol); r['excluded'] = sorted(set(r['cats']) - sol)
    del r['catval']
json.dump(recs, open(HERE + '/results/subset_totals.json', 'w'), indent=0)
n = len(recs); a = sum(r['n_solutions'] > 0 for r in recs); u = sum(r['unique'] for r in recs)
print('totals searched', n, 'tablets', len({r['t'] for r in recs}))
print('>=1 solution', a, 'null expected', round(sum(r['p_null_any'] for r in recs), 1))
print('unique solution', u, 'null expected', round(sum(r['p_null_unique'] for r in recs), 1))
for r in recs:
    if r['unique'] and r['solution'] != [r['tag']]:
        print(r['t'], r['desig'], 'tag', r['tag'], 'total', r['total'], 'INCLUDED', r['included'], 'EXCLUDED', r['excluded'], 'p_null_unique', round(r['p_null_unique'], 3))
