#!/usr/bin/env python3
"""Keyword search of the OPEN sources only; writes docs/open_literature_search_log.tsv.
This is what 'not found in open literature' means in findings.jsonl: no regex hit that states the claim, in these five texts.
Usage: python3 scripts/open_lit_check.py [--refs DIR]   (DIR holds <source_id>.txt; otherwise PDFs are downloaded and converted with pdftotext)
Absence of a hit is NOT proof of absence in the wider literature (paywalled and print sources were not read)."""
import argparse, json, os, re, subprocess, urllib.request
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URLS = {"SRC-BORN2019": "https://aclanthology.org/W19-2516.pdf",
        "SRC-KELLEY2022": "https://anoopsarkar.github.io/papers/pdf/IA57001.pdf",
        "SRC-BORN2023-THESIS": "https://summit.sfu.ca/_flysystem/fedora/2023-12/etd22782.pdf",
        "SRC-BORN2023-CAWL": "https://aclanthology.org/2023.cawl-1.9.pdf",
        "SRC-VANDERAUWERA2026": "https://zenodo.org/records/24322538/files/Vanderauwera_2026_proto-elamite_EN.pdf"}
ap = argparse.ArgumentParser(); ap.add_argument("--refs", default=os.path.join(HERE, "work", "refs")); a = ap.parse_args()
os.makedirs(a.refs, exist_ok=True)
txt = {}
for sid, url in URLS.items():
    t = os.path.join(a.refs, sid + ".txt")
    if not os.path.exists(t):
        pdf = os.path.join(a.refs, sid + ".pdf")
        if not os.path.exists(pdf): print("downloading", url); urllib.request.urlretrieve(url, pdf)
        subprocess.run(["pdftotext", "-layout", pdf, t], check=True)
    txt[sid] = open(t, encoding="utf-8", errors="ignore").read().split("\n")
qs = json.load(open(os.path.join(HERE, "curated", "open_lit_queries.json")))
os.makedirs(os.path.join(HERE, "docs"), exist_ok=True)
with open(os.path.join(HERE, "docs", "open_literature_search_log.tsv"), "w", encoding="utf-8") as f:
    f.write("query_id\tfinding_ids\tdescription\tregex\tsource_id\tn_matching_lines\tfirst_matches\n")
    for q in qs:
        rx = re.compile(q["regex"], re.I)
        for sid, lines in txt.items():
            hits = [re.sub(r"\s+", " ", l).strip()[:170] for l in lines if rx.search(l)]
            f.write("\t".join([q["query_id"], ",".join(q["finding_ids"]), q["description"], q["regex"], sid, str(len(hits)), " || ".join(hits[:3])]) + "\n")
print("wrote docs/open_literature_search_log.tsv")
