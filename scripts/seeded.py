"""Plant one error at a time in real hazardous sheets and count how many are caught.

The baseline looks section 14 up in the federal table and nothing else."""
import json, random, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from study import extract, root, table, check
from sdscheck.diff import changes, matters

rng = random.Random(28)
ROWS = {"I", "II", "III"}


def lookup(record):
    t = record["transport"]
    if t["status"] != "regulated":
        return False
    rows = [r for r in table.by_id.get(t["id"], []) if not t["class"] or r["class"] == t["class"]]
    return not rows or bool(t["pg"] and t["pg"] not in {r["pg"] for r in rows})


def section(text, number):
    """Start and end of a section in the raw text."""
    start = re.search(rf"^[ \t.\f]*{number}\. +(?=[A-Z]{{4}})", text, re.M)
    end = re.search(rf"^[ \t.\f]*{number + 1}\. +(?=[A-Z]{{4}})", text[start.end():], re.M)
    return start.end(), start.end() + end.start()


def edit(text, number, change):
    a, b = section(text, number)
    new = change(text[a:b])
    return None if new == text[a:b] else text[:a] + new + text[b:]


def typo(part):
    def swap(m):
        while True:
            digits = list(m[1]); i = rng.randrange(4)
            digits[i] = str((int(digits[i]) + rng.randrange(1, 10)) % 10)
            if "".join(digits) != m[1]:
                return "UN" + "".join(digits)
    return re.sub(r"UN(\d{4})", swap, part, count=1)


def other_class(part):
    return re.sub(r"(Class )(\d(?:\.\d)?)", lambda m: m[1] + rng.choice([c for c in ("3", "4.1", "5.1", "6.1", "8", "9") if c != m[2]]), part, count=1)


def other_group(part):
    return re.sub(r"(Packing\s+Group )(III|II|I)\b", lambda m: m[1] + rng.choice(sorted(ROWS - {m[2]})), part, count=1)


def not_regulated(part):
    return " TRANSPORTATION INFORMATION\nU.S. DOT and IATA: Not regulated by DOT or IATA.\n\n"


def hazard_gone(part):
    head, *rest = re.split(r"(?=Label Elements)", part, maxsplit=1)
    lines = head.splitlines()
    keep = [l for l in lines if not re.search(r"Flammable|Oxidizing|Corrosion|Acute Tox|Gas(?:es)? Under|Compressed", l, re.I)]
    return part if len(keep) == len(lines) else "\n".join(keep) + "\n" + "".join(rest)


def run():
    texts = {f.stem: extract.read(f) for f in sorted((root / "data/nist").glob("*.pdf"))} if not CACHE.exists() else json.loads(CACHE.read_text())
    CACHE.write_text(json.dumps(texts))
    hazardous = {}
    for k, t in texts.items():
        r = extract.record(t)
        if r["transport"]["status"] == "regulated" and r["hazards"] and r["transport"]["class"]:
            hazardous[k] = (t, {f["says"] for f in check(r, table)}, lookup(r), r)
    swaps = {k: rng.choice([o for o in hazardous if hazardous[o][3]["transport"]["class"] != v[3]["transport"]["class"]]) for k, v in hazardous.items()}
    kinds = {"one wrong digit in the UN number": (14, typo), "another class in section 14": (14, other_class),
             "another packing group in section 14": (14, other_group), "section 14 says not regulated": (14, not_regulated),
             "section 14 copied from another product": (14, None), "transport hazards missing from section 2": (2, hazard_gone)}
    out = {}
    for name, (number, change) in kinds.items():
        score = {"tried": 0, "sdscheck": 0, "sdscheck conflict": 0, "table lookup": 0, "seen by comparing with the original": 0}
        for k, (text, before, looked, original) in hazardous.items():
            if change:
                bad = edit(text, number, change)
            else:
                other = hazardous[swaps[k]][0]
                a, b = section(other, 14)
                bad = edit(text, 14, lambda part: other[a:b])
            if not bad:
                continue
            r = extract.record(bad)
            new = [f for f in check(r, table) if f["says"] not in before]
            score["tried"] += 1
            score["sdscheck"] += bool(new)
            score["sdscheck conflict"] += any(f["level"] == "conflict" for f in new)
            score["seen by comparing with the original"] += bool(matters(changes(original, r)))
            score["table lookup"] += lookup(r) and not looked
        out[name] = score
    flagged = {k: sorted(v[1]) for k, v in hazardous.items() if v[1]}
    return {"sheets": len(hazardous), "errors": out, "flags on the unchanged sheets": flagged, "lookup flags on the unchanged sheets": [k for k, v in hazardous.items() if v[2]]}


CACHE = root / "data/texts.json"
if __name__ == "__main__":
    r = run()
    (root / "study/seeded.json").write_text(json.dumps(r, indent=1, ensure_ascii=False))
    print(json.dumps(r, indent=1, ensure_ascii=False))
