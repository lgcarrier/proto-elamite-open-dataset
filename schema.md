# Schema

All `*.jsonl` files hold one JSON object per line, UTF-8. All ids are strings. `null` means "not applicable or not known".
`scripts/validate.py` checks every rule below that can be checked mechanically.

## ID formats

| Id | Format | Example |
|---|---|---|
| `tablet_id` | CDLI P-number | `P008295` (MDP 17, 097) |
| `entry_id` | `<tablet_id>:<surface>[.c<column>]:<line>` + `#n` if the same line label repeats | `P008295:obverse:6.a2`, `P009296:reverse.c1:1` |
| `sign_id` | Meriggi M-number, `~x` variant, `\|A+B\|` compound as in CDLI | `M106~a`, `\|M362+M059\|` |
| `checksum_id` | `CS-B-<tablet>-<line index>` category total; `CS-A-…` grand total; `CS-H-<tablet>-<sign>` herd total | `CS-B-P008173-7` |
| `restoration_id` | `RS-C-<tablet>-<n>` from a category total; `RS-H-…` from herd rules | `RS-C-P009006-2` |
| `herd_row_id` | `HR-<tablet>-<row>` | `HR-P008283-12` |
| `finding_id` | `F-###` | `F-016` |
| `source_id` | `SRC-…` | `SRC-BORN2023-CAWL` |

`entry_id` and `idx`: `idx` is the 0-based position of the entry inside its tablet (header lines included).

## Vocabularies

- `confidence`: `confirmed` = at least about 5 independent rows or checks, or an exact total, and no counterexample; `tentative` = fewer, or a single balance (a single balance has about a 3% chance rate, see `stats.json: cb_null`); `speculative` = one-off, damaged or conflicting evidence. These describe the structural claim, not a reading of the script.
- `polarity` (findings): `positive` (something holds), `negative` (something we looked for does not hold), `limitation` (a caveat about the method or data).
- `open_literature_status` (findings): `published_in_open_literature`, `partially_published_in_open_literature`, `replication_of_open_literature` (we re-derive a published result), `contradicts_open_literature`, `not_found_in_open_literature` (see limits in README), `internal_correction_or_limitation`. There is no status for "new".
- Numeral systems: `S` sexagesimal, `D` decimal, `B` bisexagesimal, `C` capacity. Value tables are Born's (`convert_susa.py`, MIT).
- `method` (corpus): `unique` = only one system is valid under the max-repetition rule (a unit is written at most next/unit − 1 times); `context` = same tablet and same final sign, or corpus-wide majority (≥3 cases, ≥80%) of unambiguous entries with that final sign; `checksum-locked` = a balancing total (or within-tablet propagation) leaves one system; `ambiguous`; `no-numeral`; `unparsable-notation`.
- `role` (signs): `summed_animal`, `summed_product`, `summed_person_or_worker`, `summed_unglossed_category`, `summed_other_item`, `herd_product_counted_per_animal` (plain M106), `herd_product_rate_per_animal` (M106~a), `flat_due`, `header`, `person_marker`, `qualifier_slot`, `outside_sum_candidate`, `numeral`, `unclassified`. Role names are descriptive, not readings.
- Checksum `result`: `pass`, `fail`, `inconclusive` (broken members or total), `untestable`; grand totals: `pass_full_sum`, `pass_partial_subset`, `fail`; herd totals: `constraint`, `pass_with_rule_restoration`, `pass_with_total_restoration`.

## corpus.jsonl (11,476 rows, one per ATF entry)

| Field | Meaning |
|---|---|
| `entry_id`, `tablet_id`, `idx`, `surface`, `column`, `line` | position; `surface` = obverse, reverse, top, left, … |
| `is_header` | first-line header entry (no counted object) |
| `is_broken` | at least one sign or numeral is lost or only partly legible in the numerals part; `is_damaged` any damage flag in the line |
| `n_signs`, `final_sign` | number of non-numeral signs; the last non-numeral sign (the counted object, usually) |
| `n_numeral_tokens` | numeral tokens on the line |
| `candidate_systems_notation` | systems whose notation allows these numerals |
| `candidate_systems` | systems left after the max-repetition rule and the locks |
| `value_candidates` | `{system: value}` in the unit of that system (capacity: grain units; fractions as decimals) |
| `system`, `method` | final label and how it was obtained; `null` system when ambiguous |
| `context_basis` | text of the context rule that fired (method `context`) |
| `pass2_system`, `pass2_method` | the label before checksum locking (`unique`, `tablet-object`, `corpus-object`, `ambiguous`) |
| `checksum_ids`, `checksum_status`, `lock_source` | tests the entry takes part in; status `resolves`, `narrows`, `confirms`, `contradicts-context`, `no-change`; `lock_source` = `checksum` or `propagation` |
| `n14_ge6`, `value_if_n14_is_10` | six or more N14 in one notation (system C forced under Born's table; see N14/N23 note in README); value if N14 repeats as decimal |
| `translation_en_count` | number of CDLI English translation lines attached to the entry (text not shipped) |
| `signs`, `numerals_raw`, `cdli_translation_en` | **always `null`** in the shipped data; filled only in `data_full/` when built with `--with-text` |
| `text_included` | false in the shipped data |

## tablets.jsonl (1,729 rows, all Proto-Elamite catalogue records)

Catalogue fields from CDLI (`designation`, `provenience`, `genre`, `object_type`, `museum_no`, `primary_publication`, `publication_date`, `catalogue_seal_id`, `cdli_url`), plus: `has_atf`, `has_text`, `entry_count`, `numeral_entry_count`, `n_obverse_entries`, `n_reverse_entries`, `obverse_gap_free` (no recorded gap on the obverse, needed for a total to be a fair test), `header_entry_ids`, `total_line_entry_ids`, `has_bare_1N34_notation`, `seals` (`seal_id` PES…, `uncertain`), `unidentified_seal_marks`, `has_seal_impression`, `translation_line_count`, `checksum_ids`, `checksum_pass`, `checksum_fail`, `checksum_inconclusive`. `header_signs` is `null` in the shipped data.

## signs.jsonl (1,693 rows)

`sign_id`, `kind` (lexical, compound, numeral), `base_sign`, `variant`, `frequency`, `n_tablets`, `entry_final_count`, `positions` (initial, medial, final, solo, in_header, on_reverse), `numeral_system_of_entries_ending_in_sign` (counts by method-labelled system), `role`, `role_confidence`, `role_basis`, `role_statement`, `published_gloss` (`text` + `sources[{source_id, locator}]`, open sources only, `null` if none), `our_evidence` (`checksum_ids`, `herd_row_ids`, counts), `supporting_tablet_ids`, `cdli_translation_evidence` (short CDLI translation strings with counts). Only 44 signs have a curated role; the rest are `unclassified`.

## checksums.jsonl (300 rows)

Common: `checksum_id`, `kind` (`category_total`, `grand_total`, `herd_total`), `tablet_id`, `designation`, `total_entry_id`, `total_numerals`, `category_sign`, `member_entry_ids`, `n_members`, `n_broken_members`, `obverse_gap_free`, `passing_systems`, `result`, `counts_toward_validation`, `arithmetic` (human-readable sum). 
- `category_total`: `per_system` = `{S|D|B|C: {member_values, member_sum, total_value, balanced}}`. `counts_toward_validation` is true only with all members intact, a gap-free obverse and result pass/fail; these 50 tests give the 22/50 rate and the 3.3% shuffled-total null.
- `grand_total`: `categories` (sign → entry ids), `solutions` (`{system, categories}` balancing subsets), `n_solutions`, `full_sum_systems`.
- `herd_total`: the M106, M106~a and M362 reverse totals of MDP 17 085/097 against their row sums; `per_system` null.

## restorations.jsonl (19 rows)

`restoration_id`, `kind`, `is_restoration` (false when the written value already equals the implied one), `tablet_id`, `entry_id`, `target`, `written` (raw numerals; short), `written_partial_value`, `restored_values_by_system`, `justification`, `checksum_ids`, `confidence`, `caveat`.

## herd_rows.jsonl (32 rows)

One row per herd row of the herd production accounts (MDP 17 085, 097, 151, 182, 220; the 476 account is only used for the reverse totals, F-018): `animals` (entry id, animal sign, count, `count_damaged`), `headcount_total`, `adult_female_count`, `M106_entry_id`, `M106_value`, `M106a_entry_id`, `M106a_value_C`, `M106a_value_x30`, `tests` (`M106_equals_headcount`, `M106a_equals_headcount_over_30`, `M106a_equals_adult_females_over_30`: `match`, `mismatch`, `untestable`), `any_damage`, `note`.

## findings.jsonl (38 rows)

`finding_id`, `title`, `category`, `source_pass`, `statement` (all numbers are computed from the data at build time), `confidence`, `polarity`, `open_literature_status`, `open_literature_refs` (`source_id`, `locator`, `relation`), `open_literature_queries` (ids in `docs/open_literature_search_log.tsv`), `evidence_ids` (any of: checksum, restoration, herd row, tablet, entry ids), `signs`, `caveats`, `reproduced_by`.

## sources.jsonl (8 rows)

Open sources only: `source_id`, `short`, `citation`, `url`, `doi`, `license_or_terms`, `access`, `peer_review`, `role`.

## graph.json and edges.csv

`graph.json`: `{nodes: [{id, type, label, …}], edges: [{source, target, relation, …}]}`. Node ids are prefixed: `sign:M288`, `role:summed_product`, `tablet:P008295`, `evidence:CS-B-…`, `finding:F-006`, source ids unprefixed. Node types: sign, role, tablet, checksum, restoration, herd_row, finding, source. Relations: `HAS_ROLE` (sign → role, with confidence and basis), `GLOSSED_BY` (sign → source), `SUPPORTED_BY` (sign → evidence), `ON_TABLET` (evidence → tablet), `CITES_EVIDENCE` and `ABOUT_TABLET` and `ABOUT_SIGN` (finding → …), `COMPARED_WITH` (finding → source), `DERIVED_FROM` (restoration → checksum). Only signs with a role or evidence appear. `edges.csv` repeats the edges as `source,relation,target,confidence_or_note`.

## stats.json

Counts and summary numbers used by findings (`derived_numbers_for_findings`), the pinned CDLI commit and the fetch record.

## data/pass4/
- totals_tests.jsonl: one row per reverse-total test. Fields: t (tablet), desig, kind (last, contains, base, last_noM370, exact, system), sign (reverse final sign or <untagged>), rev_index, members (entry indices), n_members, n_obverse_numeric, covers_all, n_broken, gapfree, result, passing_systems, sums ({system: [member_sum, total]}), valid, testable, p_null_shuffled_total, p_null_random_members.
- sign_roles_pass4.tsv: sign, proposed_role, domain, cap_frac, half_frac, test counts, p-values, evidence_tablets (P-numbers), confidence, literature_status, literature_ref, already_curated.
