#!/usr/bin/env python3
"""Export the open dataset from the pipeline outputs in WORK (see scripts/reproduce.sh).

Reads : WORK/{corpus_clean.json, raw/*, pass2/entry_systems.json, pass3/*.json, stats/*.json}
        curated/*.json (hand-written layers: sources, sign roles/glosses, findings)
Writes: OUT/{corpus,tablets,signs,checksums,restorations,herd_rows,findings,sources}.jsonl,
        OUT/graph.json, OUT/edges.csv, OUT/stats.json   (+ OUT/../data_full/corpus.full.jsonl with --with-text)
The shipped corpus.jsonl contains NO transliteration text (see LICENSE-NOTES.md); --with-text adds it locally.
"""
import argparse, collections, csv, json, os, re, sys
from fractions import Fraction

ap = argparse.ArgumentParser()
ap.add_argument("--work", required=True); ap.add_argument("--out", required=True)
ap.add_argument("--with-text", action="store_true")
args = ap.parse_args()
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = os.path.abspath(args.work); OUT = os.path.abspath(args.out); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, W + "/pass3"); os.chdir(W)
from common import *          # noqa: tabs, cat, values, last_sign, base, outer, BAD, cs
C = collections.Counter
J = lambda p: json.load(open(p, encoding="utf-8"))
CUR = lambda n: J(os.path.join(HERE, "curated", n))
def fr(x):
    if x is None: return None
    f = Fraction(x).limit_denominator(240)
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator}"
def rnd(x): return None if x is None else round(float(x), 6)
def eqv(a, b): return abs(a - b) < 1e-6 * max(1, abs(b))
FAM = {"S": "S", "D": "D", "B": "B", "B#": "B", "C": "C", "C#": "C", "C''": "C"}

tabs_by = {t["id"]: t for t in tabs}
P2 = {(r["t"], r["i"]): r for r in J("pass2/entry_systems.json")}
B_ = J("pass3/category_totals.json"); A_ = J("pass3/grand_totals.json")
LOCK = {(r["t"], r["i"]): r for r in J("pass3/numeral_lock_entries.json")}
SUM3 = J("pass3/totals_summary.json"); LSUM = J("pass3/numeral_lock_summary.json")
REST3 = J("pass3/restorations.json"); RATE = J("pass3/rate_1_30_search.json")
STAT = {n: J(f"stats/{n}.json") for n in ("baseline_summary", "patterns_summary", "variants_sites_summary", "names_prosopography_summary") if os.path.exists(f"stats/{n}.json")}
FETCH = J("raw/FETCH_INFO.json") if os.path.exists("raw/FETCH_INFO.json") else {}

# ---------------------------------------------------------------- ATF side information
ENT = re.compile(r"^([0-9]+'?(?:\.[A-Za-z0-9]+'?)*)\.\s*(.*)$")
atf = open("raw/proto_elamite.atf", encoding="utf-8").read()
META = {}
for blk in re.split(r"\n(?=&P)", atf):
    m = re.match(r"&(P\d{6})", blk)
    if not m: continue
    tid = m.group(1); idx = -1; tr = collections.defaultdict(list); seals = []; unid = 0; has_imp = False
    for l in blk.split("\n"):
        l = l.strip()
        if l.startswith("@seal") or re.match(r"^\$ seal", l): has_imp = True
        if l.startswith("@"): continue
        if l.startswith("# header"): continue
        if ENT.match(l): idx += 1; continue
        if l.startswith("#tr.en:"): tr[idx].append(l[7:].strip())
        if re.search(r"seal", l, re.I) and l[:1] in "#$":
            unc = "?" in l
            for s in re.findall(r"PES\d+|PESxxxx", l):
                if s == "PESxxxx": unid += 1; continue
                s = "PES%04d" % int(s[3:])
                if s not in [x["seal_id"] for x in seals]: seals.append({"seal_id": s, "uncertain": unc})
    ob = blk.split("@reverse")[0]
    gap = bool(re.search(r"^\$ .*(broken|missing)", ob, re.M)) or "[...] ," in ob
    META[tid] = dict(tr=tr, seals=seals, unidentified_seal_marks=unid, has_seal_impression=has_imp or bool(seals), obverse_gap_free=not gap)

# ---------------------------------------------------------------- entry ids
EID = {}; seen = {}
for t in tabs:
    for i, e in enumerate(t["entries"]):
        col = f".c{e['column']}" if e["column"] else ""
        k = f"{t['id']}:{e['surface']}{col}:{e['line']}"
        seen[k] = seen.get(k, 0) + 1
        EID[(t["id"], i)] = k if seen[k] == 1 else f"{k}#{seen[k]}"
LBL = collections.defaultdict(dict)
for (tid, i), k in EID.items():
    e = tabs_by[tid]["entries"][i]; LBL[tid][(e["surface"], e["line"])] = i
def eid(tid, surface, line): return EID[(tid, LBL[tid][(surface, line)])]

# ---------------------------------------------------------------- checksum records
def cat_member_vals(tid, idxs):
    out = []
    for i in idxs:
        e = tabs_by[tid]["entries"][i]
        out.append(values(e["num"]) if (e["num"] and not e["broken"]) else None)
    return out

checks = []
for r in B_:
    tid = r["t"]; ents = tabs_by[tid]["entries"]; rev = ents[r["rev_index"]]
    tot = values(rev["num"]) if (rev["num"] and not rev["broken"]) else None
    mv = cat_member_vals(tid, r["members"])
    per = {}
    for f in "SDBC":
        vals = [None if v is None else v.get(f) for v in mv]
        known = [x for x in vals if x is not None]
        complete = len(known) == len(vals)
        s = sum(known) if complete else None
        T = None if tot is None else tot.get(f)
        per[f] = dict(member_values=[rnd(x) for x in vals], member_sum=rnd(s), total_value=rnd(T),
                      balanced=bool(complete and T is not None and eqv(s, T)))
    gapfree = META[tid]["obverse_gap_free"]
    if r["balanced"] is True: res = "pass"
    elif r["balanced"] is None: res = "untestable"
    elif r["n_broken"] == 0: res = "fail"
    else: res = "inconclusive"
    ok = [f for f in "SDBC" if per[f]["balanced"]]
    arith = None
    if ok:
        f = ok[0]; arith = " + ".join(fr(x) for x in per[f]["member_values"]) + f" = {fr(per[f]['total_value'])}  [{'/'.join(ok)}]"
    elif res == "fail":
        arith = "; ".join(f"[{f}] " + (fr(per[f]["member_sum"]) if per[f]["member_sum"] is not None else "n/a") + " != " + (fr(per[f]["total_value"]) if per[f]["total_value"] is not None else "n/a") for f in "SDBC")
    checks.append(dict(checksum_id=f"CS-B-{tid}-{r['rev_index']}", kind="category_total", tablet_id=tid, designation=r["desig"],
        total_entry_id=EID[(tid, r["rev_index"])], total_numerals=r["total"], category_sign=r["sign"],
        member_entry_ids=[EID[(tid, i)] for i in r["members"]], n_members=r["n_members"], n_broken_members=r["n_broken"],
        obverse_gap_free=gapfree, per_system=per, passing_systems=ok, result=res,
        counts_toward_validation=bool(res in ("pass", "fail") and gapfree and r["n_broken"] == 0), arithmetic=arith))
for r in A_:
    tid = r["t"]; ents = tabs_by[tid]["entries"]
    tot = values(ents[r["rev_index"]]["num"])
    sols = [dict(system=f, categories=list(c)) for f, c in r["solutions"]]
    full = sorted(r["full"], key="SDBC".index)
    res = "pass_full_sum" if full else ("pass_partial_subset" if sols else "fail")
    arith = None; cats = r["cats"]
    if sols:
        s0 = full and dict(system=full[0], categories=cats) or sols[0]
        f = s0["system"]; parts = []
        for c in s0["categories"]:
            parts.append(f"{c}:" + fr(sum(values(ents[i]["num"])[f] for i in r["groups"][c])))
        arith = " + ".join(parts) + f" = {fr(tot.get(f))}  [{f}]"
    checks.append(dict(checksum_id=f"CS-A-{tid}-{r['rev_index']}", kind="grand_total", tablet_id=tid, designation=r["desig"],
        total_entry_id=EID[(tid, r["rev_index"])], total_numerals=r["total"], category_sign=r["rev_sign"],
        member_entry_ids=[EID[(tid, i)] for c in cats for i in r["groups"][c]], n_members=sum(len(r["groups"][c]) for c in cats), n_broken_members=0,
        categories={c: [EID[(tid, i)] for i in r["groups"][c]] for c in cats},
        obverse_gap_free=META[tid]["obverse_gap_free"], per_system=None, passing_systems=sorted({s["system"] for s in sols}),
        solutions=sols, n_solutions=len(sols), full_sum_systems=full, result=res, counts_toward_validation=False, arithmetic=arith))

# ---------------------------------------------------------------- herd rows (MDP 17 085 / 097 + single-row herd records)
def dec_value(e):
    """integer count written only with N01/N14 (N14 = 10), ignoring the maximum-repetition rule"""
    if not e["num"] or e.get("num_broken", e["broken"]): return None
    tot = 0
    for t in e["num"]:
        m = re.match(r"^(\d+)\((N01|N14)\)$", t)
        if not m: return None
        tot += int(m.group(1)) * (1 if m.group(2) == "N01" else 10)
    return tot
def cnt(e):
    v = values(e["num"]) if (e["num"] and not e.get("num_broken", e["broken"])) else None
    if v:
        for f in "BSD":
            if f in v: return v[f]
    return dec_value(e)
def animal_of(e):
    for s in e["lex"]:
        if s in BAD: continue
        b = s.strip("|").split("+")[0]
        if re.sub(r"~\w+|@\w+", "", b) in ("M362", "M367", "M346", "M006"): return b
    return None
def row_record(tid, row, a_idx, c_idx, note=None):
    ents = tabs_by[tid]["entries"]; ans = []
    for i in a_idx:
        e = ents[i]; ans.append(dict(entry_id=EID[(tid, i)], animal=animal_of(e), count=cnt(e), count_damaged=bool(e["damaged"] or e["broken"])))
    known = all(a["count"] is not None for a in ans) and ans
    head = sum(a["count"] for a in ans) if known else None
    adults = ans[0]["count"] if ans and ans[0]["animal"] and "~a" not in ans[0]["animal"] and "@g" not in ans[0]["animal"] else None
    m106 = m106a = None; m106e = m106ae = None; dm = False
    for i in c_idx:
        e = ents[i]; ls = last_sign(e)
        if ls == "M106":
            m106e = EID[(tid, i)]; m106 = cnt(e) if not e.get("num_broken", e["broken"]) else None; dm |= bool(e["damaged"])
        elif ls == "M106~a":
            m106ae = EID[(tid, i)]; v = values(e["num"]) if (e["num"] and not e.get("num_broken", e["broken"])) else None
            m106a = v.get("C") if v else None; dm |= bool(e["damaged"])
    def test(cond, have):
        return "untestable" if (head is None or have is None) else ("match" if cond else "mismatch")
    t = dict(M106_equals_headcount=test(m106 is not None and head is not None and eqv(m106, head), m106),
             M106a_equals_headcount_over_30=test(m106a is not None and head is not None and eqv(m106a * 30, head), m106a),
             M106a_equals_adult_females_over_30=("untestable" if (adults is None or m106a is None) else ("match" if eqv(m106a * 30, adults) else "mismatch")))
    return dict(herd_row_id=f"HR-{tid}-{row}", tablet_id=tid, designation=tabs_by[tid]["designation"], row=row, animals=ans,
        headcount_total=head, adult_female_count=adults, M106_entry_id=m106e, M106_value=m106, M106a_entry_id=m106ae,
        M106a_value_C=rnd(m106a), M106a_value_x30=rnd(None if m106a is None else m106a * 30), tests=t,
        any_damage=bool(dm or any(a["count_damaged"] for a in ans)), note=note)
herd = []
for tid in ("P008283", "P008295"):
    ents = tabs_by[tid]["entries"]; rows = collections.OrderedDict()
    for i, e in enumerate(ents):
        if e["surface"] != "obverse": continue
        m = re.match(r"(\d+)\.([a-z])(\d?)$", e["line"])
        if m: rows.setdefault(int(m.group(1)), {}).setdefault(m.group(2), []).append(i)
    for rn, sl in rows.items():
        a_idx = sl.get("a", []); c_idx = sl.get("c", [])
        # a-slot lines that are not animals (should not happen) are dropped by animal_of==None
        a_idx = [i for i in a_idx if animal_of(ents[i])]
        herd.append(row_record(tid, f"{rn:02d}", a_idx, c_idx))
        if rn == 12 and tid == "P008283": herd[-1]["note"] = "M269 b-line carries '1(N01) 1(N24) 2(N30C)': a 5/30 quantity written next to M269 instead of on the c-line (CDLI line 12.b)."
SPEC = [("P008418", "single", [0], [1], "MDP 17 220: 8 nanny goats, M106~a 1(N39B) 2(N30C)."),
        ("P008349", "r1", [1], [3], "MDP 17 151 row 1: 4 billy goats (M367)."),
        ("P008349", "r2", [8], [10], "MDP 17 151 row 2: 4 billy goats (M367)."),
        ("P008380", "single", [0], [2], "MDP 17 182: count 4(N14) 8(N01) is damaged and the entry is flagged broken; value is a lower bound.")]
for tid, rn, a_idx, c_idx, note in SPEC:
    herd.append(row_record(tid, rn, a_idx, c_idx, note))
    if tid == "P008380":   # count written but entry flagged broken: evaluate the written count explicitly
        r = herd[-1]; e = tabs_by[tid]["entries"][0]; v = values(e["num"]); r["animals"][0]["count"] = v["B"]
        r["headcount_total"] = v["B"]; r["adult_female_count"] = None
        r["tests"]["M106a_equals_headcount_over_30"] = "match" if eqv(r["M106a_value_x30"], v["B"]) else "mismatch"
for r in herd:
    if r["M106a_entry_id"] is None and r["M106_entry_id"] is None: continue

# herd-level reverse-total checks (MDP 17 097 and 085)
def E(tid, s, l): return tabs_by[tid]["entries"][LBL[tid][(s, l)]]
def head_of(rr): return rr["headcount_total"]
hrow = {(r["tablet_id"], r["row"]): r for r in herd}
herd_checks = []
# 097: M106 reverse total
t97 = "P008295"; rev = values(E(t97, "reverse", "1.c1")["num"])["B"]
leg_rows = ["06", "08", "09", "10", "11"]; res_rows = ["07", "12"]
known = sum(hrow[(t97, rn)]["M106_value"] for rn in leg_rows)
miss_heads = {rn: hrow[(t97, rn)]["headcount_total"] for rn in res_rows}
okk = eqv(known + sum(miss_heads.values()), rev)
herd_checks.append(dict(checksum_id="CS-H-P008295-M106", kind="herd_total", tablet_id=t97, designation="MDP 17, 097", total_entry_id=eid(t97, "reverse", "1.c1"),
    total_numerals=" ".join(E(t97, "reverse", "1.c1")["num"]), category_sign="M106",
    member_entry_ids=[hrow[(t97, rn)]["M106_entry_id"] for rn in leg_rows] + [eid(t97, "obverse", "7.c"), eid(t97, "obverse", "12.c")],
    n_members=7, n_broken_members=2, obverse_gap_free=False, per_system=None,
    passing_systems=["B", "D", "S"] if okk else [], result="pass_with_rule_restoration" if okk else "fail",
    counts_toward_validation=False, arithmetic=f"legible M106 values (rows {', '.join(leg_rows)}) sum to {fr(known)}; the two M106 slots with no legible value (7.c, 12.c) are restored by the headcount rule from 7.a and 12.a: {miss_heads}; {fr(known)} + {' + '.join(str(v) for v in miss_heads.values())} = {fr(known + sum(miss_heads.values()))} vs reverse total {fr(rev)} (N14 = 10). With N14 = 6 (capacity) the legible sum could not reach the total.",
    restoration_ids=["RS-H-P008295-07c", "RS-H-P008295-12c"]))
# 097: M362~a reverse total vs obverse 6.a2
rev_a = values(E(t97, "reverse", "1.a2")["num"])["B"]; m106_6 = hrow[(t97, "06")]["M106_value"]; adults6 = hrow[(t97, "06")]["adult_female_count"]
herd_checks.append(dict(checksum_id="CS-H-P008295-M362a", kind="herd_total", tablet_id=t97, designation="MDP 17, 097", total_entry_id=eid(t97, "reverse", "1.a2"),
    total_numerals=" ".join(E(t97, "reverse", "1.a2")["num"]), category_sign="M362~a", member_entry_ids=[eid(t97, "obverse", "6.a2")], n_members=1, n_broken_members=1,
    obverse_gap_free=False, per_system=None, passing_systems=["B", "D", "S"] if eqv(adults6 + rev_a, m106_6) else [], result="pass_with_total_restoration" if eqv(adults6 + rev_a, m106_6) else "fail",
    counts_toward_validation=False, arithmetic=f"only obverse M362~a line (6.a2) has no legible count; reverse M362~a total = {fr(rev_a)}; second check: row-6 M106 = {fr(m106_6)} = adults {fr(adults6)} + {fr(rev_a)}",
    restoration_ids=["RS-H-P008295-06a2"]))
# 097 / 085: reverse total of the adult female line vs obverse sums
def reverse_vs_rows(tid, rev_label, rid, desig):
    ents = tabs_by[tid]["entries"]; rev = cnt(E(tid, "reverse", rev_label))
    known = 0; unk = []
    for (t, rn), r in hrow.items():
        if t != tid: continue
        if r["animals"] and r["animals"][0]["animal"] and r["animals"][0]["animal"].startswith(("M362",)) and "~a" not in r["animals"][0]["animal"]:
            c = r["animals"][0]["count"]
            if c is None: unk.append(r["row"])
            else: known += c
    return rev, known, unk
for tid, desig, rl in (("P008295", "MDP 17, 097", "1.a1"), ("P008283", "MDP 17, 085", "1")):
    rev, known, unk = reverse_vs_rows(tid, rl, None, desig)
    herd_checks.append(dict(checksum_id=f"CS-H-{tid}-M362", kind="herd_total", tablet_id=tid, designation=desig, total_entry_id=eid(tid, "reverse", rl),
        total_numerals=" ".join(E(tid, "reverse", rl)["num"]), category_sign="M362", member_entry_ids=[r["animals"][0]["entry_id"] for (t, rn), r in hrow.items() if t == tid and r["animals"]],
        n_members=sum(1 for (t, rn), r in hrow.items() if t == tid and r["animals"]), n_broken_members=len(unk), obverse_gap_free=False, per_system=None, passing_systems=[],
        result="constraint", counts_toward_validation=False, unknown_rows=unk, legible_sum=known, reverse_total=rev,
        arithmetic=f"legible first-a-line M362 counts sum to {known}; reverse total {fr(rev)}; the rows with unreadable counts {unk} must add up to {fr(rev - known)}"))
CONSTR = {c["checksum_id"]: c for c in herd_checks}
checks += herd_checks

# 085 M106~a reverse total (capacity): 1(N01) 1(N39B) 1(N24) = 39/30
t85 = "P008283"; rv = values(E(t85, "reverse", "3.c")["num"])["C"]; known85 = sum(r["M106a_value_x30"] for (t, rn), r in hrow.items() if t == t85 and r["M106a_value_x30"] is not None)
herd_checks_extra = dict(checksum_id="CS-H-P008283-M106a", kind="herd_total", tablet_id=t85, designation="MDP 17, 085", total_entry_id=eid(t85, "reverse", "3.c"),
    total_numerals=" ".join(E(t85, "reverse", "3.c")["num"]), category_sign="M106~a", member_entry_ids=[r["M106a_entry_id"] for (t, rn), r in hrow.items() if t == t85 and r["M106a_entry_id"]],
    n_members=sum(1 for (t, rn), r in hrow.items() if t == t85 and r["M106a_entry_id"]), n_broken_members=sum(1 for (t, rn), r in hrow.items() if t == t85 and r["M106a_entry_id"] and r["M106a_value_C"] is None),
    obverse_gap_free=False, per_system=None, passing_systems=[], result="constraint", counts_toward_validation=False, reverse_total=rnd(rv * 30), legible_sum=rnd(known85),
    arithmetic=f"reverse M106~a total = {fr(rv * 30)}/30; legible obverse M106~a rows sum to {fr(known85)}/30; broken rows (2.c, 3.c) must add up to {fr(rv * 30 - known85)}/30; row 3 headcount is 6, so row 2 would be {fr(rv * 30 - known85 - 6)} animals, or {fr(rv * 30 - known85 - 6 - 5)} if the row-12 b-line quantity (5/30) is part of the total")
checks.append(herd_checks_extra)

# ---------------------------------------------------------------- restorations
rest = []
for k, r in enumerate(REST3["category_total"]):
    pass
grouped = collections.OrderedDict()
for r in REST3["category_total"]:
    grouped.setdefault((r["t"], r["entry"], r["sign"]), []).append(r)
for (tid, line, sign), rs in grouped.items():
    tid_i = [i for i, e in enumerate(tabs_by[tid]["entries"]) if e["line"] == line and last_sign(e) == sign or (e["line"] == line and e["surface"] in ("obverse",))]
    idx = next(i for i, e in enumerate(tabs_by[tid]["entries"]) if e["line"] == line and e["surface"] == "obverse")
    sysv = {x["system"]: x["restored_value"] for x in rs}
    wp = rs[0]["written_partial_value"]
    cs_ids = [c["checksum_id"] for c in checks if c["kind"] == "category_total" and c["tablet_id"] == tid and c["category_sign"] == sign]
    rid = f"RS-C-{tid}-{idx}"
    caveat = None; conf = "tentative"; is_rest = True
    if any("@b" in t for t in rs[0]["total"].split()) or "@b" in rs[0]["written"]: conf = "speculative"; caveat = "the entry mixes @b-notation signs with plain signs; system assignment is unreliable"
    if wp is not None and any(eqv(wp, v) for v in sysv.values()): is_rest = False; conf = "confirmed"; caveat = "the restored total equals the value already written: this is a consistency check, not a restoration"
    if max(sysv.values()) > 500: conf = "speculative"; caveat = "restored value is implausibly large for one entry; probably mixed systems among the members"
    OV = {"RS-C-P008173-2": ("the written value 2(N01) 1(N08) already equals the restored total (N08 read as N08A = 1/2 in the sexagesimal system); this is a consistency check, not a restoration. The same total is verified by Born 2023 thesis Appendix C.2 (P008173:13 = sum of the M376 obverse entries in the sexagesimal system)", "confirmed")}
    if rid in OV: is_rest = False; caveat, conf = OV[rid]
    rest.append(dict(restoration_id=rid, kind="category_total", is_restoration=is_rest, tablet_id=tid, designation=rs[0]["desig"], entry_id=EID[(tid, idx)],
        target=f"count of entry {line} (final sign {sign})", written=rs[0]["written"], written_partial_value=wp, restored_values_by_system={k: rnd(v) for k, v in sysv.items()},
        justification=f"the reverse total {rs[0]['total']} minus the other intact members of category {sign} leaves exactly this value; obverse has no recorded gaps",
        checksum_ids=cs_ids, confidence=conf, caveat=caveat))
HR = {
 "RS-H-P008295-06a2": ("P008295", "obverse", "6.a2", "count of M362~a young", "[...]", "13", "confirmed",
    "reverse M362~a total is 13 and 6.a2 is the only M362~a line; independently, row-6 M106 = 16 = 3 adults + 13", ["CS-H-P008295-M362a"]),
 "RS-H-P008295-07c": ("P008295", "obverse", "7.c", "M106 value", "[...]", "11", "tentative",
    "M106 = headcount rule (7.a = 11); legible M106 sum 28 + 11 + 3 = reverse total 42", ["CS-H-P008295-M106"]),
 "RS-H-P008295-12c": ("P008295", "obverse", "12.c", "M106 value", "[...]", "3", "tentative",
    "M106 = headcount rule (12.a = 3); same reverse total", ["CS-H-P008295-M106"]),
 "RS-H-P008295-14c": ("P008295", "obverse", "14.c", "slot content", "[...]", "not M106 (M106~a or empty)", "tentative",
    "the M106 reverse total 42 is already exhausted by rows 6-12", ["CS-H-P008295-M106"]),
 "RS-H-P008295-09a": ("P008295", "obverse", "9.a", "headcount", "[...]", "2", "speculative",
    "row 9 has M106 = 2 and the headcount rule gives 2 animals", ["CS-H-P008295-M362"]),
 "RS-H-P008295-14a": ("P008295", "obverse", "14.a", "headcount", "[...]", "6 if 9.a = 2 (rows 9 and 14 together = 8)", "speculative",
    "reverse M362 total leaves 8 animals for the two unreadable rows 9 and 14", ["CS-H-P008295-M362"]),
 "RS-H-P008283-08a": ("P008283", "obverse", "8.a", "headcount", "[...]", "3", "speculative", "row 8 has M106 = 3 and the headcount rule gives 3 animals", ["CS-H-P008283-M362"]),
 "RS-H-P008283-03c": ("P008283", "obverse", "3.c", "M106~a value", "[...]", "1(N39B) = 6/30", "speculative", "headcount 6 (3.a) at 1 N30C per animal", ["CS-H-P008283-M106a"]),
 "RS-H-P008283-13c": ("P008283", "obverse", "13.c", "M106 value", "[...]", "5", "speculative", "headcount 4 M362 + 1 M367~a (13.a1, 13.a2)", []),
 "RS-H-P008283-02a": ("P008283", "obverse", "2.a", "headcount (n(N01))", "n(N01)", "12 or 17 by the M106~a total; at most 11 by the M362 reverse total if rows 8 and 15 are non-zero: the two readings conflict, so no value is supported", "speculative",
    "M106~a reverse total 39/30 minus rows 4-6 (16/30) minus row 3 (6/30) gives 17 (12 if row 12's 5/30 is counted); M362 reverse total 65 minus legible rows gives 15 for rows 2, 8 and 15", ["CS-H-P008283-M106a", "CS-H-P008283-M362"]),
}
for rid, (tid, s, l, tgt, wr, rs_, conf, just, cks) in HR.items():
    rest.append(dict(restoration_id=rid, kind="herd_rule", is_restoration=True, tablet_id=tid, designation=tabs_by[tid]["designation"], entry_id=eid(tid, s, l),
        target=tgt, written=wr, written_partial_value=None, restored_values_by_system={"restored": rs_}, justification=just, checksum_ids=cks, confidence=conf, caveat=None))

# ---------------------------------------------------------------- corpus rows
lock_n = C(); corpus = []
full_rows = []
for t in tabs:
    meta = META.get(t["id"], {})
    for i, e in enumerate(t["entries"]):
        key = (t["id"], i); r = P2.get(key)
        row = dict(entry_id=EID[key], tablet_id=t["id"], idx=i, surface=e["surface"], column=e["column"], line=e["line"],
                   is_header=bool(e["header"]), is_broken=bool(e["broken"]), is_damaged=bool(e["damaged"]),
                   n_signs=len(e["lex"]), final_sign=last_sign(e), n_numeral_tokens=len(e["num"]))
        if not e["num"]:
            row.update(candidate_systems_notation=[], candidate_systems=[], value_candidates={}, system=None, method="no-numeral")
        elif r is None:
            row.update(candidate_systems_notation=[], candidate_systems=[], value_candidates={}, system=None, method="unparsable-notation")
        else:
            cands = list(r["cands"]); fv = {}
            for sn, v in r["vals"].items(): fv.setdefault(FAM[sn], v)
            L = LOCK.get(key)
            after = sorted(set(cands) & set(L["families"])) if L else cands
            sysl = r["sys"] if r["sys"] != "AMB" else None; m = {"unique": "unique", "tablet-object": "context", "corpus-object": "context", "ambiguous": "ambiguous"}[r["how"]]
            basis = {"tablet-object": "same tablet, same final sign, unambiguous elsewhere", "corpus-object": "corpus-wide majority (>=3 cases, >=80%) of unambiguous entries with this final sign"}.get(r["how"])
            status = None
            if L:
                if not after: status = "inconsistent"
                elif len(after) == 1:
                    if m == "unique": status = "confirms"
                    else:
                        if sysl and sysl != after[0]: status = "contradicts-context"
                        else: status = "resolves"
                        sysl = after[0]; m = "checksum-locked"; basis = None
                else:
                    if sysl and sysl not in after: status = "contradicts-context"; sysl = None; m = "ambiguous"; basis = None
                    elif m == "ambiguous" or (sysl and sysl in after): status = "narrows" if len(after) < len(cands) else "no-change"
            lock_n[m] += 1
            n14 = [int(t.split("(")[0]) for t in e["num"] if t.endswith("(N14)") and t.split("(")[0].isdigit()]
            if n14 and max(n14) >= 6:
                row["n14_ge6"] = True; dv = dec_value(e); row["value_if_n14_is_10"] = dv
            row.update(candidate_systems_notation=cands, candidate_systems=after, value_candidates={f: rnd(fv.get(f)) for f in after if fv.get(f) is not None},
                       system=sysl, method=m, context_basis=basis, pass2_system=None if r["sys"] == "AMB" else r["sys"], pass2_method=r["how"])
            if L: row.update(checksum_ids=L["checksum_ids"], checksum_status=status, lock_source=L["source"])
        row.setdefault("n14_ge6", False); row.setdefault("value_if_n14_is_10", None)
        row["translation_en_count"] = len(meta.get("tr", {}).get(i, []))
        row["signs"] = None; row["numerals_raw"] = None; row["cdli_translation_en"] = None
        row["text_included"] = False
        corpus.append(row)
        if args.with_text:
            f = dict(row); f.update(signs=list(e["lex"]), numerals_raw=list(e["num"]), cdli_translation_en=meta.get("tr", {}).get(i, []), text_included=True); full_rows.append(f)

# ---------------------------------------------------------------- tablets
cks_by_tab = collections.defaultdict(list)
for c in checks: cks_by_tab[c["tablet_id"]].append(c)
tabl = []
for pid, c in sorted(cat.items()):
    t = tabs_by.get(pid); m = META.get(pid)
    rec = dict(tablet_id=pid, designation=c.get("designation"), provenience=c.get("provenience"), genre=c.get("genre"), object_type=c.get("object_type"),
               museum_no=c.get("museum_no"), primary_publication=c.get("primary_publication"), publication_date=c.get("publication_date"),
               catalogue_seal_id=c.get("seal_id") or None, cdli_url=f"https://cdli.earth/artifacts/{int(pid[1:])}", has_atf=t is not None)
    if t:
        es = t["entries"]
        rev = [i for i, e in enumerate(es) if e["surface"] in ("reverse", "bottom", "edge") and e["num"]]
        rec.update(entry_count=len(es), numeral_entry_count=sum(1 for e in es if e["num"]), has_text=bool(es),
            header_entry_ids=[EID[(pid, i)] for i, e in enumerate(es) if e["header"]], header_signs=None,
            n_obverse_entries=sum(1 for e in es if e["surface"] == "obverse"), n_reverse_entries=sum(1 for e in es if e["surface"] in ("reverse", "bottom", "edge")),
            total_line_entry_ids=[EID[(pid, i)] for i in rev if es[i]["num"] != ["1(N34)"]],
            has_bare_1N34_notation=any(e["num"] == ["1(N34)"] for e in es),
            obverse_gap_free=m["obverse_gap_free"], seals=m["seals"], unidentified_seal_marks=m["unidentified_seal_marks"], has_seal_impression=m["has_seal_impression"],
            translation_line_count=sum(len(v) for v in m["tr"].values()))
        cl = cks_by_tab.get(pid, [])
        rec.update(checksum_ids=[c["checksum_id"] for c in cl], checksum_pass=sum(1 for c in cl if c["result"].startswith("pass")), checksum_fail=sum(1 for c in cl if c["result"] == "fail"),
                   checksum_inconclusive=sum(1 for c in cl if c["result"] in ("inconclusive", "untestable", "constraint")))
    for k_, d_ in (("entry_count", 0), ("numeral_entry_count", 0), ("has_text", False), ("header_entry_ids", []), ("header_signs", None), ("n_obverse_entries", 0), ("n_reverse_entries", 0),
                   ("total_line_entry_ids", []), ("has_bare_1N34_notation", False), ("obverse_gap_free", None), ("seals", []), ("unidentified_seal_marks", 0), ("has_seal_impression", False),
                   ("translation_line_count", 0), ("checksum_ids", []), ("checksum_pass", 0), ("checksum_fail", 0), ("checksum_inconclusive", 0)):
        rec.setdefault(k_, d_)
    tabl.append(rec)

# ---------------------------------------------------------------- signs
SC = CUR("signs_curated.json")
SRC = CUR("sources.json")
tok = collections.defaultdict(lambda: dict(freq=0, tabs=set(), ents=0, initial=0, medial=0, final=0, solo=0, header=0, reverse=0, final_sys=C(), tr=C()))
numtok = collections.defaultdict(lambda: dict(freq=0, tabs=set()))
for t in tabs:
    meta = META.get(t["id"], {})
    for i, e in enumerate(t["entries"]):
        L = [s for s in e["lex"] if s not in BAD]
        row = corpus_row = None
        for k, s in enumerate(L):
            d = tok[s]; d["freq"] += 1; d["tabs"].add(t["id"])
            if len(L) == 1: d["solo"] += 1
            elif k == 0: d["initial"] += 1
            elif k == len(L) - 1: d["final"] += 1
            else: d["medial"] += 1
            if e["header"]: d["header"] += 1
            if e["surface"] != "obverse": d["reverse"] += 1
        if L: tok[L[-1]]["ents"] += 1
        for n in e["num"]:
            m = re.match(r"^(?:n|\d+)\((N\d+[A-Za-z]?(?:@[a-z])?)\)$", n)
            if m: numtok[m.group(1)]["freq"] += 1; numtok[m.group(1)]["tabs"].add(t["id"])
for r in corpus:
    if r["final_sign"] and r["final_sign"] in tok:
        tok[r["final_sign"]]["final_sys"][r["system"] or ("ambiguous" if r["method"] == "ambiguous" else "none")] += 1
# translation evidence: single-sign entries with a CDLI English translation line
for t in tabs:
    meta = META.get(t["id"], {})
    for i, tr in meta.get("tr", {}).items():
        if i < 0 or i >= len(t["entries"]): continue
        L = [s for s in t["entries"][i]["lex"] if s not in BAD]
        for s in set(L): tok[s]["tr"][" / ".join(tr)] += 1
# support from checksums
sup_ck = collections.defaultdict(set)
for c in checks:
    if not c["result"].startswith("pass"): continue
    if c["kind"] == "category_total": sup_ck[c["category_sign"]].add(c["checksum_id"])
    elif c["kind"] == "grand_total":
        cats = c["categories"]; sols = c["solutions"]
        use = set(cats) if c["full_sum_systems"] else (set(sols[0]["categories"]) if c["n_solutions"] == 1 else set())
        for s in use:
            if s != "?": sup_ck[s].add(c["checksum_id"])
sup_hr = collections.defaultdict(set)
for r in herd:
    for a in r["animals"]:
        if a["animal"]: sup_hr[a["animal"]].add(r["herd_row_id"])
    if r["M106_entry_id"]: sup_hr["M106"].add(r["herd_row_id"])
    if r["M106a_entry_id"]: sup_hr["M106~a"].add(r["herd_row_id"])
for c in herd_checks:
    if c["category_sign"] in ("M362", "M362~a", "M106"): sup_ck[c["category_sign"]].add(c["checksum_id"])
roles_auto = {r["sign"]: r for r in J("pass3/sign_roles.json")}
signs = []
for s, d in sorted(tok.items(), key=lambda kv: -kv[1]["freq"]):
    cur = SC.get(s, {})
    ck = sorted(sup_ck.get(s, [])); hr = sorted(sup_hr.get(s, []))
    tabs_sup = sorted({c.split("-")[2] for c in ck} | {h.split("-")[1] for h in hr})
    ra = roles_auto.get(s)
    kind = "compound" if s.startswith("|") else "lexical"
    rec = dict(sign_id=s, kind=kind, base_sign=re.sub(r"~\w+|@\w+", "", s) if kind == "lexical" else None, variant=(re.search(r"(~\w+|@\w+)$", s).group(1) if kind == "lexical" and re.search(r"(~\w+|@\w+)$", s) else None),
        frequency=d["freq"], n_tablets=len(d["tabs"]), entry_final_count=d["ents"], positions=dict(initial=d["initial"], medial=d["medial"], final=d["final"], solo=d["solo"], in_header=d["header"], on_reverse=d["reverse"]),
        numeral_system_of_entries_ending_in_sign=dict(d["final_sys"]),
        role=cur.get("role", "unclassified"), role_confidence=cur.get("confidence"), role_basis=cur.get("basis"), role_statement=cur.get("statement"),
        published_gloss=cur.get("gloss"), cdli_translation_evidence=[{"translation": k, "n_entries": v} for k, v in d["tr"].most_common(5)] or None,
        our_evidence=dict(checksum_ids=ck[:40], n_checksums=len(ck), herd_row_ids=hr[:40], n_herd_rows=len(hr), checks_balanced=ra["detail"].get("category_total_balanced", 0) if ra else 0,
                          checks_failed=ra["failed_checks"] if ra else 0, note=cur.get("evidence_note")),
        supporting_tablet_ids=tabs_sup[:40])
    signs.append(rec)
for n, d in sorted(numtok.items(), key=lambda kv: -kv[1]["freq"]):
    nm = "N%02d" % int(re.match(r"N(\d+)", n).group(1)) + re.sub(r"^N\d+", "", n).lower() if True else n
    vals = {sysn: tab[nm] for sysn, tab in cs.num_systems.items() if nm in tab}
    signs.append(dict(sign_id=n, kind="numeral", base_sign=None, variant=None, frequency=d["freq"], n_tablets=len(d["tabs"]), entry_final_count=None, positions=None,
        numeral_system_of_entries_ending_in_sign=None, role="numeral", role_confidence="confirmed", role_basis="numeral notation (Born et al. 2023 CAWL; Born's convert_susa.py value table)", role_statement=None,
        published_gloss=None, cdli_translation_evidence=None, our_evidence=None, numeral_values_by_system={k: rnd(v) for k, v in vals.items()}, supporting_tablet_ids=[]))

# ---------------------------------------------------------------- stats + findings
nB_valid = [c for c in checks if c["kind"] == "category_total" and c["counts_toward_validation"]]
S = dict(
    n_tablets_catalogue=len(cat), n_tablets_with_atf=len(tabs), n_tablets_with_text=sum(1 for t in tabs if t["entries"]), n_entries=len(corpus),
    n_numeral_entries_parsable=sum(1 for r in P2.values()), method_counts=dict(C(r["method"] for r in corpus)),
    cb_valid=len(nB_valid), cb_valid_pass=sum(1 for c in nB_valid if c["result"] == "pass"), cb_null=SUM3["null_balance_rate_random_total"],
    cb_all_pass=sum(1 for c in checks if c["kind"] == "category_total" and c["result"] == "pass"),
    cb_all_tested=sum(1 for c in checks if c["kind"] == "category_total" and c["result"] in ("pass", "fail", "inconclusive")),
    ga_tested=sum(1 for c in checks if c["kind"] == "grand_total"), ga_pass=sum(1 for c in checks if c["kind"] == "grand_total" and c["result"].startswith("pass")),
    ga_full=sum(1 for c in checks if c["kind"] == "grand_total" and c["result"] == "pass_full_sum"), ga_unique=sum(1 for c in checks if c["kind"] == "grand_total" and c.get("n_solutions") == 1),
    lock=LSUM, rate_search=dict(pairs=RATE["pairs"], hits=RATE["observed_hits"], null=RATE["null_mean_hits"]),
    n_restorations=len(rest), fetch=FETCH.get("extracted"), cdli_commit=FETCH.get("pinned_commit"), pass1={k: v for k, v in STAT.items()})
ht = collections.defaultdict(C)
for r in herd:
    for k, v in r["tests"].items(): ht[k][v] += 1
S["herd_tests_all"] = {k: dict(v) for k, v in ht.items()}
ht2 = collections.defaultdict(C)
for r in herd:
    if r["tablet_id"] in ("P008283", "P008295"):
        for k, v in r["tests"].items(): ht2[k][v] += 1
S["herd_tests_085_097"] = {k: dict(v) for k, v in ht2.items()}
# exclusivity of M106 / M106~a per row
both = sum(1 for r in herd if r["M106_entry_id"] and r["M106a_entry_id"]); one = sum(1 for r in herd if bool(r["M106_entry_id"]) != bool(r["M106a_entry_id"]))
S["herd_rows_both_M106_and_M106a"] = both; S["herd_rows_exactly_one"] = one
json.dump(S, open(f"{OUT}/stats.json", "w"), indent=1, default=str)
FIND = CUR("findings.json")
class Fm(dict):
    def __missing__(self, k): return "{" + k + "}"
flat = dict(S)
P1 = STAT.get("patterns_summary", {})
ht = S["herd_tests_085_097"]
g = lambda d, k: d.get(k, 0)
vt = J("pass3/numeral_lock_summary.json")
top = vt["variant_scan_C_vs_nonC_top"][0]
dues = collections.defaultdict(C)
for (tid_, rn_), r_ in hrow.items():
    pass
for tid_ in ("P008283", "P008295"):
    for i_, e_ in enumerate(tabs_by[tid_]["entries"]):
        if e_["surface"] == "obverse" and last_sign(e_) in ("M009", "M206~g", "M102~e", "M309~a"):
            v_ = cnt(e_)
            if v_ is not None: dues[last_sign(e_)][v_] += 1
dues_txt = "; ".join(f"{k} = {c.most_common(1)[0][0]:g} in {c.most_common(1)[0][1]} of {sum(c.values())} legible entries" for k, c in sorted(dues.items()))
vrows = list(csv.DictReader(open("pass2/voucher_template_rows.tsv", encoding="utf-8"), delimiter="\t"))
vr = [r for r in vrows if r.get("ratio")]
n14 = [r for r in corpus if r.get("n14_ge6")]
rows_8597 = [r for r in herd if r["tablet_id"] in ("P008283", "P008295")]
either = [r for r in rows_8597 if r["M106_entry_id"] or r["M106a_entry_id"]]
flat.update(
    unique=S["method_counts"]["unique"], cb_null_pct=round(100 * S["cb_null"], 1),
    mi_final=P1.get("MI_final_sign_vs_numsys", float("nan")), mi_final_perm=P1.get("MI_final_perm", float("nan")),
    mi_init=P1.get("MI_initial_sign_vs_numsys", float("nan")), mi_init_perm=P1.get("MI_initial_perm", float("nan")),
    n14_ge6_unique_C=sum(1 for r in n14 if r["method"] == "unique" and r["system"] == "C"), n14_ge6_ambiguous=sum(1 for r in n14 if r["method"] == "ambiguous"),
    lock_locked=vt["entries_locked_by_totals"], lock_prop=vt["plus_within_tablet_propagation"], lock_amb=vt["pass2_ambiguous"],
    lock_full=vt["gain_on_pass2_ambiguous"]["fully_resolved"], lock_cex=vt["gain_on_pass2_ambiguous"]["C_excluded_only (N14=10 locked)"],
    lock_contra=vt["pass2_inferred_labels_contradicted_by_totals"], lock_conf=vt["pass2_inferred_labels_confirmed_by_totals"],
    vs_best_p=top[0], vs_best_q=top[1],
    h_m106a_match=g(ht["M106a_equals_headcount_over_30"], "match"), h_m106a_testable=g(ht["M106a_equals_headcount_over_30"], "match") + g(ht["M106a_equals_headcount_over_30"], "mismatch"),
    h_m106_match=g(ht["M106_equals_headcount"], "match"), h_m106_testable=g(ht["M106_equals_headcount"], "match") + g(ht["M106_equals_headcount"], "mismatch"),
    rows_085_097_either=len(either), rows_085_097_both=sum(1 for r in either if r["M106_entry_id"] and r["M106a_entry_id"]),
    rows_085_097_one=sum(1 for r in either if bool(r["M106_entry_id"]) != bool(r["M106a_entry_id"])),
    lock_gain=vt['gain_on_pass2_ambiguous']['fully_resolved'] + vt['gain_on_pass2_ambiguous']['C_excluded_only (N14=10 locked)'],
    lock_gain_pct=round(100 * (vt['gain_on_pass2_ambiguous']['fully_resolved'] + vt['gain_on_pass2_ambiguous']['C_excluded_only (N14=10 locked)']) / vt['pass2_ambiguous'], 1),
    flat_dues=dues_txt, rs_hits=RATE["observed_hits"], rs_pairs=RATE["pairs"], rs_null=RATE["null_mean_hits"],
    voucher_half=sum(1 for r in vr if abs(float(r["ratio"]) - 0.5) < 1e-9), voucher_n=len(vr))
S["derived_numbers_for_findings"] = {k: v for k, v in flat.items() if k not in S}
json.dump(S, open(f"{OUT}/stats.json", "w"), indent=1, default=str)
def expand(sel):
    out = []
    for q in sel:
        f = q["file"]
        if f == "checksums":
            for c in checks:
                if "kind" in q and c["kind"] != q["kind"]: continue
                if "result" in q and c["result"] != q["result"]: continue
                if "result_prefix" in q and not c["result"].startswith(q["result_prefix"]): continue
                if "category_sign" in q and c["category_sign"] != q["category_sign"]: continue
                if "counts_toward_validation" in q and c["counts_toward_validation"] != q["counts_toward_validation"]: continue
                out.append(c["checksum_id"])
        elif f == "herd_rows":
            for r in herd:
                if "tablet_id" in q and r["tablet_id"] != q["tablet_id"]: continue
                if "test" in q and r["tests"][q["test"]] != q["value"]: continue
                out.append(r["herd_row_id"])
        elif f == "corpus":
            for r in corpus:
                if "method" in q and r["method"] != q["method"]: continue
                if "checksum_status" in q and r.get("checksum_status") != q["checksum_status"]: continue
                if q.get("flag") and not r.get(q["flag"]): continue
                out.append(r["entry_id"])
        elif f == "vouchers":
            out += sorted({r["tab"] for r in vr})
    return list(dict.fromkeys(out))
for f_ in FIND:
    f_["evidence_ids"] = list(dict.fromkeys(f_["evidence_ids"] + expand(f_.pop("evidence_select", []))))
for f in FIND:
    for k in ("statement", "evidence_note"):
        if f.get(k):
            f[k] = f[k].format_map(Fm(flat))

# ---------------------------------------------------------------- write
def wj(name, rows):
    with open(f"{OUT}/{name}", "w", encoding="utf-8") as fh:
        for r in rows: fh.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
    return len(rows)
cnts = {}
cnts["corpus.jsonl"] = wj("corpus.jsonl", corpus); cnts["tablets.jsonl"] = wj("tablets.jsonl", tabl); cnts["signs.jsonl"] = wj("signs.jsonl", signs)
cnts["checksums.jsonl"] = wj("checksums.jsonl", checks); cnts["restorations.jsonl"] = wj("restorations.jsonl", rest); cnts["herd_rows.jsonl"] = wj("herd_rows.jsonl", herd)
cnts["findings.jsonl"] = wj("findings.jsonl", FIND); cnts["sources.jsonl"] = wj("sources.jsonl", SRC)
if args.with_text:
    os.makedirs(HERE + "/data_full", exist_ok=True)
    with open(HERE + "/data_full/corpus.full.jsonl", "w", encoding="utf-8") as fh:
        for r in full_rows: fh.write(json.dumps(r, ensure_ascii=False) + "\n")

# ---------------------------------------------------------------- graph
nodes = {}; edges = []
def node(i, typ, **kw):
    if i not in nodes: nodes[i] = dict(id=i, type=typ, **kw)
def edge(a, b, rel, **kw): edges.append(dict(source=a, target=b, relation=rel, **kw))
for s in SRC: node(s["source_id"], "source", label=s["short"])
for r in signs:
    if r["role"] == "unclassified" and not (r["our_evidence"] and (r["our_evidence"]["n_checksums"] or r["our_evidence"]["n_herd_rows"])): continue
    if r["kind"] == "numeral": continue
    node("sign:" + r["sign_id"], "sign", label=r["sign_id"], frequency=r["frequency"])
    node("role:" + r["role"], "role", label=r["role"])
    edge("sign:" + r["sign_id"], "role:" + r["role"], "HAS_ROLE", confidence=r["role_confidence"], basis=r["role_basis"])
    if r["published_gloss"]:
        for sc in r["published_gloss"]["sources"]: edge("sign:" + r["sign_id"], sc["source_id"], "GLOSSED_BY", locator=sc.get("locator"), gloss=r["published_gloss"]["text"])
    for c in r["our_evidence"]["checksum_ids"] if r["our_evidence"] else []: edge("sign:" + r["sign_id"], "evidence:" + c, "SUPPORTED_BY")
    for h in r["our_evidence"]["herd_row_ids"] if r["our_evidence"] else []: edge("sign:" + r["sign_id"], "evidence:" + h, "SUPPORTED_BY")
for c in checks:
    node("evidence:" + c["checksum_id"], "checksum", label=c["checksum_id"], result=c["result"]); node("tablet:" + c["tablet_id"], "tablet", label=c["designation"])
    edge("evidence:" + c["checksum_id"], "tablet:" + c["tablet_id"], "ON_TABLET")
for r in herd:
    node("evidence:" + r["herd_row_id"], "herd_row", label=r["herd_row_id"]); node("tablet:" + r["tablet_id"], "tablet", label=r["designation"]); edge("evidence:" + r["herd_row_id"], "tablet:" + r["tablet_id"], "ON_TABLET")
for r in rest:
    node("evidence:" + r["restoration_id"], "restoration", label=r["restoration_id"], confidence=r["confidence"]); node("tablet:" + r["tablet_id"], "tablet", label=r["designation"])
    edge("evidence:" + r["restoration_id"], "tablet:" + r["tablet_id"], "ON_TABLET")
    for c in r["checksum_ids"]: edge("evidence:" + r["restoration_id"], "evidence:" + c, "DERIVED_FROM")
for f in FIND:
    node("finding:" + f["finding_id"], "finding", label=f["finding_id"], confidence=f["confidence"], open_literature_status=f["open_literature_status"])
    for e in f["evidence_ids"]:
        if re.fullmatch(r"P\d{6}", e): node("tablet:" + e, "tablet", label=e); edge("finding:" + f["finding_id"], "tablet:" + e, "ABOUT_TABLET")
        elif re.match(r"P\d{6}:", e): tt = e.split(":")[0]; node("tablet:" + tt, "tablet", label=tt); edge("finding:" + f["finding_id"], "tablet:" + tt, "ABOUT_TABLET", entry_id=e)
        else: edge("finding:" + f["finding_id"], "evidence:" + e, "CITES_EVIDENCE")
    for s in f.get("signs", []): edge("finding:" + f["finding_id"], "sign:" + s, "ABOUT_SIGN")
    for rf in f.get("open_literature_refs", []): edge("finding:" + f["finding_id"], rf["source_id"], "COMPARED_WITH", locator=rf.get("locator"), relation_kind=rf.get("relation"))
# drop dangling edges to signs/evidence that were not materialised
edges = [e for e in edges if e["source"] in nodes and e["target"] in nodes]
json.dump(dict(nodes=list(nodes.values()), edges=edges), open(f"{OUT}/graph.json", "w"), ensure_ascii=False)
with open(f"{OUT}/edges.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["source", "relation", "target", "confidence_or_note"])
    for e in edges: w.writerow([e["source"], e["relation"], e["target"], e.get("confidence") or e.get("locator") or e.get("relation_kind") or ""])
cnts["graph.json (nodes)"] = len(nodes); cnts["edges.csv"] = len(edges)
print(json.dumps(cnts, indent=1))
