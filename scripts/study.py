"""Measure the tool on the held-out sheets and write study/results.json. Needs data/ from the download scripts."""
import csv, json, re, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from sdscheck import extract
from sdscheck.rules import check
from sdscheck.table import Table, UN

table = Table.load(root / "data/table.json")
labels = list(csv.DictReader(open(root / "study/labels.csv")))
SHORT = {"flammable liquid": "flam", "skin corrosion or irritation": "skin", "eye damage or irritation": "eye", "germ cell mutagen": "muta",
         "carcinogen": "carc", "reproductive toxicity": "repr", "organ toxicity, single": "single", "organ toxicity, repeated": "repeat",
         "aspiration hazard": "asp", "oxidizing solid": "oxsolid"}


def short(hazards):
    out = set()
    for h in hazards:
        name = {"inhalation": "inhal"}.get(h.get("route"), h.get("route")) if h["name"] == "acute toxicity" else SHORT.get(h["name"], h["name"])
        if name == "skin" and (h["category"] or "").startswith("1"):
            name = "corr"
        out.add(f"{name}:{h['category']}")
    return out


def degrees(v):
    return f"{v['sign']}{v['c']:g}" if v else ""


def ours(text):
    r = extract.record(text)
    t = r["transport"]
    return {"date": r["date"] or "", "status": t["status"], "hazards": short(r["hazards"]), "un": t["id"] or "", "name": (t["name"] or "").lower(),
            "class": t["class"] or "", "other_classes": ",".join(t["subsidiary"]), "pg": t["pg"] or "", "flash_c": degrees(r["flash"]), "boiling_c": degrees(r["boiling"])}


def baseline(text):
    """One pattern per field over the whole sheet, with no idea of sections."""
    first = lambda p: (re.search(p, text, re.I) or [None, ""])[1]
    un = UN.search(text)
    found = set()
    for line in text.splitlines():
        m, c = extract.NAMES.search(line), extract.CATEGORY.search(line)
        if m and c:
            route = extract.ROUTE.search(line)
            found |= short([{"name": extract.HAZARDS[int(m.lastgroup[1:])][0], "category": c[1], "route": route[1].lower() if route else None}])
    number = lambda label: f"{float(v):g}" if (v := first(label + r"[^\n]*?(-?\d+(?:\.\d+)?) ?[°º]")) else ""
    return {"date": extract.to_date(text) or "", "status": "regulated" if un else "not regulated", "hazards": found, "un": un[1] + un[2] if un else "",
            "name": first(r"UN\d{4}[,;] *([^,;]+)").strip().lower(), "class": first(r"class\s+(\d(?:\.\d)?)"), "other_classes": first(r"class\s+\d(?:\.\d)? *\(?,? *(\d(?:\.\d)?)"),
            "pg": first(r"packing\s+group\s+(I{1,3})\b").upper(), "flash_c": number("flash point"), "boiling_c": number("boiling point")}


def truth(row):
    return {**{k: row[k] for k in ("date", "status", "un", "class", "other_classes", "pg", "flash_c", "boiling_c")},
            "hazards": set(filter(None, row["hazards"].split(";"))), "name": row["name"].lower()}


texts = {row["sheet"]: extract.read(root / "data/nist" / f"{row['sheet']}.pdf") for row in labels}
regulated = [r for r in labels if r["status"] == "regulated"]
hazardous = [r for r in labels if r["hazards"]]
fields, wrong = {}, []
for field in ("date", "status", "hazards", "un", "name", "class", "other_classes", "pg", "flash_c", "boiling_c"):
    pool = {"hazards": hazardous, "un": regulated, "name": regulated, "class": regulated, "other_classes": regulated, "pg": regulated}.get(
        field, [r for r in labels if r[field]] if field.endswith("_c") else labels)
    score = {"sheets": len(pool), "sdscheck": 0, "baseline": 0}
    for row in pool:
        want = truth(row)[field]
        got = {"sdscheck": ours(texts[row["sheet"]])[field], "baseline": baseline(texts[row["sheet"]])[field]}
        for who, value in got.items():
            score[who] += value == want
        if got["sdscheck"] != want:
            wrong.append([row["sheet"], field, str(want), str(got["sdscheck"])])
    # values reported where the sheet has none
    if field not in ("date", "status"):
        empty = [r for r in labels if not r["other_classes" if field == "other_classes" else field]]
        score["invented"] = {who: sum(bool(f(texts[r["sheet"]])[field]) for r in empty) for who, f in (("sdscheck", ours), ("baseline", baseline))}
        score["without"] = len(empty)
    fields[field] = score

results = {"held_out_sheets": len(labels), "fields": fields, "wrong": wrong}
flags = []
for row in labels:
    for f in check(extract.record(texts[row["sheet"]]), table):
        flags.append([row["sheet"], f["level"], f["rule"], f["says"]])
results["held_out_flags"] = flags
if __name__ == "__main__":
    for k, v in fields.items():
        print(k, v)
    print(*wrong, sep="\n")
    print(*flags, sep="\n")
