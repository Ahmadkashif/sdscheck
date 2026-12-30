"""Compare older archived copies of NIST sheets with the current ones."""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from sdscheck import extract
from sdscheck.diff import changes, matters

def pairs():
    files = [f for f in sorted((root / "data/older").glob("*.pdf")) if (root / "data/nist" / f"{f.stem.split('_')[0]}.pdf").exists()]
    with ThreadPoolExecutor(3) as pool:
        old = list(pool.map(extract.read, files))
        new = list(pool.map(lambda f: extract.read(root / "data/nist" / f"{f.stem.split('_')[0]}.pdf"), files))
    return [(f.stem, a, b) for f, a, b in zip(files, old, new)]

def run():
    out = []
    for name, a, b in pairs():
        found = changes(extract.record(a), extract.record(b))
        words = lambda t: re.sub(r"\s+", " ", t).strip()
        out.append({"pair": name, "text_changed": words(a) != words(b), "date_changed": any(c["kind"] == "date" for c in found),
                    "matters": [f"{c['field']}: {c['old']} -> {c['new']}" for c in matters(found)],
                    "other": [f"{c['field']}: {c['old']} -> {c['new']}" for c in found if c["kind"] == "property"],
                    "dates": [c["old"] + " -> " + c["new"] for c in found if c["kind"] == "date" and c["old"] and c["new"]]})
    return out

if __name__ == "__main__":
    out = run()
    (root / "study/revisions.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(len(out), "pairs;", sum(r["text_changed"] for r in out), "with changed text;", sum(r["date_changed"] for r in out), "new date;", sum(bool(r["matters"]) for r in out), "with a hazard or transport change")
    for r in out:
        if r["matters"] or r["other"]:
            print(r["pair"], *r["dates"], "|", *r["matters"], "||", *r["other"], sep="  ")
