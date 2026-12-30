# Status

**State:** done.

**Tests:** `uv run pytest`: `34 passed`

**Demo:** `uv run sdscheck demo` (offline, under a second, writes `demo/index.html`)

| Criterion | Evidence |
|---|---|
| 1. Reading | `test_four_ways_makers_write_one_entry`, `test_first_column_of_a_table_with_wrapped_rows`, `test_temperatures`, `study/first_run*.json` |
| 2. Federal table | `test_unknown_number_wrong_class_wrong_group_wrong_name`, `test_italic_words_are_not_part_of_the_name`, `study/seeded.json` |
| 3. Sections 2 and 14 | `test_corrosive_but_not_regulated`, `test_flammable_but_shipped_as_not_regulated`, `test_clean_sheets_have_no_findings`, `study/seeded.json` |
| 4. Unread is not clear | `test_missing_transport_is_unread_not_clear`, `test_two_sheets_in_one_file` |
| 5. Sources | `test_every_finding_carries_section_quote_and_link`, `scripts/verify.py` (17 of 17 quotes found) |
| 6. Versions | `test_revision`, `test_reordered_hazards_are_no_change`, `test_owed`, `study/revisions.json` |
| 7. Errors and offline demo | `test_exit_codes`, `test_a_short_download_is_refused`, `test_demo_is_self_contained` |

## Known gaps

- New layouts can be misread. Only 7 sheets from 3 other makers are left in the study, too few for a fair figure.
- No real pair of versions in the study had a changed hazard or transport entry.
- No shipping or safety specialist has read the rules.
- The planted errors are ours, and half of the sheets they went into were used while writing the checks.
