# Errata and differences from the earlier working reports (passes 1 to 3)

This dataset was built from a clean re-run of the whole pipeline. A few numbers differ from the earlier
working reports in `FINDINGS.md` of the working directory (not part of this repository). The numbers here supersede them.

## Cause: ATF parser bug (fixed)

In the earlier parser, numerals written before the comma on a line were attached to the previous entry
(for example the `@top 1(N34)` notation), and per-entry numeral lists could be stale. The fix (`code/parse.py`)
resets the per-entry numeral list and adds a `num_broken` flag. Effects:

| Quantity | Earlier report | This dataset |
|---|---|---|
| Entries with parsable numerals | 8,398 | 8,534 |
| Unique numeral-system labels | 2,108 | 2,138 |
| Entries left ambiguous after context rules | 4,614 | 4,718 (see `stats.json: lock.pass2_ambiguous`) |
| Category totals that balance (intact members, gap-free obverse) | 20 of 50 (40%) | 22 of 50 (44%) |
| Shuffled-total null balance rate | 3.2% | 3.3% |
| Grand-total tablets with a balancing subset / full sum / unique subset | 44 / 34 / 20 | 47 / 37 / 22 (of 90 tested) |
| Entries locked by totals (+ propagation) | 248 (+21) | 262 (+22) |
| Gain on ambiguous entries (fully resolved + capacity excluded) | 47 + 76 = 123 | 50 + 76 = 126 (2.7%) |
| Context labels confirmed / contradicted by totals | 48 / 17 | 52 / 17 |
| Best variant pair (M243~j vs M243~ee), q-value | about 0.08 | 0.10 (no pair survives correction either way) |
| 1/30 search: hits among pairs, shuffled null | 10 (null 9.7) | 9 of 412 (null 9.1) |

The qualitative conclusions did not change.

## Corrections of wording

- Earlier reports labelled some results "new". Here every finding carries an `open_literature_status`, and nothing is called new.
  The checksum method itself (using reverse totals to test and restore numerals) is published prior art
  (Born et al. 2023 CAWL; Born 2023 thesis App. C; Vanderauwera 2026 preprint). What this dataset adds is the
  set of per-tablet test results, which we did not find in the open literature.
- Earlier reports leaned on snippets of Dahl 2005a that came from search results. This dataset does not use them;
  where a rule was attributed to Dahl, it is now cited to an open secondary source (Vanderauwera 2026, Born 2023 thesis) or marked "not found in open literature".
- P008173 (MDP 06 393): the M376 "restoration" equals the written value, so it is a consistency check
  (`is_restoration: false`), as in Born 2023 thesis App. C.2.
- The pass-1 numeral label "SDB" for any notation without capacity fractions was wrong (see F-004).

## Known open limitations

- N14/N23 values: Born's table gives N23 = 60, which forces system C for six or more N14 in one notation;
  Vanderauwera 2026 argues N23 is about 100 (decimal). Entries affected carry `n14_ge6: true` and `value_if_n14_is_10` (F-003).
- The Vanderauwera 2026 preprint is AI-assisted and not peer reviewed. We use it for context and for claims we could check against CDLI data. Where we contradict it (F-026), the evidence ids point to the tablet.
- "Not found in open literature" means: no hit in a keyword search of five open texts (`docs/open_literature_search_log.tsv`) and no statement found in the passages we read. It does not mean unpublished: paywalled and print sources were not read.
