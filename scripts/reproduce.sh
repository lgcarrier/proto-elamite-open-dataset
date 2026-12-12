#!/usr/bin/env bash
# Rebuild everything from CDLI. Usage: scripts/reproduce.sh [WORKDIR=work] [--src DIR]
#   --src DIR : reuse already downloaded cdli_cat.csv + cdliatf_unblocked.atf from DIR (skips ~240 MB download)
# Needs: python3, numpy, scipy, scikit-learn, git (see requirements.txt). Writes data/ in the repo. Full text is never written unless FULLTEXT=1.
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${1:-$HERE/work}"; shift || true
SRC=""
while [ $# -gt 0 ]; do case "$1" in --src) SRC="$2"; shift 2;; *) echo "unknown arg $1"; exit 2;; esac; done
ACCVIZ_URL="https://github.com/mrlogarithm/cdli-accounting-viz.git"      # MIT, Logan Born (value tables for numeral systems)
ACCVIZ_COMMIT="17d1f0d0be987104ef635e07627fa94f34dc9b7c"
mkdir -p "$WORK"; cd "$WORK"
python3 "$HERE/scripts/fetch_cdli.py" --out "$WORK/raw" ${SRC:+--src "$SRC"}
[ -d accviz ] || { git clone -q "$ACCVIZ_URL" accviz; git -C accviz checkout -q "$ACCVIZ_COMMIT"; }
mkdir -p pass2 pass3 stats
cp "$HERE/code/parse.py" .; cp "$HERE"/code/pass2/*.py pass2/; cp "$HERE"/code/pass3/*.py pass3/
cp "$HERE"/code/pass1/*.py . 
python3 parse.py > /dev/null                       # corpus_clean.json, corpus_entries.tsv, corpus_stats.json
python3 pass2/numsys.py > /dev/null                # pass2/entry_systems.json (numeral-system labels)
( cd pass3
  python3 totals.py && python3 classify.py > /dev/null && python3 numlock.py > /dev/null \
  && python3 restore.py > /dev/null && python3 yields.py > /dev/null && python3 rate_search.py > /dev/null )
python3 pass2/herd_arith.py > pass2/herd_arith_output.txt
python3 pass2/voucher_template.py > pass2/voucher_template_output.txt || true
for f in analysis analysis2 analysis3 analysis4; do python3 $f.py > /dev/null; done   # pass-1 statistics (stats/)
python3 "$HERE/scripts/build_dataset.py" --work "$WORK" --out "$HERE/data" ${FULLTEXT:+--with-text}
python3 "$HERE/scripts/validate.py"
