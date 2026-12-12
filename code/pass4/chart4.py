#!/usr/bin/env python3
import json, os, collections
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); R = HERE + '/results'
S = json.load(open(R + '/tests_summary.json')); P = json.load(open(R + '/numeral_profiles.json'))
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
groups = [('Category totals\n(same final sign,\nnot whole tablet)', S['last_not_covering_all']), ('Whole-tablet totals\n(same notation class)', S['kind_system']), ('Tests on tablets\nwith obverse gaps', S['testable_with_gaps_only'])]
x = range(len(groups)); w = 0.27
ax[0].bar([i - w for i in x], [g['rate'] for _, g in groups], w, label='observed balance rate', color='#2b6cb0')
ax[0].bar([i for i in x], [g['null_shuffled_rate'] for _, g in groups], w, label='null: shuffled totals', color='#a0aec0')
ax[0].bar([i + w for i in x], [g['null_random_members_rate'] for _, g in groups], w, label='null: random members (same n)', color='#e2e8f0', edgecolor='#718096')
for i, (_, g) in enumerate(groups): ax[0].text(i - w, g['rate'] + 0.01, f"{g['n_pass']}/{g['n']}", ha='center', fontsize=8)
ax[0].set_xticks(list(x)); ax[0].set_xticklabels([n for n, _ in groups], fontsize=8); ax[0].set_ylabel('share of totals that balance'); ax[0].legend(fontsize=8); ax[0].set_title('Pass 4: reverse totals vs null controls')
allc = sum(p['cap'] for p in P.values()); alln = sum(p['n'] for p in P.values()); allh = sum(p['half'] for p in P.values())
pts = [(s, p['cap'] / p['n'], p['half'] / p['n'], p['n']) for s, p in P.items() if p['n'] >= 15]
for s, c, h, n in pts:
    ax[1].scatter(c, h, s=8 + n / 3, alpha=.5, color='#c05621' if h > .1 else ('#2f855a' if c > .55 else '#718096'))
    if h > .1 or c > .55 or n > 300: ax[1].annotate(s, (c, h), fontsize=7)
ax[1].axvline(allc / alln, ls=':', color='k'); ax[1].axhline(allh / alln, ls=':', color='k')
ax[1].set_xlabel('share of entries in capacity notation'); ax[1].set_ylabel('share of entries with N08A (half)'); ax[1].set_title('Notation profile of entry-final signs (n>=15; dotted = corpus mean)')
fig.text(0.01, 0.01, 'Data: CDLI cdli-gh/data d66b12b (Proto-Elamite). Structural analysis only, not a decipherment.', fontsize=7)
plt.tight_layout(); plt.savefig(HERE + '/pass4_totals_chart.png', dpi=130)
print('baseline cap', round(allc / alln, 3), 'half', round(allh / alln, 4))
for s, c, h, n in sorted(pts, key=lambda r: -r[1])[:14]: print('CAP', s, n, round(c, 2), round(h, 2))
for s, c, h, n in sorted(pts, key=lambda r: -r[2])[:8]: print('HALF', s, n, round(c, 2), round(h, 2))
