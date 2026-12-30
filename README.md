# sdscheck

A safety data sheet states a product's hazards in section 2 and how to ship it in section 14, and the two are often edited apart. sdscheck reads both, compares them with each other and with the US hazardous materials table, and shows what changed between two versions of a sheet.

![Demo page: a made-up scale remover whose packing group is not allowed by the federal table](demo/screenshot.png)

**Not legal, tax or medical advice.** A clear result is not proof that a sheet is right.

## Quick start

```sh
uv run sdscheck demo                                  # offline, writes demo/index.html
uv run sdscheck table                                 # once: download the full federal table
uv run sdscheck check your-sheet.pdf                  # exit code 1 if there is a conflict
uv run sdscheck diff old.pdf new.pdf
uv run sdscheck owed new.pdf --shipments shipments.csv --sent sent.csv
```

PDFs need `pdftotext` (poppler-utils). Without the full table only the made-up examples can be checked, and other sheets give an error. `examples/` shows the two CSV formats.

## How it works

1. The sheet is split at its numbered headings. Patterns read the hazard classes, the first US transport entry, the flash and boiling points and the date.
2. The UN number, name, class and packing group are looked up in 49 CFR 172.101.
3. Section 2 is compared with section 14. Example: skin corrosion category 1 should not ship as "not regulated".
4. Each finding carries its section, a quote and a link:
   - `conflict`: two statements cannot both be right.
   - `look`: unusual, but an exception may explain it.
   - `unread`: the tool could not read it. It never calls that clear.

`owed` lists customers who got a shipment after the update without the new sheet, from 29 CFR 1910.1200(g)(7)(i).

No language model is used.

## Measured results

**Planted errors.** We put one error at a time into 37 real hazardous sheets from NIST, a US government lab. The simple check looks section 14 up in the federal table and nothing else.

| Error | sdscheck | Of those, as `conflict` | Table lookup only |
|---|---|---|---|
| One wrong digit in the UN number | 37 of 37 | 37 | 27 of 37 |
| Another class in section 14 | 37 of 37 | 37 | 37 of 37 |
| Another packing group in section 14 | 30 of 31 | 24 | 18 of 31 |
| Section 14 says not regulated | 37 of 37 | 29 | 0 of 37 |
| Section 14 copied from another product | 37 of 37 | 29 | 0 of 37 |
| Transport hazards missing from section 2 | 35 of 37 | 0 | 0 of 37 |

Unchanged, one of the 37 is flagged: its flash point reads 40 °C and 40 °F. The errors are ours, not ones found in the wild, and 19 of the 37 sheets were also used while writing the checks.

**Reading the fields.** On 98 NIST sheets not seen before, all in one layout, sdscheck read 339 of 349 fields correctly. A simple reader with one search pattern per field read 327. **So on one maker's uniform sheets the simple reader is nearly as good**, and it read the hazard classes slightly better (30 of 32 sheets against 29). The correct values were written down by hand by the tool's author, before running it. We fixed most of the misses afterwards.

**Other makers: no figure.** We also tried sheets from other makers and fixed what they showed. Then we removed five because we could not read their sites' terms, and two because the terms do not allow this use. None was removed for its score. The seven left come from three makers, some of whose layouts we had already worked on, so they are too few for a fair figure. The counts are in `study/`.

**Real sheets flagged.** In the 98, the first run gave two conflicts. One was a false alarm: we misread a second hazard class, since fixed. The other is real: the sheet uses UN3245, which the table we downloaded does not have.

**Real revisions.** We compared 54 archived older copies with today's sheets. 53 had changed text, and no hazard class or transport entry changed. So a plain text comparison would have asked for 53 reviews and sdscheck for none. We checked that zero against the raw text of both sections. It also means that real pairs could not test how well `diff` finds a change.

```sh
uv run python scripts/study.py         # these need data/, see DATA_LICENSES.md
uv run python scripts/seeded.py
uv run python scripts/verify.py        # finds all 17 quotes in the regulations
```

## Limits

- **New layouts will be misread.** Look at `sdscheck read sheet.pdf` before you trust a result. Scans have no text and give an error.
- US road rules only. Air, sea and other countries' rules differ.
- Exceptions (small quantities, thick liquids, combustible liquids) are not worked out. The finding says so where one is likely.
- A UN number, name, class and group can all agree and still be wrong for the product.
- Mixtures are not classified from their ingredients.
- Only the first sheet in a file is read, and the tool says when there are more.
- `owed` matches product names exactly, apart from capitals and spaces.
- OSHA's own table of flammable liquid categories is a picture we could not open, so that cut-off is not checked.

## Data

Federal regulations as of 2026-12-28. The repo has links to real sheets, never the sheets. See [DATA_LICENSES.md](DATA_LICENSES.md).

## Licence

MIT, for the code.
