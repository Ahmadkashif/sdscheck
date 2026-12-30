"""Rebuild data/table.json from the saved eCFR XML, and the short extract the made-up sheets need."""
import json, sys
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from sdscheck.table import DATE, LINK, parse
rows = parse((root / "data/law/hmt.xml").read_text())
(root / "data/table.json").write_text(json.dumps({"source": LINK, "as_of": DATE, "complete": True, "rows": rows}))
assert "UN1291" not in {r["id"] for r in rows}
keep = [{k: v for k, v in r.items() if k != "special"} for r in rows if r["id"] in ("UN1090", "UN1219", "UN1263", "UN1789", "UN1791")]
(root / "src/sdscheck/table_extract.json").write_text(json.dumps({"source": LINK, "as_of": DATE, "complete": False,
    "note": "A short extract for the made-up example sheets only. 'sdscheck table' downloads the full table.", "absent": ["UN1291"], "rows": keep}, indent=1))
print(len(rows), "rows,", len(keep), "in the extract")
