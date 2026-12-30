"""Score the reader on sheets in other makers' layouts: python scripts/layouts.py [other_layouts|fresh_layouts]"""
import csv, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from study import baseline, extract, ours, root, table, check

KEEP = ("flam", "corr", "oral", "dermal", "oxidizing liquid")
FIELDS = ("date", "un", "name", "class", "other_classes", "pg", "hazards", "flash_c", "boiling_c")


def score(name="other_layouts"):
    rows = list(csv.DictReader(open(root / f"study/{name}.csv")))
    totals, wrong, flags = {f: {"sheets": len(rows), "sdscheck": 0, "baseline": 0} for f in FIELDS}, [], []
    for row in rows:
        text = extract.read(root / "data/other" / f"{row['sheet']}.pdf")
        got = {"sdscheck": ours(text), "baseline": baseline(text)}
        for f in FIELDS:
            want = set(filter(None, row[f].split(";"))) if f == "hazards" else row[f]
            for who, r in got.items():
                value = {h for h in r[f] if h.split(":")[0] in KEEP} if f == "hazards" else r[f]
                totals[f][who] += value == want
                if who == "sdscheck" and value != want:
                    wrong.append([row["sheet"], f, str(want), str(value)])
        flags += [[row["sheet"], x["level"], x["rule"], x["says"]] for x in check(extract.record(text), table)]
    return {"fields": totals, "wrong": wrong, "flags": flags}


if __name__ == "__main__":
    r = score(*sys.argv[1:])
    for k, v in r["fields"].items():
        print(k, v)
    print(*r["wrong"], *r["flags"], sep="\n")
