#!/usr/bin/env python3
"""Pass 4: extend the reverse-total (checksum) test to all commodity domains.
Uses the FIXED parser output (open-dataset/code/parse.py) in pass4/work (copied from a clean reproduce.sh run).
Outputs: pass4/results/*.json|tsv
"""
import os, sys, re, json, random, itertools, collections, math
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get('P4WORK', HERE + '/work'); sys.path.insert(0, WORK + '/pass3')
from common import *            # tabs, values, last_sign, base, BAD (chdir to work/)
C = collections.Counter
OUT = HERE + '/results'; os.makedirs(OUT, exist_ok=True)
random.seed(20261212)
def eq(a, b): return abs(a - b) < 1e-6 * max(1, abs(b))
REV = ('reverse', 'bottom', 'edge')

# ---------- obverse gap flag (same rule as build_dataset.py)
atf = open('raw/proto_elamite.atf', encoding='utf-8').read()
GAPFREE = {}
for blk in re.split(r'\n(?=&P)', atf):
    m = re.match(r'&(P\d{6})', blk)
    if not m: continue
    ob = blk.split('@reverse')[0]
    GAPFREE[m.group(1)] = not (bool(re.search(r'^\$ .*(broken|missing)', ob, re.M)) or '[...] ,' in ob)

ES = {(r['t'], r['i']): r for r in json.load(open('pass2/entry_systems.json'))}
def lexs(e): return [s for s in e['lex'] if s not in BAD]
def V(e): return values(e['num']) if (e['num'] and not e['broken']) else None

# ---------- 1. build tests
tests = []; NCONT = [0]
for t in tabs:
    ents = t['entries']
    ob = [(i, e) for i, e in enumerate(ents) if e['surface'] == 'obverse' and not e['header'] and e['num']]
    rv = [(i, e) for i, e in enumerate(ents) if e['surface'] in REV and e['num'] and e['num'] != ['1(N34)']]
    if not ob or not rv: continue
    for ri, r in rv:
        if re.match(r"^\d+'?\.[a-z]", r['line']):
            NCONT[0] += 1; continue   # sub-row label (e.g. '2.d'): the obverse list continues on the reverse, not a total
        L = lexs(r)
        X = L[-1] if L else '<untagged>'
        tv = V(r)
        def cls(v): return None if not v else ('cap' if set(v) == {'C'} else 'count')
        tc = cls(tv)
        sysmem = [i for i, e in ob if tc and cls(V(e)) == tc] if tv else []
        defs = {} if not L else {
          'last': [i for i, e in ob if last_sign(e) == X],
          'contains': [i for i, e in ob if X in lexs(e)],
          'base': [i for i, e in ob if last_sign(e) and base(last_sign(e)) == base(X)],
          # qualifier-aware variants (household / personnel lists write 'M370 X' for a sub-category)
          'last_noM370': [i for i, e in ob if last_sign(e) == X and not any(s.startswith('M370') for s in lexs(e)[:-1])] if 'M370' not in L else [],
          'last_withM370': [i for i, e in ob if last_sign(e) == X and any(s.startswith('M370') for s in lexs(e)[:-1])] if ('M370' in L[:-1]) else [],
          'exact': [i for i, e in ob if lexs(e) == L] if len(L) > 1 else [],
        }
        defs['system'] = sysmem   # all obverse entries written in the same notation class (capacity vs count) as the total
        seen = set()
        for kind, mem in defs.items():
            key = tuple(mem)
            if len(mem) < 2 or key in seen: continue
            seen.add(key)
            mv = [V(ents[i]) for i in mem]
            nb = sum(1 for v in mv if v is None)
            per = {}
            if tv and nb == 0:
                for f, T in tv.items():
                    vs = [v.get(f) for v in mv]
                    if None in vs: continue
                    per[f] = (sum(vs), T)
            ok = sorted(f for f, (s, T) in per.items() if eq(s, T))
            res = 'untestable' if not tv else ('inconclusive' if nb else ('pass' if ok else 'fail'))
            # 'covers all' = members are all numeric obverse entries (then it is also a grand total)
            tests.append(dict(t=t['id'], desig=t['designation'], kind=kind, sign=X, rev_index=ri, rev_signs=L,
                total=' '.join(r['num']), members=mem, n_members=len(mem), n_obverse_numeric=len(ob),
                covers_all=len(mem) == len(ob), n_broken=nb, gapfree=GAPFREE.get(t['id'], True), result=res,
                passing_systems=ok, sums={f: [round(s, 6), round(T, 6)] for f, (s, T) in per.items()},
                valid=res in ('pass', 'fail') and GAPFREE.get(t['id'], True),
                testable=res in ('pass', 'fail')))
print('reverse sub-row continuation lines skipped', NCONT[0]); print('tests built', len(tests), C(x['kind'] for x in tests), C(x['result'] for x in tests))

# ---------- 2. nulls
valid = [x for x in tests if x['valid']]
testable = [x for x in tests if x['testable']]
TB = {t['id']: t for t in tabs}
def member_sums(t, mem):
    out = {}
    vs = [V(TB[t]['entries'][i]) for i in mem]
    for f in 'SDBC':
        a = [v.get(f) for v in vs]
        if None not in a: out[f] = sum(a)
    return out
pool = [(x['t'], V(TB[x['t']]['entries'][x['rev_index']])) for x in testable]
for x in testable:
    ms = member_sums(x['t'], x['members'])
    hits = n = 0
    for tid, T in pool:
        if tid == x['t']: continue
        n += 1
        if any(f in T and eq(s, T[f]) for f, s in ms.items()): hits += 1
    x['p_null_shuffled_total'] = hits / n
    # sign-permutation null: same member count, random members among numeric obverse entries
    ents = TB[x['t']]['entries']
    ob = [i for i, e in enumerate(ents) if e['surface'] == 'obverse' and not e['header'] and e['num'] and V(e)]
    T = V(ents[x['rev_index']])
    k = x['n_members']; combos = math.comb(len(ob), k)
    def bal(mem):
        s = member_sums(x['t'], mem)
        return any(f in T and eq(v, T[f]) for f, v in s.items())
    if combos <= 3000:
        sets = list(itertools.combinations(ob, k))
    else:
        sets = [tuple(sorted(random.sample(ob, k))) for _ in range(1000)]
    x['p_null_random_members'] = sum(bal(m) for m in sets) / len(sets)
    x['n_member_sets'] = combos

def pb_tail(ps, k):
    """P(X>=k) for Poisson-binomial"""
    d = [1.0]
    for p in ps:
        nd = [0.0] * (len(d) + 1)
        for j, v in enumerate(d):
            nd[j] += v * (1 - p); nd[j + 1] += v * p
        d = nd
    return sum(d[k:])

def summarize(rows):
    n = len(rows); k = sum(r['result'] == 'pass' for r in rows)
    e1 = sum(r['p_null_shuffled_total'] for r in rows); e2 = sum(r['p_null_random_members'] for r in rows)
    return dict(n=n, n_pass=k, rate=round(k / n, 3) if n else None,
        null_shuffled_rate=round(e1 / n, 4) if n else None, null_random_members_rate=round(e2 / n, 3) if n else None,
        p_vs_shuffled=pb_tail([r['p_null_shuffled_total'] for r in rows], k) if n else None,
        p_vs_random_members=pb_tail([r['p_null_random_members'] for r in rows], k) if n else None,
        n_tablets=len({r['t'] for r in rows}))
json.dump(tests, open(OUT + '/tests_all.json', 'w'), indent=0)

S = {}
S['all_valid'] = summarize(valid)
for kind in ('last', 'contains', 'base', 'last_noM370', 'last_withM370', 'exact', 'system'):
    S['kind_' + kind] = summarize([x for x in valid if x['kind'] == kind])
S['last_not_covering_all'] = summarize([x for x in valid if x['kind'] == 'last' and not x['covers_all']])
S['last_covering_all'] = summarize([x for x in valid if x['kind'] == 'last' and x['covers_all']])
for k, v in S.items(): print(k, v)

S['testable_any_gap'] = summarize(testable)
S['testable_with_gaps_only'] = summarize([x for x in testable if not x['gapfree']])
for k in ('all_valid','testable_any_gap','testable_with_gaps_only','last_noM370','last_withM370','exact'):
    pass
print('testable_any_gap', S['testable_any_gap']); print('gaps only', S['testable_with_gaps_only'])
json.dump(tests, open(OUT + '/tests_all.json', 'w'), indent=0)
S['reverse_continuation_lines_skipped'] = NCONT[0]
json.dump(S, open(OUT + '/tests_summary.json', 'w'), indent=1)

for cl in ('cap','count'):
    pass
sysv = [x for x in valid if x['kind']=='system']
print('system tagged', summarize([x for x in sysv if x['sign']!='<untagged>']))
print('system untagged', summarize([x for x in sysv if x['sign']=='<untagged>']))
for x in sysv:
    if x['result']=='pass': print('  SYSPASS', x['t'], x['desig'], x['sign'], x['total'], 'n', x['n_members'], 'of', x['n_obverse_numeric'], 'pnull_rm', round(x['p_null_random_members'],3))
