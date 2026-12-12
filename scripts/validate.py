#!/usr/bin/env python3
"""Load every data file and check schema, vocabularies, referential integrity and re-computable arithmetic.
Usage: python3 scripts/validate.py [DATA_DIR]      (exit code 1 on any failure)"""
import csv, json, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "data")
errs = []; warns = []
def err(m): errs.append(m)
def load(n): return [json.loads(l) for l in open(os.path.join(D, n), encoding="utf-8") if l.strip()]
corpus, tablets, signs, checks = load("corpus.jsonl"), load("tablets.jsonl"), load("signs.jsonl"), load("checksums.jsonl")
rests, herd, finds, srcs = load("restorations.jsonl"), load("herd_rows.jsonl"), load("findings.jsonl"), load("sources.jsonl")
graph = json.load(open(os.path.join(D, "graph.json"), encoding="utf-8")); stats = json.load(open(os.path.join(D, "stats.json")))
edges_csv = list(csv.reader(open(os.path.join(D, "edges.csv"), encoding="utf-8")))[1:]

CONF = {"confirmed", "tentative", "speculative"}
OLS = {"published_in_open_literature", "partially_published_in_open_literature", "replication_of_open_literature", "not_found_in_open_literature", "contradicts_open_literature", "internal_correction_or_limitation"}
METHODS = {"unique", "context", "checksum-locked", "ambiguous", "no-numeral", "unparsable-notation"}
ROLES = {"summed_animal", "summed_product", "summed_person_or_worker", "summed_unglossed_category", "summed_other_item", "herd_product_counted_per_animal", "herd_product_rate_per_animal", "flat_due",
         "header", "person_marker", "qualifier_slot", "outside_sum_candidate", "numeral", "unclassified"}
RESULTS = {"pass", "fail", "inconclusive", "untestable", "pass_full_sum", "pass_partial_subset", "pass_with_rule_restoration", "pass_with_total_restoration", "constraint"}
REQ = {
 "corpus": (corpus, ["entry_id", "tablet_id", "idx", "surface", "line", "is_header", "is_broken", "n_signs", "method", "system", "candidate_systems", "value_candidates", "signs", "numerals_raw", "text_included"]),
 "tablets": (tablets, ["tablet_id", "designation", "provenience", "has_atf", "has_text", "entry_count", "seals", "checksum_ids"]),
 "signs": (signs, ["sign_id", "kind", "frequency", "n_tablets", "role", "role_confidence", "published_gloss", "our_evidence"]),
 "checksums": (checks, ["checksum_id", "kind", "tablet_id", "total_entry_id", "member_entry_ids", "result", "arithmetic"]),
 "restorations": (rests, ["restoration_id", "kind", "is_restoration", "tablet_id", "entry_id", "written", "restored_values_by_system", "justification", "confidence"]),
 "herd_rows": (herd, ["herd_row_id", "tablet_id", "animals", "headcount_total", "tests"]),
 "findings": (finds, ["finding_id", "statement", "confidence", "open_literature_status", "evidence_ids", "open_literature_refs"]),
 "sources": (srcs, ["source_id", "citation", "url", "license_or_terms"])}
for name, (rows, fields) in REQ.items():
    for r in rows:
        for f in fields:
            if f not in r: err(f"{name}: record {r.get(name[:-1] + '_id', r.get('entry_id', '?'))} lacks field {f}")
ID = {"corpus": "entry_id", "tablets": "tablet_id", "signs": "sign_id", "checksums": "checksum_id", "restorations": "restoration_id", "herd_rows": "herd_row_id", "findings": "finding_id", "sources": "source_id"}
for name, (rows, _) in REQ.items():
    ids = [r[ID[name]] for r in rows]
    if len(ids) != len(set(ids)): err(f"{name}: duplicate ids ({len(ids) - len(set(ids))})")
S = {n: {r[ID[n]] for r in REQ[n][0]} for n in REQ}
# vocabularies
for r in corpus:
    if r["method"] not in METHODS: err(f"corpus {r['entry_id']}: bad method {r['method']}")
    if r["system"] is not None and r["system"] not in "SDBC": err(f"corpus {r['entry_id']}: bad system")
    if r["system"] and r["system"] not in r["candidate_systems"]: err(f"corpus {r['entry_id']}: system not among candidates")
    if r["method"] in ("unique", "context", "checksum-locked") and not r["system"]: err(f"corpus {r['entry_id']}: labelled method without system")
    if not r["text_included"] and (r["signs"] is not None or r["numerals_raw"] is not None): err(f"corpus {r['entry_id']}: transliteration text present but text_included is false")
    if r["tablet_id"] not in S["tablets"]: err(f"corpus {r['entry_id']}: unknown tablet")
    for c in r.get("checksum_ids", []):
        if c not in S["checksums"]: err(f"corpus {r['entry_id']}: unknown checksum {c}")
for r in signs:
    if r["role"] not in ROLES: err(f"signs {r['sign_id']}: bad role {r['role']}")
    if r["role_confidence"] is not None and r["role_confidence"] not in CONF: err(f"signs {r['sign_id']}: bad confidence")
    if r["role"] not in ("unclassified",) and r["role_confidence"] is None: err(f"signs {r['sign_id']}: role without confidence")
    g = r["published_gloss"]
    for s in (g or {}).get("sources", []):
        if s["source_id"] not in S["sources"]: err(f"signs {r['sign_id']}: unknown source {s['source_id']}")
    ev = r["our_evidence"] or {}
    for c in ev.get("checksum_ids", []):
        if c not in S["checksums"]: err(f"signs {r['sign_id']}: unknown checksum {c}")
    for h in ev.get("herd_row_ids", []):
        if h not in S["herd_rows"]: err(f"signs {r['sign_id']}: unknown herd row {h}")
    for t in r.get("supporting_tablet_ids", []):
        if t not in S["tablets"]: err(f"signs {r['sign_id']}: unknown tablet {t}")
for r in checks:
    if r["result"] not in RESULTS: err(f"checksums {r['checksum_id']}: bad result")
    if r["tablet_id"] not in S["tablets"]: err(f"checksums {r['checksum_id']}: unknown tablet")
    for e in [r["total_entry_id"]] + r["member_entry_ids"]:
        if e not in S["corpus"]: err(f"checksums {r['checksum_id']}: unknown entry {e}")
        elif not e.startswith(r["tablet_id"] + ":"): err(f"checksums {r['checksum_id']}: entry {e} on another tablet")
    for x in r.get("restoration_ids", []):
        if x not in S["restorations"]: err(f"checksums {r['checksum_id']}: unknown restoration {x}")
    if r["kind"] == "category_total":                      # re-verify the arithmetic from the stored member values
        for f, p in r["per_system"].items():
            ok = p["member_sum"] is not None and p["total_value"] is not None and abs(sum(v for v in p["member_values"]) - p["total_value"]) < 1e-5 * max(1, p["total_value"]) if None not in p["member_values"] else False
            if ok != p["balanced"]: err(f"checksums {r['checksum_id']}: stored balance flag for {f} does not match its numbers")
            if p["balanced"] != (f in r["passing_systems"]): err(f"checksums {r['checksum_id']}: passing_systems inconsistent")
        if (r["result"] == "pass") != bool(r["passing_systems"]) and r["result"] in ("pass", "fail"): err(f"checksums {r['checksum_id']}: result vs passing systems")
for r in rests:
    if r["confidence"] not in CONF: err(f"restorations {r['restoration_id']}: bad confidence")
    if r["entry_id"] not in S["corpus"]: err(f"restorations {r['restoration_id']}: unknown entry")
    for c in r["checksum_ids"]:
        if c not in S["checksums"]: err(f"restorations {r['restoration_id']}: unknown checksum {c}")
for r in herd:
    for a in r["animals"]:
        if a["entry_id"] not in S["corpus"]: err(f"herd_rows {r['herd_row_id']}: unknown entry")
    for k in ("M106_entry_id", "M106a_entry_id"):
        if r[k] and r[k] not in S["corpus"]: err(f"herd_rows {r['herd_row_id']}: unknown {k}")
    for k, v in r["tests"].items():
        if v not in ("match", "mismatch", "untestable"): err(f"herd_rows {r['herd_row_id']}: bad test value")
EVID = S["checksums"] | S["restorations"] | S["herd_rows"] | S["tablets"] | S["corpus"]
for f in finds:
    if f["confidence"] not in CONF: err(f"findings {f['finding_id']}: bad confidence")
    if f["open_literature_status"] not in OLS: err(f"findings {f['finding_id']}: bad open_literature_status {f['open_literature_status']}")
    if re.search(r"\{[A-Za-z_0-9:.]+\}", f["statement"]): err(f"findings {f['finding_id']}: unformatted placeholder in statement")
    if re.search(r"\bnew\b", f["statement"] + " " + f["open_literature_status"], re.I): err(f"findings {f['finding_id']}: uses the word 'new' (use 'not found in open literature')")
    for e in f["evidence_ids"]:
        if e not in EVID: err(f"findings {f['finding_id']}: unresolved evidence id {e}")
    for s in f["signs"]:
        if s not in S["signs"]: err(f"findings {f['finding_id']}: unknown sign {s}")
    for rf in f["open_literature_refs"]:
        if rf["source_id"] not in S["sources"]: err(f"findings {f['finding_id']}: unknown source {rf['source_id']}")
    if f["open_literature_status"] == "not_found_in_open_literature" and not f.get("open_literature_queries") and f["finding_id"] not in ("F-019",): warns.append(f"{f['finding_id']}: 'not found' without a logged search query")
# graph
N = {n["id"] for n in graph["nodes"]}
if len(N) != len(graph["nodes"]): err("graph: duplicate node ids")
for e in graph["edges"]:
    if e["source"] not in N or e["target"] not in N: err(f"graph: dangling edge {e['source']} -> {e['target']}")
if len(edges_csv) != len(graph["edges"]): err("edges.csv row count differs from graph.json")
# stats
if stats["n_entries"] != len(corpus): err("stats.n_entries differs from corpus.jsonl")
if stats["n_tablets_catalogue"] != len(tablets): err("stats.n_tablets_catalogue differs from tablets.jsonl")
print("%-18s %7s" % ("file", "rows"))
for n, (rows, _) in REQ.items(): print("%-18s %7d" % (n + ".jsonl", len(rows)))
print("%-18s %7d nodes, %d edges" % ("graph.json", len(graph["nodes"]), len(graph["edges"])))
for w in warns: print("WARN", w)
if errs:
    print(f"\n{len(errs)} problem(s):"); [print(" -", e) for e in errs[:60]]; sys.exit(1)
print("\nOK: schema, vocabularies, referential integrity and re-computable arithmetic all pass.")
