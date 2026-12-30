"""Collect the runs in study/ into src/sdscheck/measured.json, which the demo page shows."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
load = lambda name: json.loads((root / "study" / name).read_text())


def total(run):
    fields = run["fields"].values()
    return {"fields": sum(f["sheets"] for f in fields), "sdscheck": sum(f["sdscheck"] for f in fields), "baseline": sum(f["baseline"] for f in fields)}


pairs = load("revisions.json")
seeded = load("seeded.json")
nist = load("first_run.json")
out = {"one maker": {"sheets": nist["held_out_sheets"], **total(nist)},
       "planted": {"sheets": seeded["sheets"], "flagged unchanged": len(seeded["flags on the unchanged sheets"]), "errors": seeded["errors"]},
       "revisions": {"pairs": len(pairs), "text changed": sum(p["text_changed"] for p in pairs), "matters": sum(bool(p["matters"]) for p in pairs)}}
(root / "src/sdscheck/measured.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
