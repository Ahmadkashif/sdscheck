# Data sources and licences

All pages were read and all files fetched on 2026-12-31, a few at a time.

## Federal regulations (eCFR)

- **Source:** eCFR API, https://www.ecfr.gov/api/versioner/v1/full/2026-12-28/title-49.xml and title 29, for 49 CFR 171, 172.101, 172.203 and 173 and 29 CFR 1910.1200. To read: https://www.ecfr.gov/current/title-49/section-172.101
- **Terms:** GPO's Public Domain & Copyright Notice, https://www.govinfo.gov/about/policies: "Copyright protection under this title is not available for any work of the United States Government". The eCFR site says "programmatic access to these sites is limited to access to our extensive developer APIs", so only the API is used. Its web pages and pictures answered our few requests with a CAPTCHA, so they were not used.
- **In the repo:** 17 short quotes, and 12 rows of the table in `src/sdscheck/table_extract.json` for the made-up examples. The full table is downloaded by `sdscheck table` to your cache folder.

## NIST safety data sheets

- **Source:** 236 sheets from `https://tsapps.nist.gov/srmext/msds/`, picked at random before reading any. The list of file names came from the Internet Archive's index. Links are built from `study/picked.csv`.
- **Terms:** https://www.nist.gov/disclaimer: "With the exception of material marked as copyrighted, information presented on NIST sites are considered public information and may be distributed or copied."
- **In the repo:** no sheets. Values read from 98 of them, `study/labels.csv`.

## Older copies of those sheets

- **Source:** 54 copies from the Internet Archive, links in `study/older.csv`, fetched slowly by `scripts/archive.py`.
- **Terms:** the sheets are NIST's, as above. The Archive's terms page (https://archive.org/about/terms) shows its text only with JavaScript, so we did not read it.
- **In the repo:** links and a summary of what changed, no sheets.

## Sheets from other makers

- **Source:** the 7 links in `study/other_layouts.csv` and `study/fresh_layouts.csv`.
- **Terms:** these are the makers' copyright, and no copy is in the repo.
  - Methanex, https://www.methanex.com/terms-of-use: you may "view, copy, print, and otherwise distribute content from this website provided that: you use it for informational purposes only".
  - Safety-Kleen, https://www.safety-kleen.com/terms-of-use: reserves its rights and does not mention reading by software.
  - University of Vermont, https://www.uvm.edu/compliance/website-privacy-policy/terms-use: we found no rule on copying.
- **In the repo:** the link and a few facts from each, such as the UN number.

**Not used:** sheets hosted by Shimadzu and the University of Washington were read once and then taken out of the study, because their terms do not allow this use. Five more, from five other sites, were taken out because we could not read the sites' terms. Our copies of all seven are deleted. Alliance Chemical forbids automated reading, so none of its sheets were fetched. Spectrum Chemical refused our request.

## Examples

Every sheet, product and customer in `examples/` and the demo is made up.

The MIT licence covers the code, not the regulations or anyone's sheets.
