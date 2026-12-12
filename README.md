# Proto-Elamite open annotation dataset

Structured, machine-readable annotations of the CDLI Proto-Elamite corpus (1,729 catalogue records, 1,571 with text, 11,476 line entries), keyed to CDLI P-numbers. It records what can be established from the accounting structure alone: which numeral system an entry uses, whether the reverse totals add up, which signs are counted and summed, how the herd accounts of Susa are booked. It is **structural analysis, not decipherment**. Nothing here claims a reading of any sign.

Status: version 0.1.0, generated 2026-12-12, published at https://github.com/lgcarrier/proto-elamite-open-dataset (mirrored at https://huggingface.co/datasets/lgcarrier/proto-elamite-open-dataset). The analyses were produced with AI assistance, are not peer reviewed, and use only open, publicly accessible data and literature.

## What is in it

| File | Rows | Content |
|---|---|---|
| `data/corpus.jsonl` | 11,476 | one line per ATF entry: ids, surface/line, final sign, numeral system candidates, value candidates per system, chosen system and method (unique 2,138; context 1,614; checksum-locked 97; ambiguous 4,685; no-numeral 2,859; unparsable 83). **No transliteration text.** |
| `data/tablets.jsonl` | 1,729 | catalogue data, seals, entry counts, gap-free flag, checksum results per tablet |
| `data/signs.jsonl` | 1,693 | per sign: frequency, positions, numeral-system profile, curated role (44 signs), confidence, open gloss with citation, our evidence |
| `data/checksums.jsonl` | 300 | total tests: 205 category totals, 90 grand totals, 5 herd totals, each with the arithmetic and result |
| `data/restorations.jsonl` | 19 | values restored from totals or herd rules, with justification and confidence (2 are consistency checks, not restorations) |
| `data/herd_rows.jsonl` | 32 | rows of the herd production accounts with the M106 / M106~a tests |
| `data/findings.jsonl` | 30 | findings: statement, confidence, evidence ids, status against the open literature, citations |
| `data/sources.jsonl` | 8 | open sources and their terms |
| `data/graph.json`, `data/edges.csv` | 830 nodes, 1,391 edges | sign – role – evidence – tablet – finding – source graph |
| `data/stats.json` | | counts, pinned CDLI commit, numbers used in findings |
| `schema.md` | | every field and vocabulary |
| `LICENSE-NOTES.md` | | CDLI licence analysis |
| `ERRATA.md` | | differences from the earlier working reports and known limitations |
| `docs/open_literature_search_log.tsv` | | the keyword searches behind every "not found in open literature" |
| `curated/` | | hand-written inputs: sources, 44 sign roles with locators, finding templates |
| `code/`, `scripts/` | | analysis code (MIT), fetch, build, validate and reproduce scripts |

### Pass 4 additions (local, not yet published)
- data/pass4/: sign_roles_pass4.tsv (48 signs, roles from reverse totals with null controls), totals_tests.jsonl (864 tests; ids and numbers only, no transliteration strings), tests_summary.json, domain_clusters.json.
- Findings F-031 to F-038 in findings.jsonl. Code in code/pass4/ (needs a work dir from scripts/reproduce.sh; set P4WORK).

## Licence of the data (short version)

CDLI's bulk dump has no licence file; its Terms of Use allow free re-use of text "according to common and fair academic practice" with attribution, and restrict images to non-commercial use. That is not CC0 or CC-BY, so **the transliterations are not redistributed**. Annotations are CC-BY-4.0, code is MIT. Run `scripts/reproduce.sh` to download the CDLI text and rebuild everything. Details and quotes: `LICENSE-NOTES.md`.

## How an AI agent should use it

1. Start with `llms.txt`, then `schema.md`. Load `findings.jsonl` and `sources.jsonl`; read `confidence` and `open_literature_status` before quoting a finding.
2. Treat a finding as a lead with evidence ids, not as a fact. Follow `evidence_ids` to `checksums.jsonl`, `herd_rows.jsonl`, `restorations.jsonl` and `corpus.jsonl`; re-do the sum yourself (`checksums.jsonl` stores every member value).
3. Join on `tablet_id` (P-number) and `entry_id`. To get the text, run `scripts/fetch_cdli.py`, then look up the entry in the ATF block of that P-number.
4. Use `corpus.jsonl.system` only when `method` is `unique` or `checksum-locked`; `context` labels are majority-based (17 of 69 context labels checked against totals were contradicted, F-013). Never treat `ambiguous` as decimal or sexagesimal.
5. Keep the vocabulary: `confirmed`, `tentative`, `speculative` describe structural claims. Say "not found in open literature", not "new". Report the confidence with any claim you pass on.

## How to contest it

- Re-run the arithmetic: for any `checksum_id`, the stored `member_values` and `total_value` per system must sum as stated (`scripts/validate.py` does this for the category totals).
- Change the numeral value table or the max-repetition rule in `code/pass2/numsys.py` and rebuild with `scripts/reproduce.sh`; compare `data/` with git diff.
- Collate the photographs or CDLI line art for any `speculative` or `tentative` finding (F-019, F-021 to F-023, F-030 explicitly need collation).
- Open an issue or a pull request with: finding id or entry id, what you checked, your result. Corrections to `curated/*.json` flow into `findings.jsonl` and `signs.jsonl` at the next build.
- Prior art we may have missed: the open-literature search is a keyword screen of five texts (below). Tell us the source and we will change the status.

## Limitations

- **N14/N23.** Under Born's table (N23 = 60), six or more N14 in one notation can only be system C; Vanderauwera 2026 argues N23 is about 100 (decimal). 171 entries are labelled C "unique" on that basis, and 30 stay ambiguous. They carry `n14_ge6` and `value_if_n14_is_10` (F-003).
- **Totals are a sparse crib.** Only 50 category totals have intact members and a gap-free obverse (22 balance; 3.3% when totals are shuffled between tablets). Locks cover about 2.7% of ambiguous entries (F-012).
- **The checksum method is published prior art** (Born et al. 2023, Born 2023 thesis, Vanderauwera 2026). Here, it is applied tablet by tablet and the results are catalogued.
- **"Not found in open literature" is not "unpublished".** It means no hit in the keyword screen of five open texts and nothing in the passages we read. Paywalled and print sources, including Dahl 2005a and the MDP volumes, were not read. `docs/open_literature_search_log.tsv` lists the queries and hit counts.
- **Glosses come from open sources only** and are cited with a locator. The Vanderauwera 2026 preprint is AI-assisted and not peer reviewed; it is used for context and, where we could, checked against CDLI data (it is contradicted once, F-026).
- Roles exist for 44 signs only. The 1,604 other lexical and compound signs are `unclassified`.
- Parser bug and earlier numbers: see `ERRATA.md`.
- Herd results rest on six damaged tablets (MDP 17 085, 097, 151, 182, 220, 476); several are speculative (F-021 to F-023).
- Images and line art are not included and not analysed here except one reading of a CDLI photograph (F-019).

## Reproduce

```bash
pip install -r requirements.txt
scripts/reproduce.sh                       # downloads ~240 MB from CDLI (Git LFS media URL, pinned commit), verifies SHA-256, rebuilds data/ and validates
scripts/reproduce.sh work --src DIR        # reuse cdli_cat.csv and cdliatf_unblocked.atf already downloaded to DIR
python3 scripts/validate.py                # integrity checks only
python3 scripts/open_lit_check.py          # re-run the open-literature keyword log (needs pdftotext)
```

The build is deterministic. A clean run reproduces the committed `data/` byte for byte (checked with two different hash seeds).

## Open sources and citations

- CDLI. Catalogue and transliteration bulk data, https://github.com/cdli-gh/data (commit d66b12b, 2023-10-11); terms: https://cdli.earth/terms-of-use. Cite CDLI and its web address, https://cdli.earth, when re-using text.
- Born, L., Kelley, K., Kambhatla, N., Chen, C., Sarkar, A. (2019). Sign Clustering and Topic Extraction in Proto-Elamite. Proc. LaTeCH-CLfL, 122–132. https://aclanthology.org/W19-2516/ (CC BY 4.0)
- Kelley, K., Born, L., Monroe, M. W., Sarkar, A. (2022). On newly proposed Proto-Elamite sign values. Iranica Antiqua 57, 1–25. https://doi.org/10.2143/IA.57.0.3291506
- Born, L., Monroe, M. W., Kelley, K., Sarkar, A. (2023). Disambiguating Numeral Sequences to Decipher Ancient Accounting Corpora. Proc. CAWL, 71–81. https://aclanthology.org/2023.cawl-1.9/ (CC BY 4.0)
- Born, L. O. (2023). Applications of Natural Language Processing to Archaeological Decipherment: A Survey of Proto-Elamite. PhD thesis, Simon Fraser University. https://summit.sfu.ca/item/37801
- Vanderauwera, F. (2026). Reading Proto-Elamite Accounting by Computation. Preprint v1 (AI-assisted, not peer reviewed). https://doi.org/10.5281/zenodo.24322538 (CC BY 4.0)
- Numeral value tables: Born, cdli-accounting-viz, https://github.com/mrlogarithm/cdli-accounting-viz (MIT), fetched at build time.

Full citations with licence terms: `data/sources.jsonl`. See `NOTICE` and `CITATION.cff`.
