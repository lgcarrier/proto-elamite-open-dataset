#!/usr/bin/env python3
"""Pass 4d: per-sign roll-up -> sign_roles_pass4.tsv / .json"""
import os, json, re, collections, csv
HERE = os.path.dirname(os.path.abspath(__file__)); R = HERE + '/results'
C = collections.Counter
T = json.load(open(R + '/tests_all.json')); SUB = json.load(open(R + '/subset_totals.json'))
PROF = json.load(open(R + '/numeral_profiles.json')); DOM = json.load(open(R + '/tablet_domains.json'))
CUR = json.load(open(os.environ.get('P4CURATED', HERE + '/../open-dataset/curated') + '/signs_curated.json'))
POS = {r['sign']: r for r in csv.DictReader(open(os.environ.get('P4WORK', HERE + '/work') + '/stats/positional.tsv'), delimiter='\t')}
DESIG = {}
for x in T + SUB: DESIG[x['t']] = x['desig']
def pb_tail(ps, k):
    d = [1.0]
    for p in ps:
        nd = [0.0] * (len(d) + 1)
        for j, v in enumerate(d): nd[j] += v * (1 - p); nd[j + 1] += v * p
        d = nd
    return sum(d[k:])
# literature (open texts only; see LIT_NOTES in FINDINGS Pass 4)
LIT = {
 'M288': ('published', 'Born 2019 §4.2 grain container; Vanderauwera 2026 §3.2 grain ration'),
 'M297': ('published', 'Born 2019/2023 thesis: possibly bread or beer'), 'M297~b': ('consistent with published', 'variant of M297 (Born 2019)'),
 'M346': ('published', 'Vanderauwera 2026 §3.3 (CDLI anchor ewe)'), 'M367': ('published', 'Vanderauwera 2026 §3.3 billy goat'),
 'M388': ('published', 'Born 2019 person/man; Vanderauwera 2026 Table 1 adult worker'),
 'M124': ('published', 'Born 2019 worker category paralleling M388; Vanderauwera: structural'),
 'M054': ('published', 'Born 2019 yoke/worker category; Vanderauwera 2026 Table 1 full-ration category'),
 'M072': ('published', 'Vanderauwera 2026 §3.2 woman (citing Dahl)'),
 'M056~f': ('published', 'Vanderauwera 2026 Table 1 4/5-ration category; Born 2019 plow'),
 'M376': ('published', 'Vanderauwera 2026 §3.5 counted in halves, divisible commodity (textile? hypothesis)'),
 'M032': ('partially published', 'Vanderauwera 2026 Table 2: characteristic sign of the "accounts in halves" genre; no role stated'),
 'M036': ('published', 'Vanderauwera 2026 Table 1 container (after ProtoElamite repo); Born 2023 thesis: associated with rationing/B#'),
 'M263': ('published', 'Born 2019 vessel; Vanderauwera 2026 counted, not fed'),
 'M354': ('published', 'Born 2023 thesis speculative grain capacity sign; Vanderauwera 2026 counted, not fed'),
 'M009': ('published', 'Vanderauwera 2026 §3.3 flat due; Born 2019 most predictive sign of a labour topic'),
 'M309~a': ('published', 'Vanderauwera 2026 §3.3 flat due'), 'M102~e': ('published', 'Vanderauwera 2026 §3.3 flat due'),
 'M317': ('published', 'Englund 2004 counted object, cited in Born 2023 thesis'),
 'M387': ('published', 'Born 2019: possible object sign / worker category'),
 'M218': ('published', 'Born 2019: putative syllabic / personal-name sign'), 'M096': ('published', 'Born 2019: putative syllabic sign'),
 'M066': ('published', 'Born 2019: putative syllabic sign'), 'M057': ('published', 'Born 2019: putative syllabic sign'),
 'M371': ('published', 'Born 2019: putative syllabic sign'), 'M004': ('published', 'Born 2019: putative syllabic sign'),
 'M003~b': ('published', 'Born 2019 stick sign; Vanderauwera 2026 structural/closing'),
 'M370': ('published', 'Vanderauwera 2026 §3.4 age-qualifier hypothesis'),
 'M391': ('partially published', 'Born 2019 / Born 2023 thesis: possibly "field" (topic model); no totals role'),
 'M145': ('partially published', 'Born 2023 thesis: possible account owner (with M059, M296, M365)'),
 'M365': ('partially published', 'Born 2023 thesis: possible account owner'),
 'M002': ('partially published', 'Born 2023 thesis (Kelley et al.): equated with Linear Elamite na; no commodity role'),
 'M348': ('partially published', 'Born 2023 thesis: one tablet whose M346 summary equals M346 + M348'),
 'M006': ('published', 'Vanderauwera 2026 §3.3 ram'), 'M362': ('published', 'Vanderauwera 2026 §3.3 nanny goat'),
}
signs = collections.defaultdict(lambda: dict(cat_testable=[], cat_valid=[], grand=[], member_of=C(), member_ev=collections.defaultdict(set), tag_sums=C(), tag_ev=collections.defaultdict(set)))
for x in T:
    if x['sign'] == '<untagged>': continue
    s = signs[x['sign']]
    if x['kind'] == 'last' and x['testable'] and not x['covers_all']:
        s['cat_testable'].append(x)
        if x['valid']: s['cat_valid'].append(x)
    if x['kind'] in ('last', 'system') and x['testable'] and x['covers_all'] or (x['kind'] == 'system' and x['testable']):
        s['grand'].append(x)
for r in SUB:
    if not r['unique'] or r['p_null_unique'] >= 0.05: continue
    for c in r['included']:
        if r['tag'] and c != r['tag'] and c != '?':
            signs[c]['member_of'][r['tag']] += 1; signs[c]['member_ev'][r['tag']].add(r['t'])
            signs[r['tag']]['tag_sums'][c] += 1; signs[r['tag']]['tag_ev'][c].add(r['t'])
rows = []
for sg in sorted(set(signs) | {k for k, v in PROF.items() if v['n'] >= 15}):
    s = signs[sg]; P = PROF.get(sg, {}); n = P.get('n', 0)
    ct = s['cat_testable']; cv = s['cat_valid']
    kp = sum(x['result'] == 'pass' for x in ct); kv = sum(x['result'] == 'pass' for x in cv)
    pnull = pb_tail([x['p_null_random_members'] for x in ct], kp) if ct else None
    pshuf = pb_tail([x['p_null_shuffled_total'] for x in ct], kp) if ct else None
    gp = [x for x in s['grand'] if x['result'] == 'pass']; gpt = sorted({x['t'] for x in gp})
    half = P.get('half', 0) / n if n else 0; cap = P.get('cap', 0) / n if n else 0
    ev = sorted({x['t'] for x in ct if x['result'] == 'pass'})
    roles = []
    if kp: roles.append('summed category (reverse total = sum of obverse entries ending in the sign)')
    if gpt: roles.append('label of a whole-tablet total (all entries of that notation class sum to it)')
    if n >= 10 and half >= 0.15: roles.append('counted in halves (N08A fraction)')
    if n >= 10 and cap >= 0.6: roles.append('measured in grain capacity')
    if sum(len(v) for v in s['member_ev'].values()) >= 1 and (kp or gpt or sum(s['member_of'].values()) >= 2): roles.append('included in another sign\'s total: ' + ', '.join(f'{k} x{v}' for k, v in s['member_of'].most_common(3)))
    fails = sum(x['result'] == 'fail' for x in ct)
    if not roles and fails >= 3: roles.append('NEGATIVE: tagged reverse totals never equal the sum of same-sign entries')
    if not roles: continue
    vt = len({x['t'] for x in cv if x['result'] == 'pass'})
    if vt >= 2 and (pnull is not None and pnull < 0.01): conf = 'high'
    elif kp + len(gpt) >= 2: conf = 'medium'
    else: conf = 'low (n=1 or indirect)'
    if roles[0].startswith('NEGATIVE'): conf = f'negative result (n={fails} fails)'
    lit = LIT.get(sg) or (('consistent with published', 'variant of ' + re.sub(r'~\w+$', '', sg)) if LIT.get(re.sub(r'~\w+$', '', sg)) else ('not found in open literature', ''))
    pos = POS.get(sg, {})
    rows.append(dict(sign=sg, proposed_role='; '.join(roles), domain=', '.join(f'{k}:{v}' for k, v in P.get('domains', {}).items()) or 'no anchor domain',
        n_entries_final=n, cap_frac=round(cap, 2), half_frac=round(half, 2), median_value=P.get('median_value'),
        pct_final_of_multi=pos.get('pct_final_of_multi'), cat_tests_testable=len(ct), cat_pass=kp, cat_tests_valid=len(cv), cat_valid_pass=kv,
        p_vs_random_members=None if pnull is None else float(f'{pnull:.3g}'), p_vs_shuffled_total=None if pshuf is None else float(f'{pshuf:.3g}'),
        grand_total_label_pass=len(gpt), evidence_tablets=' '.join(f'{t}' for t in (ev + [t for t in gpt if t not in ev] + sorted({t for v in s['member_ev'].values() for t in v}))[:10]),
        evidence_designations='; '.join(DESIG.get(t, '') for t in (ev + [t for t in gpt if t not in ev])[:6]),
        sums_signs=', '.join(f'{k} x{v}' for k, v in s['tag_sums'].most_common(6)),
        confidence=conf, literature_status=lit[0], literature_ref=lit[1], already_curated=sg in CUR))
order = {'high': 0, 'medium': 1}
rows.sort(key=lambda r: (order.get(r['confidence'], 2 if not r['confidence'].startswith('neg') else 3), -r['cat_pass'] - r['grand_total_label_pass'], -r['n_entries_final']))
with open(HERE + '/sign_roles_pass4.tsv', 'w') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t'); w.writeheader(); w.writerows(rows)
json.dump(rows, open(R + '/sign_roles_pass4.json', 'w'), indent=1)
print(len(rows), C(r['confidence'] for r in rows))
for r in rows: print(r['sign'], '|', r['proposed_role'][:110], '|', r['confidence'], '| cat', r['cat_pass'], '/', r['cat_tests_testable'], 'p', r['p_vs_random_members'], '| grand', r['grand_total_label_pass'], '| half', r['half_frac'], 'cap', r['cap_frac'], '|', r['literature_status'], '| cur' if r['already_curated'] else '')
