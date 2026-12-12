#!/usr/bin/env python3
"""Fetch the CDLI bulk dump (cdli-gh/data, pinned commit) and extract the Proto-Elamite subset.

Why this exists: CDLI publishes no machine-readable licence for its bulk dump (see LICENSE-NOTES.md),
so this repository does not redistribute the transliterations. Run this script to obtain them from CDLI.

Outputs (in --out, default work/raw):
  proto_elamite.atf   ATF blocks of all texts whose catalogue period contains "Proto-Elamite"
  pe_catalogue.json   {P-number: {designation, provenience, genre, museum_no, primary_publication, object_type, ...}}
  FETCH_INFO.json     source URLs, pinned commit, sha256 of everything downloaded/produced
Usage: python3 scripts/fetch_cdli.py [--out work/raw] [--src DIR_WITH_cdli_cat.csv_AND_cdliatf_unblocked.atf]
"""
import argparse, csv, hashlib, json, os, re, sys, urllib.request

COMMIT = "d66b12b065af39a57d640576b4c7e098db5dac7f"   # cdli-gh/data master, committed 2023-10-11T11:28:43Z
BASE = f"https://media.githubusercontent.com/media/cdli-gh/data/{COMMIT}/"
FILES = {"cdli_cat.csv": "2e3232f75325b61c4d1e788d4d8c074c6230a947aed422110f9f35a6e353d09c",
         "cdliatf_unblocked.atf": "2896ec253767fa07fcaa5424af6fc25d6a047dc30b99c95f99d57ce75384d836"}
KEEP = ["designation", "provenience", "genre", "museum_no", "primary_publication", "object_type",
        "seal_id", "period", "language", "material", "publication_date", "atf_source"]

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""): h.update(chunk)
    return h.hexdigest()

def get(name, dest_dir):
    dest = os.path.join(dest_dir, name)
    if not os.path.exists(dest):
        print("downloading", BASE + name, flush=True)
        urllib.request.urlretrieve(BASE + name, dest)
    return dest

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="work/raw")
    ap.add_argument("--src", default=None, help="directory that already holds the two CDLI files")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    src = a.src or os.path.join(a.out, "cdli_full"); os.makedirs(src, exist_ok=True)
    info = {"source_repo": "https://github.com/cdli-gh/data", "pinned_commit": COMMIT, "files": {}}
    paths = {}
    for n, want in FILES.items():
        p = os.path.join(src, n) if a.src else get(n, src)
        got = sha256(p); paths[n] = p
        info["files"][n] = {"sha256": got, "expected": want, "match": got == want}
        if got != want: print(f"WARNING: {n} differs from the pinned snapshot ({got})", file=sys.stderr)
    csv.field_size_limit(10 ** 9)
    cat = {}
    with open(paths["cdli_cat.csv"], encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if "Proto-Elamite" in (row.get("period") or ""):
                cat["P%06d" % int(row["id_text"])] = {k: row.get(k, "") for k in KEEP}
    txt = open(paths["cdliatf_unblocked.atf"], encoding="utf-8").read()
    blocks = [b for b in re.split(r"\n(?=&P)", txt) if re.match(r"&(P\d{6})", b) and re.match(r"&(P\d{6})", b).group(1) in cat]
    atf = "\n".join(blocks)
    if not atf.endswith("\n"): atf += "\n"
    open(os.path.join(a.out, "proto_elamite.atf"), "w", encoding="utf-8").write(atf)
    json.dump(cat, open(os.path.join(a.out, "pe_catalogue.json"), "w"), indent=0)
    info["extracted"] = {"catalogue_records": len(cat), "atf_blocks": len(blocks),
        "proto_elamite.atf_sha256": sha256(os.path.join(a.out, "proto_elamite.atf"))}
    json.dump(info, open(os.path.join(a.out, "FETCH_INFO.json"), "w"), indent=1)
    print(json.dumps(info["extracted"]))

if __name__ == "__main__":
    main()
